#!/usr/bin/env python3
# selftest-runner: macos
"""migration-harness.py — the migration harness: the one writer of organization
ownership in the operations tree, and the one mover of a note out of the operator's
memory store into an organization's home. It also adds a tracker's organization key to
the operator config. Previews, applies, verifies and rolls back a change to live records,
and refuses every write its authority table does not name.

AUTHORITY (core/schemas/entity-field-lifecycle-matrix.md; writes as automation
under CW-BASE § 3.1, every journal event carrying `writer: migration harness`).
WRITE_ROOTS names the root classes each row writes to: `memory-note` writes to the
operator tree and to the memory store, `tracker-organization` to the operator tree (its
journal and lock alone) and to the config root, and every other row to the operator tree
(validate_root, ROOT below):
  owner-key   CW-7   owner_org_id per entity schema § 3.0d. SET on an unkeyed
                     ADOPTER_TYPES record or a Project fallback, or on a shared
                     page (`neutral` there only). CLEAR only where org(record) is
                     unchanged. Keying a Portfolio clears its members' same-chain-
                     head fallbacks in the same act and STOPS on a member naming
                     another organization. A key naming another chain head is a
                     move: refused. No key on a project's 01-08 files.
  org-field   §6.20  ORG_FIELDS_HARNESS as whole top-level blocks;
                     ORG_FIELDS_LOCKED refused; a `protection` write that leaves
                     an employer or client organization with no entry refused
                     (V-ORG-08). ORG_FIELD_PRODUCERS says which producer writes which
                     field. A field is writable when ORG_FIELDS_BY_STATE names it for
                     the state the record has after the plan. `lifecycle_state` moves
                     only along ORG_TRANSITIONS (protocol § 3.9), on the current record
                     of its chain; a closed or an archived organization needs an
                     `end_date` (V-ORG-06). With two or more organizations after the
                     plan and SESSION_STATE.md still the one shared handoff, no
                     organization is closed or archived, and none is created beside a
                     closed or an archived one: refused.
  initiative-sponsor  CW-9  on a Strategic Initiative whose lifecycle_state is
                     `proposed` or `active`, with `sponsor` set and
                     `sponsor_external` empty, when two or more organizations hold
                     after the plan: one act that clears `sponsor` and sets
                     `sponsor_external` to producer-supplied text. Any other
                     state, either half alone, or fewer organizations: refused.
  create      § 5 / § 6 creator cells; protocol § 3.9. A declared create,
                     admitted only as (add-organization.py, Organization,
                     _config/<organization_id>.md) or (add-organization.py,
                     Person, _pmo/people/<person_id>.md). entity_type exact; the
                     id field (organization_id, person_id) equals the filename
                     stem; no owner_org_id, sponsor or sponsor_external in the
                     body. Keys arrive only as owner-key Changes.
  memory-note §6.20  "The organization's home". One whole note, as a Relocation and
                     never a Change, from the memory store into
                     <home>/organization-facts/ of an `active` organization. The
                     operator names each note and its organization; the harness lists
                     every note and classifies none. Offered only when two or more
                     organizations hold and every active one has a home. The home is
                     organization_home()'s answer (resolve-path-organization.py);
                     there is no home rule here.
  tracker-organization  ADR-245 item 10; the tracker contract in
                     core/config/operator.toml.template. One `organization` line, as a
                     ConfigEdit and never a Change, added to a [trackers.<id>] block of
                     <config-root>/operator.toml that has none, and naming a current
                     chain head that is `active`. A key that is there is never changed
                     or removed. A block where a value opens an array and does not end
                     it on that line gets no key: refused. The operator config is no record of the entity model,
                     so the lifecycle matrix has no row for this class.
  anchor      CW-8   one record moved from one organization to another, in two acts
                     (MOVE below): `owner_org_id` on a Portfolio, a Project, a System, a
                     Vendor or a shared page, and `portfolio_id` on a Project and on that
                     project's rollups. Only in a plan of this tool that carries a `Move`,
                     which admit() derives again from the records. Refused unless both
                     organizations are `active`, and unless every file that moves can be
                     the new organization's: no folder an organization owns holds it, and
                     no owner key in it names another one.
Every other field, record class, file or producer: refused.

RUN. A plan (acts of Changes, plus declared creates) is previewed by default and
writes nothing; the preview ends with `plan digest: <sha256>`. The digest is
computed over root-relative POSIX paths, sorted, with the root itself excluded.
`--apply --plan <digest>` then, in this order:
  1. recomputes the plan and refuses (exit 3) unless the digest matches;
  2. then takes the lock (_config/.migration-harness.lock, O_CREAT|O_EXCL, never
     auto-stolen) and, under it, refuses while a run awaits --rollback (exit 3) or a move
     is half done that this plan may not pass (MOVE; exit 1). It takes the population
     snapshot, then re-hashes every consulted path and every change target, and checks
     that no declared create's path exists (exit 3 on any mismatch). A file read once more
     for the intent is compared with the plan again: the before-state is always the
     previewed one;
  3. appends a write-ahead, fsynced `intent` to
     _config/.migration-harness-journal.jsonl. It holds each planned file's
     before-sha and expected after-sha, each declared create, the population
     snapshot (size, mtime_ns, inode and sha256 per file), and `agent_session`,
     true when the CLAUDECODE environment variable is set;
  4. creates any missing parent folder (journaled `dir-created`);
  5. writes each declared create in plan order, through a temp file and
     os.replace() (journaled `created`, with its sha);
  6. changes files one path at a time, every edit to a path grouped into one
     copy, one temp file and one replace. It copies the file beside itself as
     `.<name>.pre-migration-<run-id>` (a file created in step 5 is copied as
     created), writes a same-directory temp named with TEMP_PREFIX, copies the
     mode, asserts the copy's sha equals the planned before-sha, reads the live
     file's sha again, and os.replace()s it (journaled `changed`). A live file
     that changed before that last read stops the run and is left as found. An edit
     in the instant between that read and the replace can be lost, and verify does
     not see it: no other writer takes the lock.
A memory-note plan has no creates and no changes. Step 2 re-hashes MEMORY.md and every
listed note too, and checks that no destination exists; the intent adds the two other
roots, each move, MEMORY.md's before- and after-sha and the memory store's own
population; the journal and the lock stay in the projects root. Then, in place of
steps 4 to 6, and in an order that leaves each note's content in one place at least:
  a. writes every note, byte for byte and with its mode, to its destination, creating
     the folders above it (`dir-created`, `relocated-in`);
  b. replaces MEMORY.md less the moved notes' lines, copied first as in step 6
     (`changed`); a run whose notes have no line leaves it alone;
  c. renames each note in the store to `.<note>.pre-migration-<run-id>`, which is its
     copy (`relocated-out`).
A tracker-organization plan has no creates, no changes and no moves. Step 2 re-hashes
operator.toml too; the intent adds the config root, operator.toml's before- and after-sha
and each edit; the journal and the lock stay in the projects root. In place of steps 4 to
6, operator.toml gains every planned line in one copy and one replace, as in step 6
(`changed`).
Then it verifies:
  V1  each planned file equals its copy plus that path's planned edits, and
      _frontmatter.read_frontmatter returns the planned value for each planned
      field and the copy's value for every other top-level key;
      frontmatter_end moves only by the planned line delta. V1 is chosen by write
      class (V1_BY_CLASS): a moved note equals its source byte for byte at its
      destination and is gone from the store, and MEMORY.md equals its copy less the
      moved notes' lines; operator.toml equals its copy once the planned lines are taken
      out of it, and the tracker reader (core/hooks/lib/tracker-config.sh) returns the
      planned organization on each planned tracker and every other row as it was;
  V2  no file outside the plan changed and no file appeared beyond the declared
      creates. Paths whose (size, mtime_ns, inode) are unchanged keep their
      recorded sha; the sha stays authoritative. OS metadata (.DS_Store, ._*),
      the harness's own files and its temps are not in the population. For a
      memory-note run the store's direct children are a second population. A config
      root is not walked, since other tools write there;
  V3  the copies are intact;
  V4  (memory-note) the path resolver gives each destination to the approved
      organization by its owned_paths;
      (anchor) the path resolver no longer gives the record to the old organization after
      a move's first act, gives it and its members to the new one after the second, and
      to the old one after a put-back.
A V1, V3 or V4 failure restores the run's own files (ROLLBACK below), journals
`verify-failed` and exits 1. A moved note whose own place in the store reads as a foreign
edit cannot go back there, so its moved file stays, and the message names the file that
holds the note's content. A V2-only failure exits 1, keeps the run applied,
journals `verify-failed` with `kept: true` and the foreign paths, and names them; a file of
a closed or an archived organization is counted in the message, also when the run is on that
organization, and named in the journal entry alone.
The copy idiom is repair-warn-log-escapes.py's, keyed by run id.

ROLLBACK classifies each planned file against its intent:
  a changed file at its after-sha              -> restore it from its copy
  a changed file at its before-sha             -> nothing to do
  a created file that is absent                -> nothing to do
  a created file at its created sha            -> set it aside
  a created file also changed in the run,
    at its after-sha                           -> restore the created bytes,
                                                  then set it aside
  a moved note absent from the store           -> restore it from its copy
  a moved note still or again at its before-sha -> nothing to do
  MEMORY.md, operator.toml                     -> as a changed file
  a destination at the note's sha              -> set it aside
  a destination that is absent                 -> nothing to do
  anything else                                -> a foreign edit: the whole
                                                  rollback refuses (exit 1)
The acts of moves go back last one first: none is rolled back while a later act on the same
record still stands, or was interrupted (exit 1), and the refusal names the run to roll back
first. A record comes back to a state it had before, so the table alone cannot tell which act
may go. Any other run is judged by the table alone.
A copy that no longer matches its before-sha cannot restore, and reads as a foreign
edit. --verify and --rollback read the memory store's folder, or the config root, from the
run's intent and judge it by its root rule again before they use it.
"Set aside" renames the file to `.<name>.rolled-back-<run-id>`. Nothing is
deleted, and folders the run created stay. The terminal `rolled-back` event is
written only once every planned file reads its before state.
`--rollback ... --apply` classifies the files again once it holds the lock. If
that digest differs from the approved one, or a file now reads as a foreign
edit, it releases the lock, changes nothing, names the files that moved and
refuses (exit 3): preview again. Each restore and each set-aside first re-reads
its file, and the rollback stops at a file that no longer reads what that
classification found (exit 1), leaving the file as found.

RELOCATION RECORD. One `Relocation` per approved note. Its data flow:
  field            set from                            read by
  note             the operator, --relocate-note       the move, V1, V3, rollback
  organization_id  the operator, as the chain head     V4
  home_rel         organization_home()                 dest_rel
  dest_rel         home_rel, organization-facts/, note the move, V1, V2, V4, rollback
  before_sha       the note, at the preview            the lock's re-check, V1, V3, rollback
  index_lines      MEMORY.md, at the preview           the MEMORY.md edit, V1
  other_lines      MEMORY.md, at the preview           the preview only
  inbound_links    the notes that stay                 the preview only
admit() derives every field again and refuses a difference. The digest covers all of them
(home_rel through dest_rel), and the intent journals the whole record, which is what
--verify and --rollback read.

CONFIG EDIT RECORD. One `ConfigEdit` per tracker that gains the key. Its data flow:
  field            set from                                  read by
  tracker_id       the operator, --set-tracker-organization  the preview, V1
  organization_id  the operator, as the chain head           the added line, V1
  after_line       operator.toml, at the preview             the added line, V1
admit() derives every field again and refuses a difference. The digest covers all three,
operator.toml's sha and the trackers that carry the key already.

MOVE. Moving a record is two acts, each a run of its own, journaled and checked. The first
clears every field that places the record, so no organization owns it; the second sets the
new organization's. A project is placed by its `portfolio_id`, which its rollups copy, or by
its own key; every other kind by its key. One --apply runs both: the second plan is built
from the records again, and must be the one the preview showed. A Portfolio takes its
projects and Programs with it, and files never move: only their owner changes. A Person does
not move. A file that lies in the moved folder is read for an owner key first, since one that
names another organization would leave the file with no owner anyone can state. A record has
one name, the path its folders list: one that differs in a link, in letter case or in Unicode
form is refused, and the refusal gives the listed one.
A move whose first act is in place and that nothing has ended is half done (open_move()). So
is one whose first act failed its check and could not put the record itself back, since
another writer had changed it by then: the record is left without its placing fields.
Both are told from the journal and from the record's own fields, never from who owns the
record at that moment. While one is, admit() takes only what ends it, and a reopen, and
apply() asks again once it holds the lock:
  --move-record <the new one> RECORD   finishes it; both organizations are active
  --move-record <the old one> RECORD   puts back what the first act cleared; the old one is
                                       active
  the placing field, written by hand   the only way left once the old one is archived
The first two stop when the record at the path does not carry the id the journal gives the one
that moved: another lies there, or the id was taken out. The journal gives the id's field too:
while the record has that field, it decides, and once it is gone the other one will do. Its
placing fields do not settle the move either. A shared page has no id, and a record may have
had none, so there nothing can tell.
An act that was interrupted is not half done: its run awaits --rollback. Until then a move of
that record, or of a project or Program of that Portfolio, is refused with the run's id and
the way back, whoever its fields say it belongs to.

EFFECTS. A plan that closes, archives or reopens an organization, corrects the date one ended,
or moves a record says what follows from it and what the operator does next: `Plan.effects`, one
(class, text) pair each, printed as `effect (<class>): <text>`. An effect never stops a plan.
What a closed or an archived organization owns, an effect counts by the organization's id and
state, and so do V2 and an apply's refusal (_counted()). The files a plan changes are named.
The digest covers the effects, so an apply is refused when one of them has changed since the
preview.

OPERATOR ACTS. `--apply` and `--rollback ... --apply` are operator acts. A
platform session never runs them on a live projects tree or a live memory store
(core/rules/operations-bridge.md, rules 1-2). An agent names a note for the operator's
run; it never moves one. Nor does a platform session run `--apply` on a live config root:
the operator config is the operator's own file.

The lock excludes only a second harness run. Agents and Cowork take no lock; the
behavioural convention in core/disciplines/concurrency-safeguards.md keeps them
out of the tree during a run, and V2 reports a breach.

ROOT. --root is the projects root and has no default. Refused (exit 2): a root
with no _config/ folder, and a root inside the platform repository's work tree
or any of its linked worktrees (Operator PMO content is never admitted to a
repository — instance-data-placement-standard.md § Protections).
--memory-root is the operator's auto-memory store. It and --workspace-root, the folder
that holds --root, are given together and have no default. Refused (exit 2), in this
order: a store inside the platform repository or a linked worktree; one that is not
beneath the home folder; one with no MEMORY.md file; one that holds _config/; one that
holds operator.toml or platform-config.toml; one that is, holds or lies inside --root
or --workspace-root. So each root class refuses the other's root. No refusal names a
path, and output names a file in the store `memory:<name>`.
--config-root is the folder that holds operator.toml. It has no default and goes only with
--set-tracker-organization. Refused (exit 2), in this order: a folder inside the platform
repository or a linked worktree; one with no operator.toml file; one that holds MEMORY.md;
one that holds _config/; one that is, holds or lies inside --root. So it refuses the other
two classes' roots, and they refuse it. Output names the file `config:operator.toml`.

EXIT (the deploy-tool gate convention, as stamp-node-frontmatter.py states it):
  0 clean · 1 findings (a stop; verify or rollback failed; a move left half done) · 2 usage ·
  3 gate refused (no or stale digest, including a rollback whose files moved by
  the time it holds its lock; lock held; an interrupted run awaits --rollback).
A read or a write the OS refuses is reported by the record's path relative to
--root (a basename for a path outside it), never an absolute machine path, and
never with a traceback; each case exits 1. A read refused on --verify, or on
--rollback before it takes the lock, stops the command with nothing changed and
no lock taken; the operator runs it again once the cause is corrected. If the
lock cannot be taken the run stops, and a lock file it had already created is
left: the next run refuses and names it. With the lock held and before the
write-ahead intent the run stops and releases the lock (if the intent line was
written before the stop, the next apply reports the run as interrupted and
--rollback clears it); after the intent the run is interrupted and leaves the
lock; a rollback stops at the record it names and releases the lock, and the
operator runs it again once the cause is corrected.

API (load by path: importlib.util.spec_from_file_location). API_VERSION = 1.
  build_key_plan(root, organization_id, records, *, clear=False) -> Plan
  build_relocation_plan(root, memory_root, workspace_root, approvals) -> Plan
                                 # approvals: (note, organization_id) pairs; none lists
                                 # the store's notes and plans no move
  build_tracker_plan(config_root, projects_root, organization_id, tracker_ids) -> Plan
  build_lifecycle_plan(root, organization_id, target_state, *, workspace_root,
                       end_date=None) -> Plan
                                 # close, archive or reopen one organization; its
                                 # `effects` say what follows
  build_move_plan(root, record, organization_id, *, workspace_root, portfolio=None) -> Plan
                                 # one act of a move: the first or, when a move of the
                                 # record is half done, the second or the put-back
  open_move(root) -> Optional[OpenMove]
                                 # the half-done move of any record, with the lines that
                                 # say how it ends, or None
  admit(plan) -> Plan            # authority table; refusals become stops
  preview(plan, *, redact=False, labels=None) -> str
                                 # last line: "plan digest: <64 hex>"; redact=True
                                 # prints no record path, value or stop text
  digest(plan) -> str
  apply(plan, *, plan_digest, redact=False, labels=None) -> dict
                                 # run_id, verified, rolled_back, findings; redact=True
                                 # is recorded in the run's intent, and verify,
                                 # rollback_preview and rollback print that run
                                 # redacted too
  verify(root, run_id) -> dict
  rollback_preview(root, run_id) -> str  # ends "plan digest: <64 hex>"
  rollback(root, run_id, *, plan_digest) -> dict  # whole-file restore from copies
  chain_head(root, organization_id) -> Optional[str]
                                 # the composer's organization_heads(), loaded by
                                 # path; a composer configuration error is a stop
  validate_root(root, write_class, role="operator-tree", *, others=()) -> Optional[str]
                                 # refusal reason, or None; `role` is the root class
                                 # judged, `others` the run's other roots
  in_platform_repository(path) -> bool   # the ROOT rule's repository test
  eligible(root, rel_path) -> Optional[str]
                                 # "Person" | "System" | "Vendor" | "Portfolio" |
                                 # "Project" | "shared-page" | None

Stdlib only; Python 3.9 floor. Frontmatter is read only through _frontmatter.py.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import dataclasses
import datetime
import hashlib
import html
import importlib.util
import json
import os
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Optional, Tuple, Union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _frontmatter import frontmatter_end, frontmatter_lines, is_corpus_path, read_frontmatter  # noqa: E402

API_VERSION = 1
WRITER = "migration harness"
LOCK_NAME = ".migration-harness.lock"
JOURNAL_NAME = ".migration-harness-journal.jsonl"
COPY_INFIX = ".pre-migration-"
KEY = "owner_org_id"
PORTFOLIO_ID = "portfolio_id"
ADOPTER_TYPES = ("Person", "System", "Vendor", "Portfolio")
ORG_TYPE = "Organization"
ORG_FIELDS_HARNESS = ("organization_name", "relationship", "end_date", "owned_paths",
                      "protection", "policy", "lifecycle_state")
ORG_FIELDS_LOCKED = ("organization_id", "operator_person_id", "start_date")
WRITE_CLASSES = ("owner-key", "org-field", "initiative-sponsor", "create", "memory-note",
                 "tracker-organization", "anchor")
INITIATIVE_TYPE = "Strategic Initiative"
INITIATIVE_OPEN_STATES = ("proposed", "active")
CREATE_PRODUCER = "add-organization.py"
OPERATOR_TREE = "operator-tree"
MEMORY_STORE = "memory-store"
CONFIG_ROOT = "config-root"
# The root classes each write class writes to. Each root class has one limb in
# ROOT_LIMBS, and a write class that names no root class is refused. A class's journal and
# lock are in the operator tree, so tracker-organization names it for those alone.
WRITE_ROOTS = {
    "owner-key": frozenset({OPERATOR_TREE}),
    "org-field": frozenset({OPERATOR_TREE}),
    "initiative-sponsor": frozenset({OPERATOR_TREE}),
    "create": frozenset({OPERATOR_TREE}),
    "memory-note": frozenset({OPERATOR_TREE, MEMORY_STORE}),
    "tracker-organization": frozenset({OPERATOR_TREE, CONFIG_ROOT}),
    "anchor": frozenset({OPERATOR_TREE}),
}
# WRITE_ROOTS seen from the operator tree: the write classes that write there.
ROOT_CLASS = {cls: OPERATOR_TREE for cls, roles in WRITE_ROOTS.items() if OPERATOR_TREE in roles}
FACTS_DIR = "organization-facts"      # an organization's facts, in its home
MEMORY_INDEX = "MEMORY.md"            # the memory store's index, and the mark of a store
MEMORY_PREFIX = "memory:"             # how a file in the memory store is named in output
CONFIG_FILE = "operator.toml"         # the one file a config root's class writes
CONFIG_PREFIX = "config:"             # how a file in the config root is named in output
CONFIG_KEY = CONFIG_PREFIX + CONFIG_FILE
TEMP_PREFIX = ".migration-harness-"
OS_METADATA = (".DS_Store",)          # plus every name that begins "._"
SIDECAR_SUFFIX = ".meta.yml"          # a file's sidecar, as build-doc-index.py names it

# --------------------------------------------------------------------------- #
# Internal constants (not part of the API).
# --------------------------------------------------------------------------- #

PRODUCER = "migration-harness.py"      # this tool's producer name (the owner-key CLI)
SET_ASIDE_INFIX = ".rolled-back-"
CONFIG_DIR = "_config"
SHARED_DIR = "_pmo"
PROJECT_RECORD = "PROJECT.md"
OPERATOR_CONFIG_FILES = ("operator.toml", "platform-config.toml")
NEUTRAL = "neutral"
EMPLOYER_OR_CLIENT = ("employer", "client")
TERMINAL_EVENTS = ("verified", "rolled-back", "verify-failed")
CREATE_ROWS = {
    # entity_type: (id field, the one admitted path pattern (group 1 is the stem), as read)
    "Organization": ("organization_id", re.compile(r"^_config/([^/]+)\.md$"),
                     "_config/<organization_id>.md"),
    "Person": ("person_id", re.compile(r"^_pmo/people/([^/]+)\.md$"),
               "_pmo/people/<person_id>.md"),
}
CREATE_FORBIDDEN_KEYS = (KEY, "sponsor", "sponsor_external")
SPONSOR = "sponsor"
SPONSOR_EXTERNAL = "sponsor_external"

EXIT_CLEAN, EXIT_FINDINGS, EXIT_USAGE, EXIT_GATE = 0, 1, 2, 3

# The organization lifecycle: protocol § 3.9's transitions, and matrix § 6.20's columns.
ORG_STATES = ("active", "closed", "archived")
ORG_TRANSITIONS = frozenset({("active", "closed"), ("closed", "archived"), ("closed", "active")})
# The fields a plan may write, by the state the record has after the plan.
ORG_FIELDS_BY_STATE = {
    "active": ORG_FIELDS_HARNESS,
    "closed": tuple(f for f in ORG_FIELDS_HARNESS if f != "relationship"),
    "archived": ("protection", "lifecycle_state"),
}
# The fields each producer may write on an Organization record that exists.
ORG_FIELD_PRODUCERS = {PRODUCER: ORG_FIELDS_HARNESS, CREATE_PRODUCER: ("protection",)}
HANDOFF_FILE = "SESSION_STATE.md"      # the shared handoff, or the index after the split

_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_PROJECT_FOLDER_RE = re.compile(r"^0[1-8]-")
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_RUN_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}$")


# --------------------------------------------------------------------------- #
# Plan types (API).
# --------------------------------------------------------------------------- #

@dataclasses.dataclass(frozen=True)
class Change:
    path: str                                   # POSIX, relative to the run root
    op: str                                     # "set" | "clear"
    field: str                                  # a top-level frontmatter key
    value: Union[None, str, Tuple[str, ...]]    # scalar, or block lines; None for clear
    write_class: str                            # one of WRITE_CLASSES
    reason: str                                 # one line; previewed and journalled


@dataclasses.dataclass(frozen=True)
class Act:
    name: str
    changes: Tuple[Change, ...]


@dataclasses.dataclass(frozen=True)
class Relocation:
    """One whole note moved, byte for byte, out of the memory store and into its
    organization's home. Built by build_relocation_plan(); admit() derives it again from
    the store and the records and refuses any difference."""
    note: str                                   # the note's file name in the memory store
    organization_id: str                        # the approved organization, as its chain head
    home_rel: str                               # that organization's home, relative to the run root
    dest_rel: str                               # <home_rel>/organization-facts/<note>
    before_sha: str
    index_lines: Tuple[int, ...]                # MEMORY.md lines that go with the note, from 1
    other_lines: Tuple[int, ...]                # ones that may name it in another form; they stay
    inbound_links: Tuple[str, ...]              # store files that stay and link it; never edited


@dataclasses.dataclass(frozen=True)
class ConfigEdit:
    """One `organization` line added to one [trackers.<id>] block of the operator config.
    Built by build_tracker_plan(); admit() derives it again from the file and the records
    and refuses any difference."""
    tracker_id: str
    organization_id: str                        # a current, active chain head
    after_line: int                             # the line it goes in after, from 1


@dataclasses.dataclass(frozen=True)
class Move:
    """One act of a move between organizations (CW-8). The first act clears what places the
    record, the second sets the target's fields, and a return puts back what the first act
    cleared. Built by build_move_plan(); admit() derives it again from the records and the
    journal and refuses any difference."""
    act: str                                    # "deregister" | "register" | "return"
    record: str
    kind: str                                   # "Portfolio" | "Project" | "System" | "Vendor" | "shared-page"
    source: str                                 # the chain head the record belongs to before the first act
    target: str
    portfolio: Optional[str]                    # the portfolio a Project joins, else None
    was: Tuple[Tuple[str, str, str], ...]       # (path, field, value) the first act clears
    then: Tuple[Tuple[str, str, str], ...]      # (path, field, value) the second act sets
    members: Tuple[str, ...]                    # a Portfolio's projects and Programs
    first_run: Optional[str]                    # the first act's run id; None on the first act
    ident: Optional[Tuple[str, str]]            # the record's id field and its value; None for a page


@dataclasses.dataclass(frozen=True)
class Plan:
    root: Path
    producer: str                               # this tool's or the caller's basename
    acts: Tuple[Act, ...]
    stops: Tuple[str, ...]                      # non-empty: never applies (exit 1)
    consulted: Tuple[Tuple[str, str], ...]      # (path, sha256) that decided the plan
    creates: Tuple[Tuple[str, bytes], ...] = ()   # (path relative to root, full file bytes), in plan order
    # The memory-note class only; empty in every other plan. A move names a workspace root too.
    relocations: Tuple[Relocation, ...] = ()
    memory_root: Optional[Path] = None
    workspace_root: Optional[Path] = None
    memory_files: Tuple[Tuple[str, str], ...] = ()   # (name, sha256): MEMORY.md and every note listed
    withheld: Tuple[str, ...] = ()              # why no move is offered, one reason each
    # The tracker-organization class only; empty in every other plan.
    config_edits: Tuple[ConfigEdit, ...] = ()
    config_root: Optional[Path] = None
    config_sha: Optional[str] = None            # the operator config's sha256 at the preview
    config_bound: Tuple[str, ...] = ()          # named trackers that carry the organization already
    # What follows from the plan, as (class, text) pairs. Never a stop; bound by the digest.
    effects: Tuple[Tuple[str, str], ...] = ()
    # The anchor class only; None in every other plan.
    move: Optional[Move] = None


# --------------------------------------------------------------------------- #
# Errors.
# --------------------------------------------------------------------------- #

class HarnessStop(Exception):
    """A stop: the plan never applies (exit 1). Also raised by chain_head() when the
    composer refuses the Organization records."""


class WriterRefusal(HarnessStop):
    """The block writer cannot place an edit safely; the plan stops."""


class UsageError(Exception):
    """A usage error (exit 2): bad arguments, a refused root, an unknown run id."""


class RunInterrupted(Exception):
    """A run stopped after its write-ahead intent; it awaits --rollback."""

    def __init__(self, run_id: str, message: str):
        super().__init__(message)
        self.run_id = run_id


class _SimulatedCrash(BaseException):
    """Self-test only: models a process that dies mid-run (the lock stays)."""


# Self-test fault points. Production code never sets them.
_FAULT = {"after_files": None, "before_replace": False, "before_verify": None, "between_acts": None}


# --------------------------------------------------------------------------- #
# Small helpers.
# --------------------------------------------------------------------------- #

def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> Optional[str]:
    try:
        with open(path, "rb") as fh:
            return _sha(fh.read())
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        return None


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _new_run_id() -> str:
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


def _umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


def _rel_refusal(rel: str) -> Optional[str]:
    """Why `rel` is not a clean root-relative POSIX path, or None."""
    if not isinstance(rel, str) or not rel:
        return f"{rel!r} is not a path"
    if rel.startswith("/") or "\\" in rel:
        return f"{rel}: a record path is relative to --root, POSIX form"
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return f"{rel}: empty, '.' and '..' segments are not admitted"
    return None


def _in_project_folder(rel: str) -> bool:
    """A file under a project's 01-08 folders (any directory segment `0N-…`)."""
    return any(_PROJECT_FOLDER_RE.match(p) for p in rel.split("/")[:-1])


def _read_fm_data(data: bytes) -> tuple:
    """read_frontmatter over bytes that are not on disk yet (a declared create, or a
    file's expected content): written to a private temp file and read there, so every
    frontmatter read goes through _frontmatter.py."""
    fd, tmp = tempfile.mkstemp(prefix="migration-harness-read-", suffix=".md")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        return read_frontmatter(Path(tmp))
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _value_lines(value) -> list:
    return list(value) if isinstance(value, tuple) else [value]


# --------------------------------------------------------------------------- #
# The composer (W1's module-level functions; one chain-head rule), the path resolver (one
# organization-home rule), the handoff tool (one rule for what SESSION_STATE.md is) and the
# document-index builder (one reader of a file's sidecar), each loaded by path when it is
# first needed.
# --------------------------------------------------------------------------- #

_LOADED = {}


def _load_tool(filename: str, module_name: str):
    """A sibling tool, loaded once by path. The module is registered in sys.modules
    before exec_module, as importlib requires for a module whose classes resolve
    string annotations through their own module."""
    if module_name not in _LOADED:
        path = Path(__file__).resolve().parent / filename
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise HarnessStop(f"cannot load {path.name}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(module_name, None)
            raise
        _LOADED[module_name] = module
    return _LOADED[module_name]


def _composer():
    return _load_tool("compose-portfolio.py", "_migration_harness_compose_portfolio")


def _resolver():
    return _load_tool("resolve-path-organization.py", "_migration_harness_resolve_path_organization")


def _handoff_tool():
    return _load_tool("build-handoff-index.py", "_migration_harness_build_handoff_index")


def _index_builder():
    return _load_tool("build-doc-index.py", "_migration_harness_build_doc_index")


def _organizations(root: Path) -> tuple:
    """(orgs, heads) from the composer. A composer configuration error is a stop."""
    cp = _composer()
    try:
        orgs = cp.discover_organization_records(root)
        heads = cp.organization_heads(orgs)
    except cp.PortfolioScopeError as exc:
        raise HarnessStop(f"the composer refuses the Organization records: {exc}")
    return orgs, heads


def _name_refusal(organization_id, heads: dict, needs: str) -> Optional[str]:
    """Why an organization cannot be the one an operator names, or None for a chain head."""
    if not isinstance(organization_id, str) or not _SLUG_RE.match(organization_id):
        return f"{organization_id!r} is not an organization id"
    if organization_id == NEUTRAL:
        return f"{NEUTRAL!r} is no organization, and {needs}"
    head = heads.get(organization_id)
    if head is None:
        return f"{organization_id!r} resolves to no Organization"
    if head != organization_id:
        return f"organization {organization_id} is superseded: name its chain head, {head}"
    return None


def _portfolios(root: Path) -> list:
    cp = _composer()
    try:
        return cp.discover_portfolio_records(root)
    except cp.PortfolioScopeError as exc:
        raise HarnessStop(f"the composer refuses the Portfolio records: {exc}")


def chain_head(root, organization_id) -> Optional[str]:
    """The chain head of `organization_id`, by the composer's organization_heads();
    None when no Organization record carries it. Raises HarnessStop (a stop, exit 1)
    on a composer configuration error. No chain rule of its own."""
    _orgs, heads = _organizations(Path(root).resolve())
    return heads.get(organization_id)


# --------------------------------------------------------------------------- #
# Root rule (API).
# --------------------------------------------------------------------------- #

def _repository_roots() -> list:
    """The platform repository's work tree and every linked worktree. The repository
    is the one holding this file: found by its `.git` (a folder, or a worktree's
    `gitdir:` file), else — an install with no git metadata — the tree this file sits
    in (core/deploy/tools -> its root)."""
    here = Path(__file__).resolve().parent
    top = None
    for cand in (here,) + tuple(here.parents):
        if (cand / ".git").exists():
            top = cand
            break
    if top is None:
        return [here.parents[2]]
    roots = [top]
    git = top / ".git"
    common = None
    if git.is_dir():
        common = git
    else:
        try:
            text = git.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            text = ""
        m = re.match(r"gitdir:\s*(.+)$", text)
        if m:
            gitdir = Path(m.group(1).strip())
            if not gitdir.is_absolute():
                gitdir = top / gitdir
            gitdir = gitdir.resolve()
            commondir = gitdir / "commondir"
            if commondir.is_file():
                common = (gitdir / commondir.read_text(encoding="utf-8").strip()).resolve()
            else:
                common = gitdir.parent.parent
    if common is not None:
        if common.name == ".git":
            roots.append(common.parent)
        worktrees = common / "worktrees"
        if worktrees.is_dir():
            for entry in sorted(worktrees.iterdir()):
                pointer = entry / "gitdir"
                if pointer.is_file():
                    target = Path(pointer.read_text(encoding="utf-8").strip())
                    roots.append(target.parent if target.name == ".git" else target)
    out = []
    for r in roots:
        r = r.resolve()
        if r not in out:
            out.append(r)
    return out


def in_platform_repository(path) -> bool:
    """True when the resolved `path` is inside the platform repository's work tree
    or any of its linked worktrees (the ROOT rule's repository limb)."""
    p = Path(path).resolve()
    return any(p == r or r in p.parents for r in _repository_roots())


def _inside(path: Path, folder: Path) -> bool:
    """`path` is `folder` or lies under it: by path, or by the folder's identity on disk,
    so another spelling of one folder (a volume that ignores case) is still that folder."""
    if path == folder or folder in path.parents:
        return True
    for p in (path,) + tuple(path.parents):
        try:
            if os.path.samefile(p, folder):
                return True
        except OSError:
            continue
    return False


def _limb_operator_tree(r: Path, others=()) -> Optional[str]:
    """The projects root: outside the platform repository, with a _config/ folder. The
    two tests are independent."""
    if in_platform_repository(r):
        return ("--root is inside the platform repository's work tree or one of its "
                "worktrees: operator records are never admitted to a repository "
                "(instance-data-placement-standard.md § Protections)")
    if not (r / CONFIG_DIR).is_dir():
        return f"--root has no {CONFIG_DIR}/ folder, so it is not a projects root"
    return None


def _limb_memory_store(r: Path, others=()) -> Optional[str]:
    """The operator's auto-memory store. Six tests in order, each with its own text, and
    none names a path."""
    if any(_inside(r, top) for top in _repository_roots()):
        return ("--memory-root is inside the platform repository's work tree or one of its "
                "worktrees: the memory store is never kept in a repository "
                "(instance-data-placement-standard.md § Protections)")
    home = Path.home().resolve()
    if not _inside(r, home) or _inside(home, r):
        return "--memory-root is not a folder beneath your home folder"
    try:
        index = stat.S_ISREG(os.lstat(r / MEMORY_INDEX).st_mode)
    except OSError:
        index = False
    if not index:
        return f"--memory-root holds no {MEMORY_INDEX} file, so it is not a memory store"
    if os.path.lexists(r / CONFIG_DIR):
        return f"--memory-root holds a {CONFIG_DIR}/ folder, so it is a projects root, not a memory store"
    for name in OPERATOR_CONFIG_FILES:
        if os.path.lexists(r / name):
            return f"--memory-root holds {name}, so it is an operator config folder, not a memory store"
    for other in others:
        o = Path(other).resolve()
        if _inside(r, o) or _inside(o, r):
            return ("--memory-root is, holds or lies inside --root or --workspace-root: the "
                    "memory store and the workspace are separate folders")
    return None


def _limb_config_root(r: Path, others=()) -> Optional[str]:
    """The folder that holds the operator config. Five tests in order, each with its own
    text, and none names a path."""
    if any(_inside(r, repository) for repository in _repository_roots()):
        return ("--config-root is inside the platform repository's work tree or one of its "
                "worktrees: the operator config is never kept in a repository "
                "(instance-data-placement-standard.md § Protections)")
    try:
        config = stat.S_ISREG(os.lstat(r / CONFIG_FILE).st_mode)
    except OSError:
        config = False
    if not config:
        return (f"--config-root holds no {CONFIG_FILE} file (a link is not one), so it is not an "
                f"operator config folder")
    if os.path.lexists(r / MEMORY_INDEX):
        return f"--config-root holds {MEMORY_INDEX}, so it is a memory store, not an operator config folder"
    if os.path.lexists(r.joinpath(CONFIG_DIR)):
        return (f"--config-root holds a {CONFIG_DIR}/ folder, so it is a projects root, not an "
                f"operator config folder")
    for other in others:
        o = Path(other).resolve()
        if _inside(o, r) or _inside(r, o):
            return ("--config-root is, holds or lies inside --root: the operator config and the "
                    "projects folder are separate folders")
    return None


# One limb per root class, taking the resolved root and the run's other roots.
ROOT_LIMBS = {OPERATOR_TREE: _limb_operator_tree, MEMORY_STORE: _limb_memory_store,
              CONFIG_ROOT: _limb_config_root}


def validate_root(root, write_class, role=OPERATOR_TREE, *, others=()) -> Optional[str]:
    """The refusal reason for running `write_class` against `root` as its `role` root
    class, or None. A class that names no root class in WRITE_ROOTS (an unknown one) is
    refused, and so is a role the class does not write to. The role's limb in ROOT_LIMBS
    then judges the root; `others` are the run's other roots."""
    roles = WRITE_ROOTS.get(write_class)
    if not roles:
        return f"write class {write_class!r} names no root class: refused"
    if role not in roles or role not in ROOT_LIMBS:
        return f"write class {write_class!r} does not write to a {role!r} root: refused"
    return ROOT_LIMBS[role](Path(root).resolve(), others)


# --------------------------------------------------------------------------- #
# Record classes.
# --------------------------------------------------------------------------- #

def _classify(rel: str, scalars: dict, status: str) -> Optional[str]:
    """The owner-key row's SET class for a record, from its frontmatter; no rule of
    its own for shared records (the composer's shared_record_class decides)."""
    if status == "no-file" or _in_project_folder(rel):
        return None
    et = scalars.get("entity_type") if status == "ok" else None
    if et in ADOPTER_TYPES:
        return et
    parts = rel.split("/")
    if len(parts) >= 2 and parts[-1] == PROJECT_RECORD and parts[0] not in (CONFIG_DIR, SHARED_DIR):
        return "Project"
    return _composer().shared_record_class(rel, scalars, status)


def eligible(root, rel_path) -> Optional[str]:
    """The class the owner-key row admits for SET: "Person" | "System" | "Vendor" |
    "Portfolio" | "Project" | "shared-page", or None."""
    scalars, status = read_frontmatter(Path(root) / rel_path)
    return _classify(rel_path, scalars, status)


class _View:
    """The tree as a plan sees it: declared creates first, then disk. Every disk read
    is recorded as consulted, so the digest binds what decided the plan."""

    def __init__(self, root: Path, creates=()):
        self.root = root
        self.creates = {p: b for p, b in creates}
        self.consulted = {}
        self._fm = {}

    def consult(self, rel: str) -> None:
        if rel in self.creates:
            return
        sha = _sha_file(self.root / rel)
        if sha is not None:
            self.consulted[rel] = sha

    def data(self, rel: str) -> Optional[bytes]:
        if rel in self.creates:
            return self.creates[rel]
        try:
            data = (self.root / rel).read_bytes()
        except OSError:
            return None
        self.consulted[rel] = _sha(data)
        return data

    def frontmatter(self, rel: str) -> tuple:
        if rel not in self._fm:
            data = self.data(rel)
            self._fm[rel] = ({}, "no-file") if data is None else _read_fm_data(data)
        return self._fm[rel]

    def key(self, rel: str) -> Optional[str]:
        scalars, status = self.frontmatter(rel)
        if status != "ok":
            return None
        return (scalars.get(KEY) or "").strip() or None

    def classify(self, rel: str) -> Optional[str]:
        scalars, status = self.frontmatter(rel)
        return _classify(rel, scalars, status)

    def consulted_tuple(self) -> tuple:
        return tuple(sorted(self.consulted.items()))


def _project_records(root: Path) -> list:
    out = []
    for p in sorted(root.rglob(PROJECT_RECORD)):
        if not p.is_file() or not is_corpus_path(p, root):
            continue
        rel = p.relative_to(root).as_posix()
        parts = rel.split("/")
        if len(parts) >= 2 and parts[0] not in (CONFIG_DIR, SHARED_DIR) and not _in_project_folder(rel):
            out.append(rel)
    return out


def _portfolio_of(view: _View, project_rel: str, portfolios: list) -> Optional[str]:
    """A project's portfolio, by the composer's membership: its `portfolio_id`; with
    none, the one active portfolio when exactly one is active."""
    scalars, status = view.frontmatter(project_rel)
    pid = (scalars.get("portfolio_id") or "").strip() if status == "ok" else ""
    if pid:
        return pid
    active = sorted({p for _r, p, st in portfolios if st == "active"})
    return active[0] if len(active) == 1 else None


# --------------------------------------------------------------------------- #
# The block writer (bytes end to end, so CRLF survives).
# --------------------------------------------------------------------------- #

def _lines(data: bytes) -> list:
    lines = data.splitlines(keepends=True)
    text = data.decode("utf-8", errors="replace")
    if len(text.splitlines()) != len(lines):
        raise WriterRefusal("the file holds a line separator other than LF, CRLF or CR, "
                            "which the shared reader and the writer would number differently")
    return lines


def _eol(lines: list) -> bytes:
    return b"\r\n" if lines and lines[0].endswith(b"\r\n") else b"\n"


def _body(line: bytes) -> bytes:
    return line.rstrip(b"\r\n")


def _fence(lines: list) -> Optional[int]:
    """The closing fence's index; None when the file has no frontmatter. Raises on an
    unclosed block. Cross-checked against _frontmatter.frontmatter_end."""
    if not lines or _body(lines[0]).strip() != b"---":
        return None
    for i in range(1, len(lines)):
        if _body(lines[i]).strip() == b"---":
            text = b"".join(lines).decode("utf-8", errors="replace")
            if frontmatter_end(text=text) != i:
                raise WriterRefusal("the frontmatter fence reads differently to the shared reader")
            return i
    raise WriterRefusal("the frontmatter block is not closed")


def _is_key_line(line: bytes, field: str) -> bool:
    body = _body(line)
    if not body or body[:1] in (b" ", b"\t") or b":" not in body:
        return False
    return body.split(b":", 1)[0].strip() == field.encode("utf-8")


def _extent(lines: list, close: int, field: str) -> Optional[tuple]:
    """[start, end) of `field`'s key line and its continuation inside the block: its
    indented lines and, under a key with no inline value, a list written at column 0.
    A blank line belongs to the block only when a continuation line follows it."""
    hits = [i for i in range(1, close) if _is_key_line(lines[i], field)]
    if len(hits) > 1:
        raise WriterRefusal(f"the key {field!r} appears {len(hits)} times at the top level")
    if not hits:
        return None
    start = hits[0]
    inline = _body(lines[start]).split(b":", 1)[1].strip()

    def continuation(body: bytes) -> bool:
        if body[:1] in (b" ", b"\t") and body.strip():
            return True
        return not inline and body.startswith(b"-")

    end = start + 1
    while end < close:
        body = _body(lines[end])
        if not body.strip():
            nxt = end + 1
            while nxt < close and not _body(lines[nxt]).strip():
                nxt += 1
            if nxt < close and continuation(_body(lines[nxt])):
                end = nxt
                continue
            break
        if not continuation(body):
            break
        end += 1
    return start, end


def _check_value(field: str, op: str, value) -> None:
    if op == "clear":
        if value is not None:
            raise WriterRefusal(f"a clear of {field!r} carries a value")
        return
    if op != "set":
        raise WriterRefusal(f"op {op!r} is not set or clear")
    if isinstance(value, tuple):
        if not value:
            raise WriterRefusal(f"an empty block for {field!r}: write the scalar '[]' instead")
        for line in value:
            if not isinstance(line, str) or not line.strip():
                raise WriterRefusal(f"a block line of {field!r} is empty or not text")
            if not (line[:1].isspace() or line.startswith("-")):
                raise WriterRefusal(f"a block line of {field!r} is neither indented nor a list item")
    elif isinstance(value, str):
        if not value or value != value.strip():
            raise WriterRefusal(f"the value of {field!r} is empty or padded")
    else:
        raise WriterRefusal(f"the value of {field!r} is neither text nor block lines")
    for line in _value_lines(value):
        if "#" in line:
            raise WriterRefusal(f"the value of {field!r} contains '#', which the shared reader "
                                "keeps as content")
        if "\r" in line or "\n" in line:
            raise WriterRefusal(f"the value of {field!r} contains a line break")


def _set_lines(field: str, value, eol: bytes) -> list:
    if isinstance(value, tuple):
        return [f"{field}:".encode("utf-8") + eol] + [line.encode("utf-8") + eol for line in value]
    return [f"{field}: {value}".encode("utf-8") + eol]


def _write_block(data: bytes, field: str, op: str, value) -> bytes:
    """One edit: set `field` (a bare scalar, or `field:` plus block lines) or clear it,
    as a whole top-level block. Refuses a duplicate key, an unclosed block, a value
    with '#', and a clear of an absent key. A file with no frontmatter gains a block."""
    _check_value(field, op, value)
    lines = _lines(data)
    eol = _eol(lines)
    close = _fence(lines)
    if close is None:
        if op == "clear":
            raise WriterRefusal(f"no frontmatter, so no {field!r} to clear")
        return b"".join([b"---" + eol] + _set_lines(field, value, eol) + [b"---" + eol] + lines)
    ext = _extent(lines, close, field)
    if op == "set":
        seg = _set_lines(field, value, eol)
        if ext is None:
            lines[close:close] = seg
        else:
            lines[ext[0]:ext[1]] = seg
    else:
        if ext is None:
            raise WriterRefusal(f"{field!r} is absent, so there is nothing to clear")
        del lines[ext[0]:ext[1]]
    return b"".join(lines)


def _apply_edits(data: bytes, edits: list) -> bytes:
    for field, op, value in edits:
        data = _write_block(data, field, op, value)
    return data


def _planned_delta(before: bytes, edits: list) -> int:
    """The line delta the planned edits make to the frontmatter block, measured on the
    before bytes, independently of the writer."""
    lines = _lines(before)
    close = _fence(lines)
    delta = 0 if close is not None else 2
    for field, op, value in edits:
        old = 0
        if close is not None:
            ext = _extent(lines, close, field)
            old = ext[1] - ext[0] if ext else 0
        new = 0 if op == "clear" else (1 + len(value) if isinstance(value, tuple) else 1)
        delta += new - old
    return delta


def _protection_entries(data: Optional[bytes]) -> int:
    """How many `protection` entries a record's bytes carry (0 when absent)."""
    if not data:
        return 0
    lines = _lines(data)
    close = _fence(lines)
    if close is None:
        return 0
    ext = _extent(lines, close, "protection")
    if ext is None:
        return 0
    return _protection_count_from_value(
        _body(lines[ext[0]]).split(b":", 1)[1].strip().decode("utf-8", errors="replace"),
        [_body(l).decode("utf-8", errors="replace") for l in lines[ext[0] + 1:ext[1]]])


def _protection_count_from_value(inline: str, block: list) -> int:
    if inline:
        inner = inline.strip()
        if inner.startswith("[") and inner.endswith("]"):
            inner = inner[1:-1].strip()
            return 0 if not inner else len([x for x in inner.split(",") if x.strip()]) or 1
        return 1
    items = [l for l in block if l.lstrip().startswith("-")]
    if not items:
        return 0
    indent = min(len(l) - len(l.lstrip()) for l in items)
    return len([l for l in items if len(l) - len(l.lstrip()) == indent])


# --------------------------------------------------------------------------- #
# The owner-key producer.
# --------------------------------------------------------------------------- #

def build_key_plan(root, organization_id, records, *, clear=False) -> Plan:
    """The owner-key plan for `records` (paths relative to root): SET to
    `organization_id`, or CLEAR. Keying a Portfolio adds, in the same act, the clear of
    each member Project's fallback naming the same chain head, except of a member that belongs to
    a closed or an archived organization: admit() stops such an act. Nothing already in place is
    planned, so a second run plans nothing. admit() judges the result."""
    root = Path(root).resolve()
    view = _View(root)
    try:
        orgs, heads = _organizations(root)
        portfolios = _portfolios(root)
    except HarnessStop as exc:
        return Plan(root, PRODUCER, (), (str(exc),), ())
    cp = _composer()
    for _oid, (rel, _state, _tgt) in sorted(orgs.items()):
        view.consult(rel)
    for rel, _pid, _state in portfolios:
        view.consult(rel)
    target_head = None
    if not clear and organization_id is not None:
        target_head = NEUTRAL if organization_id == NEUTRAL else heads.get(organization_id)
    projects = None
    acts = []
    for rel in dict.fromkeys(records):
        raw = view.key(rel)
        cls = view.classify(rel)
        if clear:
            if raw is None:
                continue
            acts.append(Act(f"clear the owner key of {rel}", (Change(
                rel, "clear", KEY, None, "owner-key",
                f"{cls or 'non-adopter'} carrying {raw}; clear it (CW-7, org(record) unchanged)"),)))
            continue
        if raw == organization_id:
            continue
        changes = [Change(rel, "set", KEY, organization_id, "owner-key",
                          f"{cls or 'record'} {'unkeyed' if raw is None else 'keyed ' + raw}; "
                          f"key it to {organization_id} (CW-7)")]
        if cls == "Portfolio" and target_head not in (None, NEUTRAL):
            scalars, _status = view.frontmatter(rel)
            pid = (scalars.get("portfolio_id") or "").strip()
            if projects is None:
                projects = _project_records(root)
                ended = _ended_project(root, orgs, heads, portfolios)
            for member in projects:
                if _portfolio_of(view, member, portfolios) != pid:
                    continue
                mraw = view.key(member)
                if mraw is None:
                    continue
                disp, mhead = cp.owner_key_disposition(mraw, orgs, heads)
                if disp == "ok" and mhead == target_head and ended(member) is None:
                    changes.append(Change(
                        member, "clear", KEY, None, "owner-key",
                        f"member project of portfolio {pid}: its fallback {mraw} names the "
                        f"organization its Portfolio now carries (§ 3.0d, V-PRJ-12)"))
        acts.append(Act(f"key {rel} to {organization_id}", tuple(changes)))
    return Plan(root, PRODUCER, tuple(acts), (), view.consulted_tuple())


# --------------------------------------------------------------------------- #
# The memory-note producer. It lists every note and classifies none: which note holds an
# organization's facts is the operator's call, made note by note.
# --------------------------------------------------------------------------- #

_LINK_RE = re.compile(r"\]\(\s*(?:<([^>]*)>|((?:[^()\s]|\([^()\s]*\))+))")
_WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")


def _note_refusal(name) -> Optional[str]:
    """Why `name` cannot name a note, or None."""
    if name == MEMORY_INDEX:
        return "the memory store's index is not a note"
    if not isinstance(name, str) or not name.endswith(".md") or name.startswith(".") \
            or "/" in name or "\\" in name:
        return ("a note is named by its file name in the memory store, <name>.md, with no "
                "folder and no leading dot")
    return None


def _read_store(memory_root: Path) -> dict:
    """{name: bytes} for MEMORY.md and every note: the store's direct children that are
    regular files and not links."""
    out = {}
    for name in sorted(os.listdir(memory_root)):
        if name != MEMORY_INDEX and _note_refusal(name):
            continue
        if stat.S_ISREG(os.lstat(memory_root / name).st_mode):
            out[name] = (memory_root / name).read_bytes()
    return out


def _linked_notes(text: str) -> set:
    """The .md files that `text`'s Markdown links name, a leading `./` and a `#fragment`
    dropped and percent-escapes decoded."""
    out = set()
    for m in _LINK_RE.finditer(text):
        target = urllib.parse.unquote((m.group(1) or m.group(2) or "").split("#", 1)[0].strip())
        while target.startswith("./"):
            target = target[2:]
        if target.endswith(".md") and "://" not in target:
            out.add(target)
    return out


def _wikilinks(text: str) -> set:
    return {m.group(1).strip() for m in _WIKILINK_RE.finditer(text)}


def _index_lines(index: bytes, note: str, names: set) -> tuple:
    """(MEMORY.md's line numbers, from 1, that link `note`, those of them that link another
    note too). `names` are what a wikilink may call the note."""
    lines, shared = [], []
    for n, raw in enumerate(index.splitlines(keepends=True), 1):
        text = raw.decode("utf-8", errors="replace")
        files = _linked_notes(text)
        if note in files:
            lines.append(n)
            if files - {note} or _wikilinks(text) - names:
                shared.append(n)
    return tuple(lines), tuple(shared)


def _one_form(text: str) -> str:
    """`text` in one Unicode form and one case."""
    return unicodedata.normalize("NFC", text.casefold())


def _as_read(text: str) -> str:
    """`text` with HTML entities and percent-escapes decoded, in one Unicode form and one case."""
    return _one_form(html.unescape(urllib.parse.unquote(text)))


def _other_lines(index: bytes, names: set, lines: tuple) -> tuple:
    """MEMORY.md's line numbers, from 1, that may name the note and are not in `lines`, the ones
    that go with it: the words of one of its `names` in order, whatever stands between them,
    and not as part of a longer hyphenated name."""
    words = [re.findall(r"[^\W_]+", _as_read(name)) for name in names]
    forms = [re.compile(r"(?<![^\W_])(?<![^\W_][-_])" + r"[\W_]+".join(map(re.escape, w)) + r"(?![-_]?[^\W_])")
             for w in words if w]
    return tuple(n for n, raw in enumerate(index.splitlines(keepends=True), 1)
                 if n not in lines and any(f.search(_as_read(raw.decode("utf-8", errors="replace")))
                                           for f in forms))


def _without_lines(index: bytes, numbers) -> bytes:
    """MEMORY.md without the numbered lines, every other byte kept."""
    drop = set(numbers)
    return b"".join(raw for n, raw in enumerate(index.splitlines(keepends=True), 1) if n not in drop)


def _ask_resolver(call: str, target, root: Path, workspace_root: Path, leak_risk, **kw):
    """One answer from the path resolver. Its refusal is a stop that carries its class
    tokens, never a path."""
    rp = _resolver()
    try:
        if leak_risk is None:
            leak_risk = rp._leak_risk_paths(workspace_root)
        return getattr(rp, call)(target, root=root, workspace_root=workspace_root,
                                 leak_risk=leak_risk, **kw)
    except (rp.ResolverConfigError, rp.ResolverPathError) as exc:
        raise HarnessStop("the path resolver refuses: " + " ".join(str(a) for a in exc.args))


def _counted(heads, orgs: dict) -> list:
    """[(how many, whose)] for a line that counts what closed or archived organizations own,
    given the organization of each file (contract § 8.5): one entry for each organization, by
    its id and state."""
    return [(n, _composer().ended_label(head, orgs)) for head, n in sorted(collections.Counter(heads).items())]


def _ended_head(disp, head, orgs: dict, heads: dict) -> Optional[str]:
    """The composer's ended_owner() for a rule that also runs with one organization, where no
    reader looks at a state."""
    return _composer().ended_owner(disp, head, orgs) if len(set(heads.values())) > 1 else None


def _ended_project(root: Path, orgs: dict, heads: dict, portfolios: list):
    """`ended(project)`: the closed or archived organization the composer's naming_rule() gives a
    project to, or None. Nothing is read while no organization has ended."""
    cp, current = _composer(), set(heads.values())
    if len(current) < 2 or all(orgs[head][1] == "active" for head in current):
        return lambda rel: None
    whose = cp.naming_rule(root, orgs, heads, portfolios, cp.portfolio_owner_keys(root, portfolios))
    return lambda rel: cp.ended_owner(*whose(root / rel), orgs)


def _placed(whose, root: Path, rels) -> dict:
    """{path: (disposition, organization)} for each of these files that lies in a project the
    composer's naming_rule() gives to an organization. It gives no other file to one."""
    found = {rel: whose(root / rel) for rel in rels}
    return {rel: got for rel, got in found.items() if got[0] == "ok"}


def _ended_files(root: Path, rels, workspace_root=None) -> tuple:
    """`({path: organization_id}, orgs)`: which of these files a line counts instead of naming,
    by the composer's ended_owner(). A file in a project is its project's, by the composer's
    naming_rule(). Whose any other file is, the path resolver says; when a damaged record keeps
    it from answering, the file's own key does. A file that is nobody's, or whose owner cannot
    be told, is not in the answer: the line names it. The caller leaves out the files its run
    changes, which the preview named."""
    cp, rp = _composer(), _resolver()
    try:
        orgs, heads = _organizations(root)
    except HarnessStop:
        return {}, {}
    current = set(heads.values())
    if len(current) < 2 or not rels or all(orgs[head][1] == "active" for head in current):
        return {}, orgs
    workspace_root = Path(workspace_root or root.parent)

    def by_key(rel: str) -> tuple:
        return cp.owner_key_disposition(read_frontmatter(root / rel)[0].get(KEY), orgs, heads)

    def owner(rel: str, run, leak_risk) -> tuple:
        try:
            res = _ask_resolver("resolve_path", root / rel, root, workspace_root, leak_risk, context=run)
        except HarnessStop:
            return by_key(rel)
        return "ok" if res.cls == "resolved" else res.cls, res.organization_id

    placed = _placed(cp.naming_rule(root, orgs, heads, workspace_root=workspace_root), root, rels)
    others = [rel for rel in rels if rel not in placed]
    try:
        with rp.run_context(root=root, workspace_root=workspace_root) as run:
            leak_risk = rp._leak_risk_paths(workspace_root)
            placed.update({rel: owner(rel, run, leak_risk) for rel in others})
    except (rp.ResolverConfigError, rp.ResolverPathError):
        placed.update({rel: by_key(rel) for rel in others})
    ended = {rel: cp.ended_owner(*placed[rel], orgs) for rel in rels}
    return {rel: head for rel, head in ended.items() if head is not None}, orgs


def _ownership_refusal(root: Path, workspace_root: Path, dest_rel: str, organization_id: str,
                       leak_risk, payload_text=None) -> Optional[str]:
    """Why a file at `dest_rel` would not be `organization_id`'s, or None. The one ownership
    test of the class: admission asks it with the note's text, and V4 of the file itself."""
    try:
        res = _ask_resolver("resolve_path", root / dest_rel, root, workspace_root, leak_risk,
                            payload_text=payload_text)
    except HarnessStop as exc:
        return str(exc)
    if (res.cls, res.rung, res.organization_id) != ("resolved", "owned-paths", organization_id):
        return (f"the path resolver answers {res.cls} at {res.rung}"
                + (f" ({res.reason})" if res.reason else "")
                + f", not {organization_id} at owned-paths")
    return None


class _MemoryMove:
    """What decides a relocation plan, read once: the store's files, the Organization
    records, the home of each active organization, and why no move is offered, if so.

    A move is offered only when two or more organizations hold and every active one has a
    home, so a moved fact is never out of its reader's view. What a home is belongs to the
    path resolver (core/disciplines/memory-architecture.md § 2, "The organization home")."""

    def __init__(self, root: Path, memory_root: Path, workspace_root: Path):
        self.root, self.workspace_root = root, workspace_root
        self.files = _read_store(memory_root)
        self.orgs, self.heads = _organizations(root)
        rp = _resolver()
        try:
            self.leak_risk = rp._leak_risk_paths(workspace_root)
        except rp.ResolverPathError as exc:
            raise HarnessStop(f"the path resolver refuses: {exc.args[0]}")
        self.homes = {}
        self.withheld = []
        current = sorted(set(self.heads.values()))
        if len(current) < 2:
            self.withheld.append("fewer than two organizations hold, so no organization has a "
                                 "home and every note stays")
            return
        homeless = []
        for oid in current:
            if self.orgs[oid][1] != "active":
                continue
            try:
                home = _ask_resolver("organization_home", oid, root, workspace_root, self.leak_risk)
            except HarnessStop as exc:
                self.withheld.append(f"{oid}: {exc}")
                continue
            if home is None:
                homeless.append(oid)
            else:
                self.homes[oid] = home.relative_to(rp._normalize(root)).as_posix()
        if homeless:
            self.withheld.append(f"no home yet for {', '.join(homeless)}: a move waits until every "
                                 f"active organization has one. Give each an owned_paths entry "
                                 f"under the projects folder (docs/organizations.md, Take on a "
                                 f"client)")

    def judge(self, note: str, organization_id: str, moving: set) -> tuple:
        """(the Relocation that moves `note`, or None; its stops)."""
        where = f"{MEMORY_PREFIX}{note}"
        bad = _note_refusal(note)
        if bad:
            return None, [f"{where}: {bad}: refused"]
        if self.withheld:
            return None, [f"{where}: no move is offered: {why}" for why in self.withheld]
        data = self.files.get(note)
        if data is None:
            return None, [f"{where}: no such note: a note is a regular file, not a link, directly "
                          f"in the memory store"]
        head = self.heads.get(organization_id)
        if head is None:
            return None, [f"{where}: {organization_id!r} resolves to no Organization: refused"]
        if head not in self.homes:
            return None, [f"{where}: organization {head} is {self.orgs[head][1] or 'unset'}, not "
                          f"active, so it takes no new fact: refused"]
        stops = []
        dest_rel = f"{self.homes[head]}/{FACTS_DIR}/{note}"
        if os.path.lexists(self.root / dest_rel):
            stops.append(f"{where}: {dest_rel} exists: a move never overwrites")
        parent = (self.root / dest_rel).parent
        while parent != self.root:
            if os.path.lexists(parent) and not parent.is_dir():
                stops.append(f"{where}: {parent.relative_to(self.root).as_posix()} is not a "
                             f"folder: refused")
            parent = parent.parent
        why = _ownership_refusal(self.root, self.workspace_root, dest_rel, head, self.leak_risk,
                                 data.decode("utf-8", errors="replace"))
        if why:
            stops.append(f"{where}: {dest_rel}: {why}: refused")
        scalars, _status = _read_fm_data(data)
        names = {note[:-len(".md")], (scalars.get("name") or "").strip()} - {""}
        index = self.files.get(MEMORY_INDEX, b"")
        lines, shared = _index_lines(index, note, names)
        other = _other_lines(index, names, lines)
        if shared:
            stops.append(f"{where}: {MEMORY_INDEX} line {', '.join(map(str, shared))} links another "
                         f"note too: give each note its own line first")
        inbound = []
        for name, body in self.files.items():
            if name == note or name in moving:
                continue
            text = (_without_lines(body, lines) if name == MEMORY_INDEX else body) \
                .decode("utf-8", errors="replace")
            if note in _linked_notes(text) or names & _wikilinks(text):
                inbound.append(name)
        return Relocation(note, head, self.homes[head], dest_rel, _sha(data), lines, other,
                          tuple(inbound)), stops


def build_relocation_plan(root, memory_root, workspace_root, approvals) -> Plan:
    """The memory-note plan for `approvals`, pairs of (note, organization_id): the operator's
    call, one pair per note. Every note in the store is listed; one that is not approved
    stays. With no approvals the plan is that list and changes nothing. admit() judges it."""
    root, memory_root, workspace_root = (Path(p).resolve() for p in (root, memory_root, workspace_root))
    plan = Plan(root, PRODUCER, (), (), (), memory_root=memory_root, workspace_root=workspace_root)
    try:
        move = _MemoryMove(root, memory_root, workspace_root)
    except HarnessStop as exc:
        return dataclasses.replace(plan, stops=(str(exc),))
    except OSError as exc:
        return dataclasses.replace(plan, stops=(f"the memory store cannot be read: "
                                                f"{_error_text(exc, root, memory_root)}",))
    view = _View(root)
    for _oid, (rel, _state, _tgt) in sorted(move.orgs.items()):
        view.consult(rel)
    moving = {note for note, _oid in approvals}
    relocations, stops = [], []
    for note, organization_id in sorted(approvals):
        if sum(n == note for n, _o in approvals) > 1:
            stops.append(f"{MEMORY_PREFIX}{note}: named more than once: refused")
            continue
        relocation, bad = move.judge(note, organization_id, moving)
        stops.extend(bad)
        if relocation is not None:
            relocations.append(relocation)
    return dataclasses.replace(
        plan, stops=tuple(dict.fromkeys(stops)), consulted=view.consulted_tuple(),
        relocations=tuple(relocations), withheld=tuple(move.withheld),
        memory_files=tuple(sorted((name, _sha(data)) for name, data in move.files.items())))


def _relocation_stops(plan: Plan) -> list:
    """admit()'s judgement of the memory-note class: each move is derived again, and a plan
    that says anything else is refused."""
    if not plan.relocations:
        return []
    if plan.producer != PRODUCER:
        return [f"memory-note: producer {plan.producer!r} is not {PRODUCER}: refused"]
    if plan.creates or any(a.changes for a in plan.acts):
        return ["memory-note: a plan that moves notes carries no Change and no create: refused"]
    if plan.memory_root is None or plan.workspace_root is None:
        return ["memory-note: the plan names no memory store and workspace root: refused"]
    try:
        move = _MemoryMove(Path(plan.root).resolve(), Path(plan.memory_root).resolve(),
                           Path(plan.workspace_root).resolve())
    except HarnessStop as exc:
        return [str(exc)]
    except OSError as exc:
        return [f"the memory store cannot be read: {_error_text(exc, plan.root, plan.memory_root)}"]
    moving = {r.note for r in plan.relocations}
    stops = []
    for r in plan.relocations:
        derived, bad = move.judge(r.note, r.organization_id, moving)
        stops.extend(bad)
        if derived is not None and derived != r:
            stops.append(f"{MEMORY_PREFIX}{r.note}: the planned move is not the one the store and the "
                         f"records give; preview again: refused")
    if len(moving) != len(plan.relocations):
        stops.append("memory-note: one note is moved twice in one plan: refused")
    return stops


# --------------------------------------------------------------------------- #
# The tracker-organization producer. The operator config is read through the platform's one
# tracker reader (core/hooks/lib/tracker-config.sh). The scan here only finds the line a key
# goes in after, and the plan stops when the two do not see the same trackers.
# --------------------------------------------------------------------------- #

_CONFIG_LINE_RE = re.compile(rb"[^\n]*\n|[^\n]+")
_SECTION_RE = re.compile(rb"[ \t]*\[")
_TRACKER_RE = re.compile(rb"[ \t]*\[trackers\.([^\]]+)\]")
_TRACKER_KEY_RE = re.compile(rb"[ \t]*(?:platform|identifier|scope)[ \t]*=")
_TRACKER_ORG_RE = re.compile(rb"[ \t]*[\"']?organization[\"']?[ \t]*=")
_STRING_OR_COMMENT_RE = re.compile(rb"\"(?:\\.|[^\"\\])*\"|'[^']*'|#[^\n]*")
_MULTILINE_RE = re.compile(rb"(?m)^[ \t]*[^ \t#\n][^\n]*(?:\"\"\"|''')")


def _tracker_rows(path: Path) -> list:
    """The tracker reader's rows for one file, as it prints them: id, platform, identifier,
    scope and organization, tab-separated. A reader that is missing or fails is a stop,
    never a skip."""
    lib = Path(__file__).resolve().parents[2] / "hooks" / "lib" / "tracker-config.sh"
    if not lib.is_file():
        raise HarnessStop("the tracker reader core/hooks/lib/tracker-config.sh is not in this "
                          "tool's tree, so no tracker can be read or verified")
    proc = subprocess.run(["/bin/bash", "-c", '. "$1" && tracker_config_emit "$2"', "_", str(lib),
                           str(path)], capture_output=True, env={"PATH": "/usr/bin:/bin"}, check=False)
    if proc.returncode != 0 or proc.stderr:
        raise HarnessStop("the tracker reader core/hooks/lib/tracker-config.sh did not run")
    return proc.stdout.decode("utf-8", errors="replace").split("\n")[:-1]


def _tracker_blocks(data: bytes) -> list:
    """[(tracker id, the line a key goes in after, whether an organization key is there, whether
    a value opens an array and does not end it on its line)] for each [trackers.<id>] block in
    file order, lines numbered from 1. A key goes in after the block's last platform, identifier
    or scope line, or after its header when it has none. After an array that spans lines, this
    scan cannot tell where the block's keys end."""
    blocks, block = [], None
    for n, line in enumerate(_CONFIG_LINE_RE.findall(data), 1):
        if _SECTION_RE.match(line):
            m = _TRACKER_RE.match(line)
            block = None
            if m:
                block = [re.sub(rb"[\"']", b"", m.group(1)).decode("utf-8", errors="replace"), n, False, False]
                blocks.append(block)
        elif block is not None:
            if _TRACKER_KEY_RE.match(line):
                block[1] = n
            elif _TRACKER_ORG_RE.match(line):
                block[2] = True
            bare = _STRING_OR_COMMENT_RE.sub(b"", line)
            block[3] = block[3] or bare.count(b"[") > bare.count(b"]")
    return [tuple(b) for b in blocks]


def _organization_line(edit: ConfigEdit) -> bytes:
    return f'organization = "{edit.organization_id}"'.encode("utf-8")


def _with_tracker_keys(data: bytes, edits) -> bytes:
    """The operator config with each edit's `organization` line added and every other byte
    kept. The new line takes the ending of the line it follows; after a last line that has
    no ending, it has none either."""
    lines = _CONFIG_LINE_RE.findall(data)
    for e in sorted(edits, key=lambda e: e.after_line, reverse=True):
        above, key = lines[e.after_line - 1], _organization_line(e)
        eol = b"\r\n" if (above if above.endswith(b"\n") else lines[0]).endswith(b"\r\n") else b"\n"
        lines.insert(e.after_line, key + eol if above.endswith(b"\n") else eol + key)
    return b"".join(lines)


def _only_keys_added(base: bytes, data: bytes, edits) -> bool:
    """Whether `data` is `base` plus the planned lines. It takes those lines out of `data`
    again and never calls the writer, so a fault in the writer shows here."""
    lines, edits = _CONFIG_LINE_RE.findall(data), sorted(edits, key=lambda e: e.after_line)
    for k, e in reversed(list(enumerate(edits))):
        if e.after_line + k >= len(lines) or \
                re.sub(rb"\r?\n\Z", b"", lines.pop(e.after_line + k)) != _organization_line(e):
            return False
    less = b"".join(lines)
    if not base.endswith(b"\n") and edits[-1].after_line == len(_CONFIG_LINE_RE.findall(base)):
        less = re.sub(rb"\r?\n\Z", b"", less)     # the ending the last line gained
    return less == base


class _TrackerConfig:
    """What decides a tracker-organization plan, read once: the operator config, the trackers
    the reader sees in it, and the Organization records."""

    def __init__(self, root: Path, config_root: Path):
        self.orgs, self.heads = _organizations(root)
        data = (config_root / CONFIG_FILE).read_bytes()
        self.sha = _sha(data)
        if _MULTILINE_RE.search(data):
            raise HarnessStop(f"{CONFIG_KEY}: it holds a multi-line string, which the tracker reader "
                              f"cannot tell from a key or a section; add the key by hand")
        self.blocks = _tracker_blocks(data)
        self.rows = _tracker_rows(config_root / CONFIG_FILE)
        if [b[0] for b in self.blocks] != [row.split("\t", 1)[0] for row in self.rows]:
            raise HarnessStop(f"{CONFIG_KEY}: the tracker reader does not see the trackers this "
                              f"tool's scan of the file does; add the key by hand")

    def _organization_refusal(self, organization_id) -> Optional[str]:
        """Why a tracker cannot be given to `organization_id`, or None."""
        refusal = _name_refusal(organization_id, self.heads, "a tracker belongs to one")
        state = None if refusal else self.orgs[organization_id][1]
        if refusal or state == "active":
            return refusal
        return f"organization {organization_id} is {state or 'unset'}, not active, so it takes no tracker"

    def judge(self, tracker_id: str, organization_id: str) -> tuple:
        """(the ConfigEdit that gives `tracker_id` its key, or None; whether the tracker
        carries the organization already; the stops)."""
        bad = self._organization_refusal(organization_id)
        if bad:
            return None, False, [f"{CONFIG_KEY}: {bad}: refused"]
        where = f"{CONFIG_KEY}: tracker {tracker_id!r}"
        hits = [i for i, block in enumerate(self.blocks) if block[0] == tracker_id]
        if len(hits) != 1:
            return None, False, [f"{where}: " + (
                f"its [trackers.<id>] header appears {len(hits)} times" if hits else
                "the tracker reader sees no [trackers.<id>] block with that id") + ": refused"]
        _tid, after_line, has_key, open_array = self.blocks[hits[0]]
        if open_array and not has_key:
            return None, False, [f"{where}: a value in its block opens an array and does not end it on "
                                 f"that line, so this tool cannot tell where the block's keys end, and "
                                 f"it adds nothing. Put the array on one line and preview again, or move "
                                 f"the block's other keys above it and add the organization line there by "
                                 f"hand if it has none: refused"]
        fields = self.rows[hits[0]].split("\t")
        if len(fields) != 5:
            return None, False, [f"{where}: a value in its block holds a tab, so the tracker reader's "
                                 f"row for it cannot be split; correct that line by hand first: refused"]
        carried = fields[4]
        if carried == organization_id:
            return None, True, []
        if carried:
            return None, False, [f"{where}: it carries another organization, and this class adds "
                                 f"a missing key but never changes one: refused"]
        if has_key:
            return None, False, [f"{where}: it has an organization key from which the tracker reader "
                                 f"reads no value; correct that line by hand first: refused"]
        return ConfigEdit(tracker_id, organization_id, after_line), False, []


def build_tracker_plan(config_root, projects_root, organization_id, tracker_ids) -> Plan:
    """The tracker-organization plan: `organization = "<organization_id>"` added to each named
    [trackers.<id>] block of <config_root>/operator.toml that has no such key. A tracker that
    carries the organization already is listed and stays. admit() judges the plan."""
    root, config_root = Path(projects_root).resolve(), Path(config_root).resolve()
    plan = Plan(root, PRODUCER, (), (), (), config_root=config_root)
    try:
        config = _TrackerConfig(root, config_root)
    except HarnessStop as exc:
        return dataclasses.replace(plan, stops=(str(exc),))
    except OSError as exc:
        return dataclasses.replace(plan, stops=(f"the operator config cannot be read: "
                                                f"{_error_text(exc, root, None, config_root)}",))
    view = _View(root)
    for _oid, (rel, _state, _tgt) in sorted(config.orgs.items()):
        view.consult(rel)
    edits, bound, stops = [], [], []
    for tracker_id in dict.fromkeys(tracker_ids):
        edit, carried, bad = config.judge(tracker_id, organization_id)
        stops.extend(bad)
        if edit is not None:
            edits.append(edit)
        elif carried:
            bound.append(tracker_id)
    return dataclasses.replace(plan, stops=tuple(dict.fromkeys(stops)), consulted=view.consulted_tuple(),
                               config_edits=tuple(edits), config_sha=config.sha, config_bound=tuple(bound))


def _tracker_stops(plan: Plan) -> list:
    """admit()'s judgement of the tracker-organization class: each edit is derived again, and
    a plan that says anything else is refused."""
    if not plan.config_edits:
        return []
    if plan.producer != PRODUCER:
        return [f"tracker-organization: producer {plan.producer!r} is not {PRODUCER}: refused"]
    if plan.creates or plan.relocations or any(a.changes for a in plan.acts):
        return ["tracker-organization: a plan that edits the operator config carries no Change, no "
                "create and no move: refused"]
    if plan.config_root is None:
        return ["tracker-organization: the plan names no config root: refused"]
    config_root = Path(plan.config_root).resolve()
    try:
        config = _TrackerConfig(Path(plan.root).resolve(), config_root)
    except HarnessStop as exc:
        return [str(exc)]
    except OSError as exc:
        return [f"the operator config cannot be read: {_error_text(exc, plan.root, None, config_root)}"]
    stops = []
    for e in plan.config_edits:
        derived, _carried, bad = config.judge(e.tracker_id, e.organization_id)
        stops.extend(bad)
        if derived != e and not bad:
            stops.append(f"{CONFIG_KEY}: tracker {e.tracker_id!r}: the planned line is not the one the "
                         f"operator config gives; preview again: refused")
    if len({e.tracker_id for e in plan.config_edits}) != len(plan.config_edits):
        stops.append(f"{CONFIG_KEY}: one tracker is edited twice in one plan: refused")
    return stops


# --------------------------------------------------------------------------- #
# The lifecycle producer: one organization closed, archived or reopened (protocol § 3.9).
# --------------------------------------------------------------------------- #

def _calendar_date(value) -> Optional[datetime.date]:
    """`value` as a date when it is a calendar date written YYYY-MM-DD, else None."""
    if not isinstance(value, str) or not _DATE_RE.fullmatch(value):
        return None
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        return None


def _ask_handoff(root: Path, workspace_root: Path, question):
    """`question` put to the handoff tool's Workspace; None when the tool refuses or cannot
    read what it needs."""
    try:
        tool = _handoff_tool()
        try:
            return question(tool.Workspace(root, workspace_root))
        except tool.Refusal:
            return None
    except (HarnessStop, OSError):
        return None


def _handoff_shape(root: Path) -> Optional[str]:
    """What SESSION_STATE.md is, by the handoff tool: `absent`, the `index` or a `handoff`;
    None when that cannot be judged. With no such file the tool is not loaded."""
    if not os.path.lexists(root / CONFIG_DIR / HANDOFF_FILE):
        return "absent"
    return _ask_handoff(root, root, lambda workspace: workspace.shape())


def _superseded_refusal(organization_id: str, orgs: dict, heads: dict) -> Optional[str]:
    """Why a superseded record takes no transition, or None for a current one."""
    head = heads.get(organization_id, organization_id)
    if head == organization_id:
        return None
    return f"this record is superseded; the organization's current record is {orgs[head][0]}: refused"


def _handoff_effects(root: Path, workspace_root: Path, organization_id: str, target: str) -> list:
    """What a change of state means for the session handoffs. A close or an archive that
    meets a shared handoff has no line here: _handoff_stops() stops it."""
    texts = []
    shape = _handoff_shape(root)
    if shape == "index":
        texts.append("the index's row for this organization goes stale; run build-handoff-index.py --apply")
    if target == "active":
        has_home = _ask_handoff(root, workspace_root,
                                lambda workspace: workspace.handoff(organization_id) is not None)
        if shape is None or has_home is None:
            texts.append("could not be judged; run build-handoff-index.py --check")
        if has_home is False:
            texts.append("this organization has no home, so it has no handoff of its own; give it one "
                         "before its first session")
        if shape == "handoff":
            texts.append(f"{HANDOFF_FILE} is still the one shared handoff; give every active organization "
                         f"a home and run build-handoff-index.py --split-to")
    return [("handoff", text) for text in texts]


def _member_effects(view: _View, organization_id: str, orgs: dict, heads: dict, portfolios: list,
                    workspace_root: Path) -> list:
    """The Portfolio records that stay as they are when this organization is closed or
    archived, and the projects the act does not reach."""
    cp, root, out = _composer(), view.root, []
    active = [(rel, pid) for rel, pid, state in portfolios if state == "active"]
    for rel, _pid, _state in portfolios:
        view.consult(rel)
    ended = []                                      # an archive's organization is closed already
    for rel, _pid in active:
        if cp.owner_key_disposition(view.key(rel), orgs, heads) == ("ok", organization_id):
            if cp.ended_owner("ok", organization_id, orgs) is not None:
                ended.append(organization_id)
                continue
            out.append(("portfolio", f"{rel} stays active and keeps its owner key; it composes nothing "
                                     f"while the organization is not active"))
    out += [("portfolio", f"{n} Portfolio record(s) of {whose} stay active and keep their owner key; they compose "
                          f"nothing while the organization is not active") for n, whose in _counted(ended, orgs)]
    pkeys, ended, by_folder = cp.portfolio_owner_keys(root, portfolios), [], []
    whose_project = cp.naming_rule(root, orgs, heads, portfolios, pkeys, workspace_root)
    for rel in _project_records(root):
        scalars, _status = view.frontmatter(rel)
        owner, _head, _record = cp.project_organization(root / rel, root, pkeys, orgs, heads, strict=True)
        told = []
        if owner == "unkeyed":
            told.append(("project", f"{rel} belongs to no organization, so it is not closed with this "
                                    f"one; key it first"))
        if not (scalars.get("portfolio_id") or "").strip() and len({pid for _rel, pid in active}) == 1:
            told.append(("project", f"{rel} names no portfolio, so it counts as part of the one active "
                                    f"portfolio ({active[0][0]})"))
        if told:                                    # the project can be an ended organization's all the same
            head = cp.ended_owner(*whose_project(root / rel), orgs)
            if head is not None:
                (ended if len(told) == 2 or owner != "unkeyed" else by_folder).append(head)
                continue
        out += told
    out += [("project", f"{n} project(s) of {whose} name no portfolio, so each counts as part of the one "
                        f"active portfolio") for n, whose in _counted(ended, orgs)]
    out += [("project", f"{n} project(s) of {whose} carry no owner key, and are its own by the folder they are "
                        f"in; they are not closed with this one") for n, whose in _counted(by_folder, orgs)]
    return out


def _lifecycle_effects(view: _View, organization_id: str, target: str, planned: dict, orgs: dict,
                       heads: dict, portfolios: list, workspace_root: Path) -> tuple:
    """Plan.effects for a lifecycle plan, each judged on the tree as the plan leaves it.
    `planned` holds each field the plan writes with its value. With one organization no reader
    looks at its state, so only the first two classes apply; a plan that only corrects the date
    changes nothing the other classes describe."""
    out = []
    current = sorted(set(heads.values()))
    if len(current) < 2:
        out.append(("one-organization", f"the state is recorded; no reader changes and no write is refused "
                                        f"until a second organization is added. Deal with {HANDOFF_FILE} "
                                        f"before that add (docs/organizations.md)"))
    ends = _calendar_date(planned.get("end_date"))
    if ends is not None and ends > datetime.date.today():
        out.append(("end-date", f"{ends} is after today; the organization is closed when this is applied, "
                                f"not on that date"))
    if len(current) < 2 or "lifecycle_state" not in planned:
        return tuple(out)
    out += _handoff_effects(view.root, workspace_root, organization_id, target)
    if target != "active":
        out += _member_effects(view, organization_id, orgs, heads, portfolios, workspace_root)
    if "active" not in {target if oid == organization_id else orgs[oid][1] for oid in current}:
        out.append(("runs", "no organization is active, so resolve-run-organization.py serves none: exit 32 "
                            "when a run names none, exit 31 when it names a closed or an archived one"))
    return tuple(out)


def build_lifecycle_plan(root, organization_id, target_state, *, workspace_root, end_date=None) -> Plan:
    """The plan that brings one organization to `target_state`: `closed` sets the state and
    `end_date`, `archived` sets the state, `active` (a reopen) sets the state and clears
    `end_date`. A state already in place is not written, so a close of a closed organization
    corrects its date alone, and a second run plans nothing. admit() judges the plan."""
    root, workspace_root = Path(root).resolve(), Path(workspace_root).resolve()
    plan = Plan(root, PRODUCER, (), (), ())
    try:
        orgs, heads = _organizations(root)
        portfolios = _portfolios(root)
    except HarnessStop as exc:
        return dataclasses.replace(plan, stops=(str(exc),))
    view = _View(root)
    for _oid, (rel, _state, _tgt) in sorted(orgs.items()):
        view.consult(rel)
    if organization_id not in orgs:
        return dataclasses.replace(plan, consulted=view.consulted_tuple(), stops=(
            f"no Organization record that can be read carries {organization_id!r}: refused",))
    rel, state, _tgt = orgs[organization_id]
    superseded = _superseded_refusal(organization_id, orgs, heads)
    if superseded:
        return dataclasses.replace(plan, consulted=view.consulted_tuple(), stops=(f"{rel}: {superseded}",))
    scalars, _status = view.frontmatter(rel)
    changes, planned = [], {}

    def write(op: str, field: str, value, reason: str) -> None:
        changes.append(Change(rel, op, field, value, "org-field", reason))
        planned[field] = value

    if state != target_state:
        write("set", "lifecycle_state", target_state, f"{state} → {target_state} (protocol § 3.9)")
    if target_state == "closed" and end_date is not None and end_date != scalars.get("end_date"):
        write("set", "end_date", end_date, "the date the organization ended (§ 6.20)")
    if target_state == "active" and state != "active" and "end_date" in scalars:
        write("clear", "end_date", None, "the organization has not ended (§ 6.20)")
    if not changes:
        return dataclasses.replace(plan, consulted=view.consulted_tuple())
    effects = ()
    if state == target_state or (state, target_state) in ORG_TRANSITIONS:
        effects = _lifecycle_effects(view, organization_id, target_state, planned, orgs, heads,
                                     portfolios, workspace_root)
    name = {"closed": "close", "archived": "archive", "active": "reopen"}.get(target_state, "change")
    if "lifecycle_state" not in planned:
        name = "correct the closing date of"
    return dataclasses.replace(plan, acts=(Act(f"{name} the organization", tuple(changes)),),
                               consulted=view.consulted_tuple(), effects=effects)


# --------------------------------------------------------------------------- #
# The move producer: one record from one organization to another, in two acts (CW-8).
# --------------------------------------------------------------------------- #

MOVE_ID_FIELDS = {"Project": ("project_id", "id"), "Portfolio": (PORTFOLIO_ID,), "System": ("system_id",),
                  "Vendor": ("vendor_id",), "Person": ("person_id",), "Program": ("program_id",)}
MOVE_FOLDERS = {"Person": f"{SHARED_DIR}/people/", "System": f"{SHARED_DIR}/systems/",
                "Vendor": f"{SHARED_DIR}/vendors/"}
# Why a record of a type this verb does not move stays, by entity_type. A name in braces is
# the record's own field; {target} is the organization the move names.
MOVE_REFUSALS = {
    "Person": "a Person is one organization's record of a human and does not move; write that human's "
              "own record for {target}",
    "Program": "a Program belongs to its Portfolio's organization; move the Portfolio {portfolio_id}",
    "Cross-Project Dependency": "it follows the record it names ({from_entity_ref})",
    "Cross-Project Resource Conflict": "it follows the record it names ({person_id})",
    "Strategic Initiative": "an initiative belongs to no organization",
    ORG_TYPE: "an Organization record is an organization; it is not owned by one",
}
_LEFTOVER_RE = re.compile(r"\.(.+)(?:" + re.escape(COPY_INFIX) + "|" + re.escape(SET_ASIDE_INFIX)
                          + r")[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", re.DOTALL)
_BY_HAND = "remove that line by hand, in your own editor"


def _placing(kind: str) -> tuple:
    """The fields that say which organization a record of `kind` belongs to."""
    return (PORTFOLIO_ID, KEY) if kind == "Project" else (KEY,)


def _text(scalars: dict, field: str) -> str:
    """A field's value; an empty field counts as absent."""
    return (scalars.get(field) or "").strip()


def _ident(kind: str, scalars: dict) -> Optional[tuple]:
    """(field, value) of the id a record of `kind` carries, or None."""
    return next(((f, _text(scalars, f)) for f in MOVE_ID_FIELDS.get(kind, ()) if _text(scalars, f)), None)


def _ids(kind: str, scalars: dict) -> set:
    """Every id a record of `kind` can be named by: the type's own and the entity core's."""
    if kind not in MOVE_ID_FIELDS:
        return set()
    return {_text(scalars, field) for field in (*MOVE_ID_FIELDS[kind], "id")} - {""}


def _answered(res) -> str:
    """The path resolver's answer, as an operator reads it."""
    return f"{res.cls} at {res.rung}" + (f": {res.reason}" if res.reason else "")


def _untagged(value: str) -> str:
    """A reference without its type tag (`Project:proj-a`)."""
    return re.sub(r"^[A-Za-z][A-Za-z -]*:\s*", "", value)


def _frontmatter_values(path: Path) -> list:
    """[(top-level field, value)] for each scalar and list item of a file's frontmatter."""
    lines, end = frontmatter_lines(path=path), frontmatter_end(path=path)
    out, field = [], ""
    for line in lines[1:end] if lines and end else ():
        nested = line[:1].isspace() or line.startswith("-")
        if not nested:
            field, colon, line = line.partition(":")
            if not colon:
                continue
        value = re.sub(r"^(\s*-\s+)+", "", line).strip()
        if nested:
            value = re.sub(r"^[A-Za-z_][\w-]*:(\s+|$)", "", value)
        items = value[1:-1].split(",") if value[:1] == "[" and value[-1:] == "]" else [value]
        out += [(field.strip(), item.strip().strip("\"'")) for item in items if item.strip().strip("\"'")]
    return out


def _leftover(name: str) -> bool:
    """Exactly a copy, a set-aside record or a temporary file of this harness, by its name. It
    is nobody's record, and the copy a cleared key leaves still holds that key."""
    return name.startswith(TEMP_PREFIX) or _LEFTOVER_RE.fullmatch(name) is not None


def _files_under(root: Path, folder: str) -> tuple:
    """(files, projects, unopened): every regular file of `folder`, relative to root; the
    folders in it that are projects of their own, which are not entered; and what cannot be
    listed. Links and special files, `.git`, OS metadata and this harness's leftovers are
    skipped; a dot file is not."""
    files, projects, unopened = [], [], []

    def rel(path) -> str:
        return Path(path).relative_to(root).as_posix()

    top = str(root / folder)
    for here, folders, names in os.walk(top, onerror=lambda exc: unopened.append(rel(exc.filename))):
        if here != top and os.path.isfile(os.path.join(here, PROJECT_RECORD)):
            projects.append(rel(here))
            folders[:] = []
            continue
        folders[:] = sorted(name for name in folders if name != ".git")
        for name in sorted(names):
            if name == ".git" or name in OS_METADATA or name.startswith("._") or _leftover(name):
                continue
            path = os.path.join(here, name)
            try:
                mode = os.lstat(path).st_mode
            except OSError:
                unopened.append(rel(path))
                continue
            if stat.S_ISREG(mode):
                files.append(rel(path))
    return files, projects, unopened


def _carried_key(path: Path) -> Optional[str]:
    """The owner key a file carries, whatever its suffix: in a frontmatter block, or as a
    line of a file's sidecar. The file is opened here, because the shared reader reports one it
    cannot open as absent. Raises OSError."""
    with open(path, "rb") as fh:
        head = fh.read(4096)
    lines = head.decode("utf-8", errors="replace").splitlines()
    raw = None
    # A first line longer than what was read is left to the shared reader.
    if lines and (lines[0].strip() == "---" or (len(lines) == 1 and len(head) == 4096)):
        raw = read_frontmatter(path)[0].get(KEY)
    if not (raw or "").strip() and path.name.endswith(SIDECAR_SUFFIX) and \
            Path(path.name[:-len(SIDECAR_SUFFIX)]).suffix.lower() != ".md":
        raw = _index_builder()._read_sidecar_scalars(path).get(KEY)
    return (raw or "").strip() or None


def _clearable(root: Path, records: list) -> set:
    """The files whose owner key `--clear-key` would take, by admission's own answer."""
    plan = _judged(build_key_plan(root, None, records, clear=True))
    planned = {c.path for act in plan.acts for c in act.changes}
    if any(not any(stop.startswith(f"{rel}:") for rel in planned) for stop in plan.stops):
        return set()
    return {rel for rel in planned if not any(stop.startswith(f"{rel}:") for stop in plan.stops)}


@contextlib.contextmanager
def _move_facts(root: Path, workspace_root: Path):
    """_MoveFacts over one run of the path resolver, which reads each folder once. The
    resolver's refusal is a stop."""
    rp = _resolver()
    try:
        with rp.run_context(root=root, workspace_root=workspace_root) as run:
            yield _MoveFacts(root, workspace_root, run)
    except (rp.ResolverConfigError, rp.ResolverPathError) as exc:
        raise HarnessStop("the path resolver refuses: " + " ".join(str(a) for a in exc.args))


class _MoveFacts:
    """What decides a move, read once: the Organization and Portfolio records, the folders the
    organizations own, and the corpus. Which organization owns a path is the path resolver's
    answer; which portfolio a project counts as part of, and whose a project is when a line may
    name it, are the composer's. There is no rule for any of them here."""

    def __init__(self, root: Path, workspace_root: Path, run):
        self.root, self.workspace_root, self.run, self.view = root, workspace_root, run, _View(root)
        self.cp, self.rp = _composer(), _resolver()
        self.orgs, self.heads = _organizations(root)
        self.portfolios = _portfolios(root)
        for rel in [row[0] for row in self.orgs.values()] + [row[0] for row in self.portfolios]:
            self.view.consult(rel)
        self.pkeys = self.cp.portfolio_owner_keys(root, self.portfolios)
        self.active = sorted({pid for _rel, pid, state in self.portfolios if state == "active"})
        self.leak_risk, self.owned = self.rp._leak_risk_paths(workspace_root), run.owned_paths
        self.whose = self.cp.naming_rule(root, self.orgs, self.heads, self.portfolios, self.pkeys, workspace_root)
        self._corpus = self._rollups = None
        self.aside = []                 # the damaged rollups that rollups() sets aside

    # Reads.

    def answer(self, rel: str):
        return _ask_resolver("resolve_path", self.root / rel, self.root, self.workspace_root, self.leak_risk,
                             context=self.run)

    def owner(self, rel: str) -> Optional[str]:
        res = self.answer(rel)
        return res.organization_id if res.cls == "resolved" else None

    def ended(self, rel: str) -> Optional[str]:
        """The closed or archived organization that owns `rel`, so a line counts it; else None.
        Both organizations of a move are active, so neither is ever the answer."""
        placed = _placed(self.whose, self.root, [rel])
        if not placed:
            res = self.answer(rel)
            placed[rel] = "ok" if res.cls == "resolved" else res.cls, res.organization_id
        return self.cp.ended_owner(*placed[rel], self.orgs)

    def ended_members(self, moving: "_Moving") -> dict:
        """{folder: organization} of the moving projects that ended() has an answer for: only in a
        half-done move, where the record that placed them carries no key."""
        found = {project.rpartition("/")[0]: self.ended(project) for project in moving.projects}
        return {folder: head for folder, head in found.items() if head is not None}

    def state(self, organization_id: str) -> str:
        return self.orgs.get(self.heads.get(organization_id), (None, None))[1] or "unset"

    def scalars(self, rel: str) -> dict:
        return self.view.frontmatter(rel)[0]

    def own_path(self, rel: str) -> Optional[str]:
        """The one path that names a record: `rel` with its links followed and each part spelled
        as its folder lists it, since a file system can find a file by another letter case or
        another Unicode form of its name. None when it lies outside the projects folder."""
        place, base = self.rp._normalize(self.root / rel), self.rp._normalize(self.root)
        if base not in place.parents:
            return None
        here = base
        for part in place.relative_to(base).parts:
            try:
                names = os.listdir(here)
            except OSError:
                names = [part]
            same = [name for name in names if _one_form(name) == _one_form(part)] if part not in names else []
            here = here / (same[0] if len(same) == 1 else part)
        return here.relative_to(base).as_posix()

    def corpus(self) -> list:
        """[(path, scalars)] of every markdown file the deploy tools read."""
        if self._corpus is None:
            self._corpus = [(p.relative_to(self.root).as_posix(), read_frontmatter(p)[0])
                            for p in sorted(self.root.rglob("*.md"))
                            if p.is_file() and is_corpus_path(p, self.root)]
        return self._corpus

    def own_project(self, rel: str) -> Optional[str]:
        """The PROJECT.md of the project whose folder holds `rel`, by the composer's lookup."""
        found = self.cp._own_project_record(self.root / rel, self.root)
        return found.relative_to(self.root).as_posix() if found else None

    def rollups(self, project: str) -> list:
        """A project's rollups: none, one or more."""
        if self._rollups is None:
            aside = []
            try:
                found = self.cp.discover_rollups(self.root, aside=aside)
                self._rollups, self.aside = ([p.relative_to(self.root).as_posix() for p in paths]
                                             for paths in (found, aside))
            except self.cp.ContractDrift as exc:
                raise HarnessStop(f"the composer refuses the rollups: {exc}")
        return [rel for rel in self._rollups if self.own_project(rel) == project]

    def portfolio_of(self, project: str) -> Optional[str]:
        return self.cp.project_portfolio(self.root / project, self.root, self.portfolios)

    def members(self, pid: str) -> tuple:
        """(the projects, the Programs) that belong to a portfolio."""
        return ([rel for rel in _project_records(self.root) if self.portfolio_of(rel) == pid],
                [rel for rel, scalars in self.corpus() if _text(scalars, "entity_type") == "Program"
                 and _text(scalars, PORTFOLIO_ID) == pid and self.own_project(rel) is None])

    def placed_by_folder(self, pid: str) -> tuple:
        """(files, unopened) that an active portfolio's _config/<portfolio_id>/ folder places. A
        file there with a type of its own, or of another portfolio, answers for itself."""
        folder = f"{CONFIG_DIR}/{pid}"
        if pid not in self.active or not (self.root / folder).is_dir():
            return [], []
        files, _projects, unopened = _files_under(self.root, folder)
        out = []
        for rel in files:
            scalars, _status = read_frontmatter(self.root / rel)
            elsewhere = _text(scalars, PORTFOLIO_ID) not in ("", pid) and not _text(scalars, "project_id")
            if not (_text(scalars, "entity_type") or elsewhere):
                out.append(rel)
        return out, unopened

    def with_id(self, kind: str, ident) -> list:
        """The records of `kind` that carry this id."""
        if ident is None:
            return []
        if kind == "Portfolio":
            return [rel for rel, pid, _state in self.portfolios if pid == ident[1]]
        if kind == "Project":
            return [rel for rel in _project_records(self.root)
                    if _ident(kind, read_frontmatter(self.root / rel)[0]) == ident]
        return [rel for rel, scalars in self.corpus()
                if _text(scalars, "entity_type") == kind and _ident(kind, scalars) == ident]

    def settled(self, rel: str, kind: str) -> Optional[bool]:
        """Whether a record's own placing fields settle who owns it; None when it has none."""
        scalars, _status = read_frontmatter(self.root / rel)
        if not any(_text(scalars, field) for field in _placing(kind)):
            return None
        raw, res = _text(scalars, KEY), self.answer(rel)
        if kind == "shared-page" and raw == NEUTRAL:
            return True
        return res.cls == "resolved" and (
            not raw or self.cp.owner_key_disposition(raw, self.orgs, self.heads) == ("ok", res.organization_id))

    def folder_owners(self, rel: str) -> list:
        """The organizations one of whose own folders holds `rel`."""
        place = self.rp._normalize(self.root / rel)
        folds = self.rp._case_insensitive(self.workspace_root)
        return sorted({head for folder, head in self.owned if self.rp._contains(folder, place, folds)})

    def folders_owned_inside(self, rel: str) -> list:
        """[(folder, organization)] of each folder an organization owns that lies inside `rel`."""
        place, base = self.rp._normalize(self.root / rel), self.rp._normalize(self.root)
        folds = self.rp._case_insensitive(self.workspace_root)
        return sorted({(folder.relative_to(base).as_posix(), head) for folder, head in self.owned
                       if self.rp._contains(place, folder, folds) and not self.rp._contains(folder, place, folds)})

    # What refuses a move.

    def target_refusal(self, organization_id) -> Optional[str]:
        count = len(set(self.heads.values()))
        if count < 2:
            return f"a move needs two organizations, and this install has {count}"
        bad = _name_refusal(organization_id, self.heads, "a move needs one")
        return bad or self.not_active(organization_id, "into")

    def not_active(self, organization_id: str, way: str) -> Optional[str]:
        """Why nothing moves `way` (into, out of) an organization, or None for an active one."""
        state = self.state(organization_id)
        if state == "active":
            return None
        return f"organization {organization_id} is {state}, not active, so nothing can be moved {way} it"

    def kind_of(self, record: str, target: str) -> tuple:
        """(the record's kind, or None; why this verb does not move it, or None). The place is
        judged first: a record in a project's folder is that project's, whatever its type."""
        scalars, status = self.view.frontmatter(record)
        et = _text(scalars, "entity_type")
        shared = self.cp.shared_record_class(record, scalars, status)
        if record.split("/")[-1] == PROJECT_RECORD:
            if self.view.classify(record) == "Project":
                return "Project", None
        elif self.own_project(record):
            project = self.own_project(record)
            first = {"System": f"Move the file to {MOVE_FOLDERS['System']} first",
                     "Vendor": f"Move the file to {MOVE_FOLDERS['Vendor']} first"}.get(et)
            if shared == "shared-page":
                first = f"Move the page out of that folder first, to a place under {SHARED_DIR}/"
            if first is None:
                return None, f"it belongs to its project's organization; move {project}"
            return None, (f"it lies in a project's folder, so it belongs to that project's organization. "
                          f"{first}, or move the project ({project})")
        elif et in MOVE_REFUSALS:
            named = {f: _text(scalars, f) or "none" for f in (PORTFOLIO_ID, "from_entity_ref", "person_id")}
            return None, MOVE_REFUSALS[et].format(target=target, **named)
        elif et in ("System", "Vendor") or (et == "Portfolio" and record in [r for r, _p, _s in self.portfolios]):
            return et, None
        elif shared == "shared-page":
            if _text(scalars, KEY) == NEUTRAL:
                return None, "it is neutral: no organization owns it, so there is nothing to move"
            return shared, None
        return None, "not a record this verb moves (a Portfolio, a Project, a System, a Vendor or a shared page)"

    def source_of(self, record: str) -> tuple:
        """(the organization a record belongs to now, or None; why nothing can leave it)."""
        res = self.answer(record)
        if res.cls in ("unassigned", "neutral"):
            return None, ("it belongs to no organization, so there is nothing to move; place it first "
                          "(docs/organizations.md § Changing live data safely)")
        if res.cls != "resolved":
            return None, f"its organization cannot be read ({_answered(res)}); repair that first"
        return res.organization_id, None

    def through(self, record: str) -> Optional[str]:
        """The portfolio whose key decides a project's organization, or None."""
        pid = self.portfolio_of(record)
        return pid if pid and self.pkeys.get(pid, (None, False))[0] is not None else None

    def portfolio_refusal(self, record: str, source: str, target: str, portfolio, finishing: bool,
                          back: str) -> Optional[str]:
        """Why a project cannot join `target` by `portfolio`, or None."""
        only = self.active[0] if len(self.active) == 1 else None
        if not finishing and only and self.through(record) == only and \
                not self.cp._project_portfolio(self.root / record)[0]:
            return (f"it names no portfolio, so it belongs to {source} through {only}, the only active one; "
                    f"its own {KEY} is not read. First write {PORTFOLIO_ID}: {only} in it. Then create and "
                    f"key an active portfolio of {target}, and move it with --portfolio")
        if portfolio is None:
            if not self.active:
                return None
            raw, conflicting = self.pkeys.get(only, (None, False))
            ended = None if conflicting else self.cp.ended_owner(
                *self.cp.owner_key_disposition(raw, self.orgs, self.heads), self.orgs)
            sole = (f"{only} is the only active portfolio" if ended is None else
                    f"the only active portfolio is one of {self.cp.ended_label(ended, self.orgs)}")
            return f"name an active portfolio of {target} with --portfolio. " + (
                f"A key alone would change nothing: {sole}, and a project that names none belongs to it"
                if only else
                "With a key alone the project would be in no composed file")
        states = [state for _rel, pid, state in self.portfolios if pid == portfolio]
        if len(states) != 1:
            return f"portfolio {portfolio} has {f'{len(states)} records' if states else 'no record'}"
        if states[0] != "active":
            return f"portfolio {portfolio} is {states[0]}, not active"
        key, head = self.cp.owner_key_disposition(self.pkeys[portfolio][0], self.orgs, self.heads)
        if key == "unkeyed":
            return f"portfolio {portfolio} carries no owner key; " + (
                f"{back}, then key it to {target}, and move it again" if finishing else
                f"key it to {target} first")
        if key != "ok":
            return f"portfolio {portfolio} carries an owner key that names no organization; repair it first"
        return None if head == target else f"portfolio {portfolio} belongs to {head}, not {target}"

    def only_key(self, record: str, kind: str) -> bool:
        """Whether the composer would stop, as on an install no key has reached, once this
        record's key is cleared."""
        shared, _drift = self.cp.discover_shared_records(self.root)
        shared = [(rel, cls, carries and rel != record) for rel, cls, carries in shared]
        pkeys = dict(self.pkeys)
        if kind == "Portfolio":
            pkeys[_text(self.scalars(record), PORTFOLIO_ID)] = (None, False)
        return self.cp.organization_stop(len(set(self.heads.values())), self.portfolios, shared, pkeys) is not None


@dataclasses.dataclass(frozen=True)
class _Moving:
    """What moves with a record: its members, and every file, by the folder that carries it."""
    projects: Tuple[str, ...]                   # a Portfolio's projects
    programs: Tuple[str, ...]                   # and its Programs
    folders: Tuple[Tuple[str, Tuple[str, ...]], ...]    # (folder, the files of it that move)
    nested: Tuple[str, ...]                     # folders in them that are projects of their own
    unopened: Tuple[str, ...]

    def files(self, record: str) -> list:
        return sorted({record, *self.programs, *(rel for _folder, files in self.folders for rel in files)})


def _moving(facts: _MoveFacts, record: str, kind: str) -> _Moving:
    if kind not in ("Project", "Portfolio"):
        return _Moving((), (), (), (), ())
    pid = _text(facts.scalars(record), PORTFOLIO_ID)
    projects, programs = facts.members(pid) if kind == "Portfolio" else ([record], [])
    folders, nested, unopened = [], [], []
    for project in projects:
        folder = project.rpartition("/")[0]
        files, inside, shut = _files_under(facts.root, folder)
        folders.append((folder, tuple(files)))
        nested += inside
        unopened += shut
    if kind == "Portfolio":
        files, shut = facts.placed_by_folder(pid)
        folder = f"{CONFIG_DIR}/{pid}"
        files = sorted({*files, *(rel for rel in [record, *programs] if rel.startswith(folder + "/"))})
        if files and pid in facts.active:
            folders.append((folder, tuple(files)))
        unopened += shut
    own = {folder for folder, _files in folders}
    return _Moving(tuple(projects) if kind == "Portfolio" else (), tuple(programs), tuple(folders),
                   tuple(folder for folder in nested if folder not in own), tuple(unopened))


def _named_again(back: str) -> str:
    """The way on from a line of a half-done move that counts: put back, its record says whose the
    projects are, so the preview names them."""
    return f"{back}, then preview the move again, which names them: refused"


def _member_stops(facts: _MoveFacts, record: str, source: str, moving: _Moving, finishing: bool,
                  back: str) -> list:
    """Why a Portfolio cannot take its projects with it: two records, a project that is a
    member by default only, or one with a key of its own."""
    pid = _text(facts.scalars(record), PORTFOLIO_ID)
    count = sum(1 for _rel, other, _state in facts.portfolios if other == pid)
    stops = [f"{record}: {count} records carry {PORTFOLIO_ID} {pid}; keep one first: refused"] if count > 1 else []
    how = "(--clear-key, or by hand when it names another organization)"
    way = (f"{back}, then clear it {how}, and move it again" if finishing else f"clear it first {how}") + ": refused"
    ended = facts.ended_members(moving)
    stops += [f"{record}: {n} project(s) of {whose} count as part of {pid} and carry their own {KEY}, which would "
              f"decide their organization between the two acts; {way}"
              for n, whose in _counted([head for folder, head in ended.items()
                                        if _text(facts.scalars(f"{folder}/{PROJECT_RECORD}"), KEY)], facts.orgs)]
    for project in (project for project in moving.projects if project.rpartition("/")[0] not in ended):
        scalars = facts.scalars(project)
        if not _text(scalars, PORTFOLIO_ID):
            stops.append(f"{project}: it names no portfolio, and belongs to {pid} only because {pid} is the "
                         f"only active one. Write {PORTFOLIO_ID}: {pid} in it and in its rollup, and it moves "
                         f"with {pid}. To keep it, give {source} another active portfolio and name that "
                         f"one: refused")
        if _text(scalars, KEY):
            stops.append(f"{record}: its project {project} carries its own {KEY}, which would decide its "
                         f"organization between the two acts; {way}")
    return stops


def _home_stops(facts: _MoveFacts, record: str, target: str, moving: _Moving, finishing: bool,
                back: str) -> tuple:
    """(stops, effects): what moves and lies inside a folder an organization owns. The path
    decides there, so a key that moved would disagree with it. A folder the target owns is no
    obstacle to finishing a move. A project of a closed or an archived organization is counted."""
    stops, effects = [], []
    ended, within, around, still = facts.ended_members(moving), [], [], []
    clear = "a place under the projects folder that no organization owns"

    def way(what: str) -> str:
        if finishing:
            return f"; {back}, then move {what} to {clear}, and move it again"
        return f". Move {what} to {clear}, then preview again"

    for folder, files in moving.folders:
        if folder in ended:
            if set(facts.folder_owners(folder)) - {target}:
                within.append(ended[folder])
                still += [ended[folder]] * len(files)
            if any(head != target for _inner, head in facts.folders_owned_inside(folder)):
                around.append(ended[folder])
            continue
        for head in facts.folder_owners(folder):
            if head != target:
                stops.append(f"{folder}/ is inside a folder {head} owns, and files do not move with a key"
                             f"{way('the folder')}. Still there: {len(files)} file(s): refused")
                effects += [("old-home", f"{rel} is still in a folder {head} owns") for rel in files]
        held = []
        for inner, head in facts.folders_owned_inside(folder):
            if head != target and facts.ended(inner):
                held.append(facts.ended(inner))
            elif head != target:
                stops.append(f"{inner}/ is a folder {head} owns inside {folder}/, and files do not move with "
                             f"a key{way('it')}: refused")
        stops += [f"{folder}/ holds {n} folder(s) of {whose}, and files do not move with a key{way('them')}: refused"
                  for n, whose in _counted(held, facts.orgs)]
    for what, heads in (("are inside", within), ("hold", around)):
        stops += [f"{record}: {n} project(s) of {whose} {what} a folder an organization owns, and files do not move "
                  f"with a key; {_named_again(back)}" for n, whose in _counted(heads, facts.orgs)]
    effects += [("old-home", f"{n} file(s) of {whose} are still in a folder an organization owns")
                for n, whose in _counted(still, facts.orgs)]
    in_folders = {rel for _folder, files in moving.folders for rel in files}
    for rel in dict.fromkeys((record,) + moving.programs):
        for head in facts.folder_owners(rel) if rel not in in_folders else ():
            if head != target:
                stops.append(f"{rel}: it is inside a folder {head} owns, and files do not move with a key"
                             f"{way('the file')}: refused")
    return stops, effects


def _file_key_stops(facts: _MoveFacts, record: str, target: str, moving: _Moving, finishing: bool,
                    back: str) -> list:
    """The owner key of every file that moves, read before the first act. A key that names
    another organization, or none, would leave its file with no owner anyone can state, so it
    is refused with the remedy that works for that file. Those in a project of a closed or an
    archived organization are counted."""
    named, unopened, ended = {}, list(moving.unopened), facts.ended_members(moving)
    judged_already = {record, *moving.projects}
    for rel in moving.files(record):
        try:
            raw = _carried_key(facts.root / rel)
        except OSError:
            unopened.append(rel)
            continue
        owner, head = facts.cp.owner_key_disposition(raw, facts.orgs, facts.heads)
        if rel not in judged_already and owner != "unkeyed" and head != target:
            named[rel] = {"ok": f"names {head}", "neutral": "is neutral"}.get(owner, "names no organization")
    held_by = {rel: max((folder for folder, _files in moving.folders if rel.startswith(folder + "/")), key=len, default="")
               for rel in (*named, *unopened)}
    theirs = {rel: ended[folder] for rel, folder in held_by.items() if folder in ended}
    stops = [f"{record}: {n} file(s) of {whose} carry an {KEY} that is not {target}'s; {_named_again(back)}"
             for n, whose in _counted([theirs[rel] for rel in named if rel in theirs], facts.orgs)]
    stops += [f"{record}: {n} file(s) of {whose} can't be opened, so their owner keys can't be checked; make every "
              f"file of its projects readable, or take them out: refused"
              for n, whose in _counted([theirs[rel] for rel in set(unopened) if rel in theirs], facts.orgs)]
    named = {rel: says for rel, says in named.items() if rel not in theirs}
    stops += [f"{rel}: it can't be opened, so its owner key can't be checked; make it readable, or take it "
              f"out: refused" for rel in sorted(set(unopened) - set(theirs))]
    clearable = _clearable(facts.root, sorted(named)) if named else set()
    for rel, says in named.items():
        et = _text(read_frontmatter(facts.root / rel)[0], "entity_type")
        if rel in clearable:
            does, how = "clear it", f" (--clear-key {shlex.quote(rel)})"
        elif et in MOVE_FOLDERS:
            does, how = f"move it to {MOVE_FOLDERS[et]}", ""
        else:
            does = how = None
        if does is None:
            remedy = _BY_HAND
        elif finishing:
            remedy = f"{back}, then {does}{how}, and move it again, or {_BY_HAND}"
        else:
            remedy = f"{does} first{how}"
        stops.append(f"{rel}: its {KEY} {says}, and its folder will be {target}'s; {remedy}: refused")
    if len(clearable) > 1:
        stops.append(f"one command clears them{' once the move is put back' if finishing else ''}: --clear-key "
                     + " ".join(shlex.quote(rel) for rel in sorted(clearable)))
    return stops


def _old_home_effects(facts: _MoveFacts, source: str, names: set) -> list:
    """Each markdown file in the old organization's home whose name or text holds one of
    `names` as a whole word: its handoff, its corrections, its facts. They stay. A project of a
    closed or an archived organization can lie there too, and its files are counted."""
    try:
        home = _ask_resolver("organization_home", source, facts.root, facts.workspace_root, facts.leak_risk)
    except HarnessStop as exc:
        return [("old-home", f"the home of {source} cannot be read ({exc}); look there by hand")]
    out, held, base = [], [], facts.rp._normalize(facts.root)
    for path in sorted(home.rglob("*.md")) if home is not None else ():
        if not path.is_file() or not is_corpus_path(path, base):
            continue
        rel = path.relative_to(base).as_posix()
        try:
            text = f"{path.name}\n{path.read_text(encoding='utf-8', errors='replace')}"
        except OSError:
            said = ["cannot be read; look there by hand"]
        else:
            said = [f"names {name}; it stays {source}'s" for name in sorted(names)
                    if re.search(rf"(?<![A-Za-z0-9-]){re.escape(name)}(?![A-Za-z0-9-])", text)]
        ended = facts.ended(rel) if said else None
        held += [ended] if ended else []
        out += [("old-home", f"{rel} {what}") for what in said if not ended]
    return out + [("old-home", f"{n} file(s) of {whose} in the home of {source} name what moves, or cannot be read; "
                               f"they stay as they are") for n, whose in _counted(held, facts.orgs)]


def _move_references(facts: _MoveFacts, record: str, moving: _Moving, source: str, target: str) -> list:
    """Each reference that will cross between two organizations, in both directions: a file
    that stays and names a record that moves, and a file that moves and names a record the old
    organization keeps. It is listed and never changed, and it stops nothing: the record that
    holds a crossing reference is the one to repair (entity schema § 4.1). Those that files of
    a closed or an archived organization hold are counted. It compares frontmatter values
    whole. A rule for one class of key has its place here."""
    files = set(moving.files(record))
    gone, kept = set(), {}
    for rel, scalars in facts.corpus():
        ids = _ids("Project" if rel.split("/")[-1] == PROJECT_RECORD else _text(scalars, "entity_type"), scalars)
        if rel in {record, *moving.projects, *moving.programs}:
            gone |= ids
        elif rel not in files:
            for name in ids:
                kept.setdefault(name, []).append(rel)
    out, held = [], set()
    for rel, _scalars in facts.corpus():
        moves = rel in files
        for field, value in _frontmatter_values(facts.root / rel):
            name = _untagged(value)
            if moves:
                crosses = field not in (KEY, PORTFOLIO_ID) and name not in gone and \
                    any(facts.owner(other) == source for other in kept.get(name, ()))
            elif name in gone:
                res = facts.answer(rel)
                crosses = res.cls != "neutral" and res.organization_id != target
            else:
                crosses = False
            if crosses and not moves and facts.ended(rel) is not None:
                held.add((rel, field, value))
            elif crosses:
                out.append(("reference", f"{rel} {field}: {value} will cross; repair it in the record that "
                                         f"holds it"))
    out += [("reference", f"{n} reference(s) in files of {whose} will cross and stay as they are: no file of a "
                          f"closed or an archived organization can be repaired")
            for n, whose in _counted([facts.ended(rel) for rel, _field, _value in held], facts.orgs)]
    return list(dict.fromkeys(out))


def _move_effects(facts: _MoveFacts, move: Move, moving: _Moving) -> tuple:
    """Plan.effects for the first act and for a finish: what follows, and what is left to the
    operator."""
    source, target, record = move.source, move.target, move.record
    out = []
    if move.act == "deregister":
        out += [("second-act", f"{path} set {field}: {value}") for path, field, value in move.then]
    names = _ids(move.kind, facts.scalars(record))
    if move.kind == "Project":
        names.add(record.split("/")[-2])
        old = next((value for path, field, value in move.was if (path, field) == (record, PORTFOLIO_ID)), None)
        lists = [f"{CONFIG_DIR}/{pid}/PORTFOLIO.md, {how}" for pid, how in (
            (old if old in facts.active else None, "which still lists it"),
            (move.portfolio, "which does not list it yet")) if pid]
        if lists:
            out.append(("portfolio", "recompose " + ", and ".join(lists)))
        rollups = facts.rollups(record)
        out += [("rollup", f"{rel}: only its {PORTFOLIO_ID} changes; its text was written for {source}, so "
                           f"have ppm-agent re-emit it") for rel in rollups]
        if not rollups:
            out.append(("rollup", f"{record} has no rollup, so no composed file lists it until ppm-agent "
                                  f"emits one"))
        out += [("rollup", f"{n} damaged rollup(s) of {whose} are set aside: no run composes them")
                for n, whose in _counted(filter(None, map(facts.ended, facts.aside)), facts.orgs)]
    out += [("member", f"{rel} moves with it") for rel in move.members]
    out += [("folder", f"{folder}/ stays where it is; its {len(files)} file(s) are {target}'s after the move")
            for folder, files in moving.folders]
    nested = [(folder, facts.ended(folder)) for folder in moving.nested]
    out += [("folder", f"{folder}/ is a project of its own and does not move")
            for folder, ended in nested if ended is None]
    out += [("folder", f"{n} folder(s) in it are projects of {whose} and do not move")
            for n, whose in _counted([ended for _folder, ended in nested if ended], facts.orgs)]
    out += _old_home_effects(facts, source, names)
    out += _move_references(facts, record, moving, source, target)
    out.append(("index", f"a document index gives these files to {source} until it is rebuilt in full "
                         f"(build-doc-index.py --rebuild)"))
    return tuple(out)


def _put_back(facts: _MoveFacts, opened: "OpenMove", portfolio) -> tuple:
    """The put-back: what the first act cleared, as the journal holds it. A rollup that has
    gained a portfolio since loses it again."""
    record, stops, changes = opened.record, [], []
    if portfolio is not None:
        stops.append(f"{record}: this move is half done and names its portfolio already; leave --portfolio "
                     f"out: refused")
    bad = facts.not_active(opened.source, "into")
    if bad:
        stops.append(f"{record}: {bad}: refused")
    why = f"goes back to {opened.source} (CW-8, put back)"
    for path, field, value in opened.was:
        if _text(facts.scalars(path), field) != value:
            changes.append(Change(path, "set", field, value, "anchor", why))
    for path in facts.rollups(record) if opened.kind == "Project" else ():
        if _text(facts.scalars(path), PORTFOLIO_ID) and path not in {p for p, _f, _v in opened.was}:
            changes.append(Change(path, "clear", PORTFOLIO_ID, None, "anchor", why))
    move = Move("return", record, opened.kind, opened.source, opened.target, portfolio, opened.was,
                opened.then, opened.members, opened.first_run, opened.ident)
    return move, (Act(f"put {record} back in {opened.source}", tuple(changes)),), (), stops


def _derive_move(facts: _MoveFacts, record: str, organization_id, portfolio, opened) -> tuple:
    """(the Move, its acts, its effects, its stops): the first act, or, when a move of this
    record is half done, the second act or the put-back."""
    opened = opened if opened is not None and opened.record == record else None
    going_back = opened is not None and organization_id == opened.source
    finishing = opened is not None and organization_id == opened.target
    ends = going_back or finishing
    move = Move("return" if going_back else "register" if finishing else "deregister", record, "",
                opened.source if ends else "", organization_id, portfolio, (), (), (),
                opened.first_run if ends else None, None)
    if opened and opened.another:
        return move, (), (), []     # not the record that moved: the half-done stop says what is left to do
    if going_back:
        return _put_back(facts, opened, portfolio)
    stops, back = [], f"put the move back first (--move-record {move.source} {shlex.quote(record)})"

    def refuse(*reasons) -> None:
        stops.extend(f"{record}: {why}: refused" for why in reasons if why)

    def refused(effects=()) -> tuple:
        return move, (), tuple(effects), stops

    own = facts.own_path(record)
    if not (facts.root / (own or record)).is_file():
        refuse("no such record")
        return refused()
    if opened and not finishing:
        return refused()            # a third organization: the half-done stop says what is left to do
    if own != record:
        alike = own and unicodedata.normalize("NFC", own) == unicodedata.normalize("NFC", record)
        refuse("it is a link to a file outside the projects folder" if own is None else
               f"name it by its own path, {own}" + (" (it looks the same, in another Unicode form: copy it from "
                                                    "here)" if alike else ""))
        return refused()
    refuse(facts.target_refusal(organization_id))
    if len(set(facts.heads.values())) < 2:
        return refused()
    kind, why = facts.kind_of(record, organization_id)
    refuse(why)
    if kind is None:
        return refused()
    if portfolio is not None and kind != "Project":
        refuse("--portfolio goes only with a Project")
    if finishing:
        source = opened.source
        if opened.portfolio is not None and portfolio not in (None, opened.portfolio):
            refuse("this move is half done and names its portfolio already; leave --portfolio out")
        portfolio = portfolio or opened.portfolio
    else:
        source, why = facts.source_of(record)
        refuse(why)
        if source is None:
            return refused()
        if source == organization_id:
            through = facts.through(record) if kind == "Project" else None
            refuse(f"it already belongs to {source}" + (f" through {through}" if through else "")
                   + ("; a change of portfolio inside one organization is an edit of portfolio_id, not a move"
                      if portfolio is not None else ""))
            return refused()
    refuse(facts.not_active(source, "out of"))
    if stops:
        return refused()
    moving = _moving(facts, record, kind)
    if kind == "Project":
        refuse(facts.portfolio_refusal(record, source, organization_id, portfolio, finishing, back))
    if kind == "Portfolio":
        stops += _member_stops(facts, record, source, moving, finishing, back)
    if kind != "Project" and not finishing and facts.only_key(record, kind):
        refuse("no other shared record carries an owner key, so every composer run would stop between the "
               "two acts; key another first")
    home_stops, home_effects = _home_stops(facts, record, organization_id, moving, finishing, back)
    stops += home_stops + _file_key_stops(facts, record, organization_id, moving, finishing, back)
    if stops:
        return refused(home_effects)

    rollups = facts.rollups(record) if kind == "Project" else []
    if portfolio is not None:
        then = [(path, PORTFOLIO_ID, portfolio) for path in [record, *rollups]]
    else:
        then = [(record, KEY, organization_id)]
    was = opened.was if finishing else tuple(
        (path, field, _text(facts.scalars(path), field))
        for path in [record, *rollups] for field in (_placing(kind) if path == record else (PORTFOLIO_ID,))
        if _text(facts.scalars(path), field))
    for path, field, value in was if not finishing else ():
        try:
            _check_value(field, "set", value)
        except WriterRefusal as exc:            # a move that could not be put back does not start
            stops.append(f"{path}: {exc}, so the move could not be put back; correct that line first: refused")
    if stops:
        return refused()
    move = Move(move.act, record, kind, source, organization_id, portfolio, was, tuple(then),
                tuple(sorted(moving.projects + moving.programs)), move.first_run,
                _ident(kind, facts.scalars(record)))
    if finishing:
        why = f"joins {organization_id} (CW-8, act 2 of 2)"
        act = Act(f"move {record} into {organization_id}, act 2 of 2", tuple(
            Change(path, "set", field, value, "anchor", why) for path, field, value in then
            if _text(facts.scalars(path), field) != value))
    else:
        why = f"leaves {source} (CW-8, act 1 of 2)"
        act = Act(f"move {record} out of {source}, act 1 of 2", tuple(
            Change(path, "clear", field, None, "anchor", why) for path, field, _value in was))
    return move, (act,), _move_effects(facts, move, moving), stops


def _move_now(root: Path, workspace_root: Path, record: str, organization_id, portfolio) -> tuple:
    """(the records consulted, _derive_move()'s answer), from the records as they are."""
    opened = open_move(root)
    with _move_facts(root, workspace_root) as facts:
        derived = _derive_move(facts, record, organization_id, portfolio, opened)
        return facts.view.consulted_tuple(), derived


def build_move_plan(root, record, organization_id, *, workspace_root, portfolio=None) -> Plan:
    """The plan that moves `record` to `organization_id`: the first act, which clears the
    fields that place it, or, when a move of it is half done, the second act or the put-back.
    A project joins its new organization through `portfolio`. admit() judges the plan, and
    every refusal of a move is its."""
    root, workspace_root = Path(root).resolve(), Path(workspace_root).resolve()
    plan = Plan(root, PRODUCER, (), (), (), workspace_root=workspace_root, move=Move(
        "deregister", record, "", "", organization_id, portfolio, (), (), (), None, None))
    bad = _rel_refusal(record)
    if bad:
        return dataclasses.replace(plan, stops=(f"{bad}: refused",))
    try:
        consulted, (move, acts, effects, _stops) = _move_now(root, workspace_root, record, organization_id, portfolio)
    except (HarnessStop, OSError) as exc:
        return dataclasses.replace(plan, stops=(_stopped_by(exc, root, _Say(), (record,), workspace_root),))
    return dataclasses.replace(plan, acts=acts, consulted=consulted, effects=effects, move=move)


def _cut_short(root: Path, record: str) -> Optional[str]:
    """What stops a move of `record` after a run of its move, or of the move of the Portfolio it
    goes with, was interrupted, or None. Such a run can leave the record with no owner or with
    the new one, and neither is its owner until that run is rolled back."""
    runs = _runs(root)
    for run_id in _interrupted(root):
        move = next(e for e in runs[run_id] if e["event"] == "intent").get("move") or {}
        if record != move.get("record") and record not in move.get("members", ()):
            continue
        act = {"deregister": "act 1", "register": "act 2"}.get(move["act"], "the put-back")
        whose = "its move" if record == move["record"] else f"the move of {move['record']}"
        return (f"{record}: run {run_id}, {act} of {whose} from {move['source']} to {move['target']}, was interrupted, "
                f"or is still running. Once no run is in progress, delete {CONFIG_DIR}/{LOCK_NAME} if it is there, roll "
                f"that run back (--rollback {run_id}), then give this command again (docs/organizations.md § Changing "
                f"live data safely, One run at a time): refused")
    return None


def _move_stops(plan: Plan) -> list:
    """admit()'s judgement of the anchor class: the move is derived again from the records, and
    a plan that says anything else is refused. An interrupted run of the move comes first: until
    it is rolled back the records do not say whose they are."""
    move = plan.move
    if move is None:
        return []
    if plan.producer != PRODUCER:
        return [f"{move.record}: producer {plan.producer!r} is not {PRODUCER}: refused"]
    if plan.creates or plan.relocations or plan.config_edits or \
            any(c.write_class != "anchor" for act in plan.acts for c in act.changes):
        return [f"{move.record}: a move carries no create, no note, no tracker line and no change of another "
                f"class: refused"]
    if plan.workspace_root is None:
        return [f"{move.record}: the plan names no workspace root: refused"]
    if _rel_refusal(move.record):
        return [f"{_rel_refusal(move.record)}: refused"]
    root = Path(plan.root).resolve()
    try:
        cut = _cut_short(root, move.record)
        if cut:
            return [cut]
        _consulted, (again, acts, effects, stops) = _move_now(
            root, Path(plan.workspace_root).resolve(), move.record,
            move.source if move.act == "return" else move.target, move.portfolio)
    except (HarnessStop, OSError) as exc:
        return [_stopped_by(exc, root, _Say(), (move.record,), plan.workspace_root)]
    if not stops and (again, acts, effects) != (move, plan.acts, plan.effects):
        return [f"{move.record}: the planned lines are not the move the records give; preview again: refused"]
    return stops


# A half-done move.

@dataclasses.dataclass(frozen=True)
class OpenMove:
    """A move whose first act is in place and that nothing has ended: its record has left one
    organization and joined none. `lines` say so, and what ends it."""
    record: str
    kind: str
    source: str
    target: str
    portfolio: Optional[str]
    was: Tuple[Tuple[str, str, str], ...]
    then: Tuple[Tuple[str, str, str], ...]
    members: Tuple[str, ...]
    ident: Optional[Tuple[str, str]]
    first_run: str
    can_finish: bool
    can_put_back: bool
    lines: Tuple[str, ...]
    another: bool = False                       # the record at its path does not carry `ident`


def _in_place(events: list) -> bool:
    """A run that was applied and stayed applied: verified, or kept although a file outside
    its plan changed, and not rolled back."""
    return _took_hold(events) and not any(e["event"] == "rolled-back" for e in events)


def _took_hold(events: list) -> bool:
    return any(e["event"] == "verified" or (e["event"] == "verify-failed" and e.get("kept")) for e in events)


def _left_its_record(events: list) -> bool:
    """An act of a move whose check failed, and that could not put its record back, since another
    writer had changed it by then: what the act did to the placing fields is still there."""
    record = (events[0].get("move") or {}).get("record")
    return not any(e["event"] == "rolled-back" for e in events) and \
        any(record in e.get("left", ()) for e in events if e["event"] == "verify-failed")


def _stood_until_taken_back(events: list) -> bool:
    """An act of a move that was rolled back, and until then let other runs through: it had held,
    or it had failed its check and left its record as it had written it."""
    before = [e for e in events if e["event"] != "rolled-back"]
    return len(before) < len(events) and (_took_hold(before) or _left_its_record(before))


def _only_reopens(changes: list) -> bool:
    """Whether `changes`, as (path, op, field, value, class), only make organizations active
    again: the one thing a half-done move lets through, since it only helps."""
    return bool(changes) and all(cls == "org-field" and (
        (op, field, value) == ("set", "lifecycle_state", "active") or (op, field) == ("clear", "end_date"))
        for _path, op, field, value, cls in changes) and any(c[2] == "lifecycle_state" for c in changes)


def _ended(later: list, first_run: str) -> bool:
    """Whether a run after `first_run` ended its move: its second act or put-back, in place, or
    a run of another kind, which was applied only because the move was settled by then: apply()
    asks under the lock, so no such run lands on a half-done move. A second act or a put-back
    that stood for a while lets other runs through too. Once it is rolled back, none of the runs
    after it is a proof."""
    stood = False
    for _run_id, events in later:
        intent = events[0]
        if (intent.get("move") or {}).get("first_run") == first_run:
            if _in_place(events):
                return True
            stood = stood or _stood_until_taken_back(events)
        elif _in_place(events) and not stood and not _only_reopens(
                [c[:5] for act in intent.get("acts", []) for c in act["changes"]]):
            return True
    return False


def open_move(root) -> Optional[OpenMove]:
    """The move of any record that is half done, or None. It needs no run id: the journal says
    which first act is in place, or left its record cleared, with nothing after it, and the
    record itself says whether its placing fields have been settled by hand since. Raises OSError
    when the journal cannot be read."""
    root = Path(root).resolve()
    try:
        if b'"deregister"' not in _journal_path(root).read_bytes():
            return None
    except FileNotFoundError:
        return None
    runs = [(run_id, events) for run_id, events in _runs(root).items() if events[0]["event"] == "intent"]
    for n in range(len(runs) - 1, -1, -1):
        run_id, events = runs[n]
        entry = events[0].get("move") or {}
        half = entry.get("act") == "deregister" and _in_place(events) and not _ended(runs[n + 1:], run_id)
        if not half and _left_its_record(events):
            half = entry["act"] == "deregister" and not _ended(runs[n + 1:], run_id)
        if half:
            state = _standing(root, run_id, entry)
            if state is not None:
                return state
    return None


def _standing(root: Path, run_id: str, entry: dict) -> Optional[OpenMove]:
    """How a first act with nothing after it stands: None once the record's own fields settle
    who owns it, at its path or, when it is not there, at the one other place its id is found."""
    record, kind = entry["record"], entry["kind"]
    opened = OpenMove(record, kind, entry["source"], entry["target"], entry["portfolio"],
                      tuple(tuple(line) for line in entry["was"]), tuple(tuple(line) for line in entry["then"]),
                      tuple(entry["members"]), tuple(entry["ident"]) if entry.get("ident") else None, run_id,
                      False, False, ())
    workspace_root = Path(entry["workspace_root"])
    if not workspace_root.is_dir() or not _inside(root, workspace_root):
        workspace_root = root.parent            # the workspace was renamed or moved since
    try:
        with _move_facts(root, workspace_root) as facts:
            return _how_it_stands(facts, dataclasses.replace(
                opened, source=facts.heads.get(opened.source, opened.source),
                target=facts.heads.get(opened.target, opened.target)))
    except HarnessStop as exc:
        return dataclasses.replace(opened, lines=(
            f"the move is half done: {record} has left {opened.source} and is not yet in {opened.target}. Now its "
            f"organization cannot be read: {exc}", "  repair that first, then finish it or put it back"))


def _how_it_stands(facts: _MoveFacts, opened: OpenMove) -> Optional[OpenMove]:
    """_standing()'s answer from the records as they are now."""
    record, kind = opened.record, opened.kind

    def closed_both_ways(*lines) -> OpenMove:
        return dataclasses.replace(opened, lines=lines)

    here, ident = (facts.root / record).is_file(), opened.ident[1] if opened.ident else None
    ids = _ids(kind, facts.scalars(record)) if here else set()
    own = _text(facts.scalars(record), opened.ident[0]) if here and ident else ""
    if own:                                     # the field the id came from decides while it is there
        ids = {own}
    if not here or (ident and ident not in ids):
        found = facts.with_id(kind, opened.ident)
        if len(found) == 1 and facts.settled(found[0], kind):
            return None
        at = f"; {ident} is now at {found[0]}" if len(found) == 1 else ""
        by_hand = "; or write the placing field by hand where it is now"
        if not here:
            return closed_both_ways(f"the move is half done: {record} is no longer there{at}", "  put it back at that path, "
                                    f"then finish it or put it back{'' if kind == 'shared-page' else by_hand}")
        says = f"is another record now: it carries {', '.join(sorted(ids))}" if ids else "carries no id now"
        return dataclasses.replace(closed_both_ways(
            f"the move is half done: {record} {says}, and the move was of {ident}{at}",
            f"  move it away and put {ident} back at that path, or write that id back in it if it is still that record; "
            f"then finish it or put it back{by_hand if at else ''}"), another=True)
    settled = facts.settled(record, kind)
    if settled:
        return None
    answer = facts.answer(record)
    if settled is False:
        return closed_both_ways(f"the move is half done: {record} carries a placing field that does not settle its "
                                f"owner (the path resolver answers {_answered(answer)}); correct it, or remove it "
                                f"and then finish or put back")
    if answer.cls in ("unassigned", "neutral"):
        now = "it belongs to no organization"
    elif answer.cls != "resolved":
        now = f"its organization cannot be read ({_answered(answer)})"
    elif answer.rung == "project-chain":
        now = f"it belongs to {answer.organization_id} by default, through {facts.active[0]}, the only active portfolio"
    else:
        now = f"it belongs to {answer.organization_id}, by the folder it lies in"
    ends = {oid: facts.state(oid) for oid in (opened.source, opened.target)}
    lines, can_finish, can_put_back = _ways_on(opened, ends)
    lines += [f"  {rel} already names a portfolio; the record decides, and either way resets it"
              for rel in (facts.rollups(record) if kind == "Project" else ())
              if _text(facts.scalars(rel), PORTFOLIO_ID)]
    return dataclasses.replace(opened, can_finish=can_finish, can_put_back=can_put_back, lines=(
        f"the move is half done: {record} has left {opened.source} and is not yet in {opened.target}. Now {now}.",
        *lines))


def _ways_on(opened: OpenMove, ends: dict) -> tuple:
    """(the lines that say how a half-done move ends, whether it can be finished, whether it
    can be put back), by the states `ends` gives the two organizations. A closed one is
    reopened first. Once the old one is archived neither way is open, and the lines are what
    the operator writes by hand."""
    source, target, record = opened.source, opened.target, shlex.quote(opened.record)

    def fields(lines: tuple) -> list:
        return [f"    {path}: {field}: {value}" for path, field, value in lines]

    if ends[source] == "archived":
        lines = [f"  it can't be finished or put back: {source} is archived, a move needs both organizations "
                 f"active, and archived is final.", "  end it by hand, in your own editor. "]
        if ends[target] != "active":
            lines[-1] += f"To leave it with {source}, write this line in the frontmatter of each file:"
            return lines + fields(opened.was), False, False
        lines[-1] += f"For {target}, write this line in the frontmatter of each file:"
        return lines + fields(opened.then) + [f"  or, to leave it with {source}:"] + fields(opened.was), False, False
    lines = [f"  {oid} is {state}, not active; reopen it first: --reopen-organization {oid}"
             for oid, state in ends.items() if state not in ("active", "archived")]
    if ends[target] == "archived":
        lines.append(f"  it can't be finished: {target} is archived, and archived is final.")
    else:
        lines.append(f"  finish it:    --move-record {target} {record}")
    lines.append(f"  put it back:  --move-record {source} {record}")
    return lines, set(ends.values()) == {"active"}, ends[source] == "active"


def _half_done_stop(plan: Plan) -> list:
    """While a move is half done, admit() takes only what ends it, and a reopen."""
    try:
        opened = open_move(plan.root)
    except OSError as exc:
        return [f"the journal cannot be read: {_stopped_by(exc, plan.root, _Say(), (), plan.workspace_root)}"]
    if opened is None:
        return []
    ends = plan.move is not None and (plan.move.record, plan.move.first_run) == (opened.record, opened.first_run)
    if ends:
        possible = opened.can_put_back if plan.move.act == "return" else opened.can_finish
        return [] if possible else ["\n".join(opened.lines)]
    if not (plan.creates or plan.relocations or plan.config_edits or plan.move) and _only_reopens(
            [(c.path, c.op, c.field, c.value, c.write_class) for act in plan.acts for c in act.changes]):
        return []
    return ["\n".join((f"a move of {opened.record} from {opened.source} to {opened.target} is half done (run "
                       f"{opened.first_run}); finish it or put it back first: refused",) + opened.lines)]


def _join_at_once(plan: Plan) -> tuple:
    """(exit code, lines): the second act, run as soon as the first is in place. Its plan is
    built and judged from the records again, and must be the one the preview showed. Whatever
    stops it leaves the move half done, and the lines say so."""
    move, lines = plan.move, []
    try:
        if callable(_FAULT["between_acts"]):
            _FAULT["between_acts"](plan.root)
        second = admit(build_move_plan(plan.root, move.record, move.target, workspace_root=plan.workspace_root,
                                       portfolio=move.portfolio))
        if second.stops:
            lines += [f"STOP: {stop}" for stop in second.stops]
        elif second.move.act != "register" or second.move.then != move.then:
            lines.append("STOP: the second act is not the one the preview showed: refused")
        else:
            res = apply(second, plan_digest=digest(second))
            lines += res["lines"]
            if res["exit"] == EXIT_CLEAN:
                return EXIT_CLEAN, lines + [f"the move is done: {move.record} belongs to {move.target}. Check it "
                                            f"with --verify {res['run_id']}"]
    except OSError as exc:
        lines.append(f"the second act stopped: {_error_text(exc, plan.root)}")
    return EXIT_FINDINGS, lines + _still_open(plan.root, lines)


def _still_open(root: Path, said=()) -> list:
    """The lines of the move that is half done at `root`, or none, without those that `said`,
    the lines printed so far, holds already."""
    try:
        opened = open_move(root)
    except OSError as exc:
        return [f"the journal cannot be read: {_stopped_by(exc, root, _Say(), ())}"]
    told = {line for stop in said for line in stop.removeprefix("STOP: ").splitlines()}
    return [line for line in opened.lines if line not in told] if opened else []


def _after_move(plan: Plan, res: dict) -> tuple:
    """(exit code, lines) once an act of a move has run: after a clean first act the second,
    at once; after an act that failed, the lines of the move it left half done, if it did."""
    if res["exit"] != EXIT_CLEAN:
        return EXIT_FINDINGS, _still_open(plan.root, res["lines"])
    return _join_at_once(plan) if plan.move.act == "deregister" else (EXIT_CLEAN, [])


# --------------------------------------------------------------------------- #
# The authority table.
# --------------------------------------------------------------------------- #

def _transition_refusal(before: str, change: Optional[Change]) -> Optional[str]:
    """Why a record in state `before` cannot take this `lifecycle_state` change, or None.
    With no change, `before` itself must be a state."""
    if change is not None and change.op == "clear":
        return "lifecycle_state cannot be cleared: refused"
    for state in (before,) if change is None else (before, change.value):
        if state not in ORG_STATES:
            return f"lifecycle_state {state!r} is not active, closed or archived (V-ORG-10): refused"
    if change is None or (before, change.value) in ORG_TRANSITIONS:
        return None
    why = ("; archived is terminal" if before == "archived" else
           "; close it first" if change.value == "archived" else "")
    return (f"lifecycle_state {before} → {change.value} is not a transition (lifecycle protocol "
            f"§ 3.9){why}: refused")


def _end_date_refusals(before: str, after: str, scalars: dict, change: Optional[Change]) -> list:
    """What the plan does to `end_date`, judged with the state it leaves. A record that had no
    end date before the plan is refused only when the plan closes or archives it."""
    if change is not None and change.op == "set":
        ends, starts = _calendar_date(change.value), _calendar_date(scalars.get("start_date"))
        if ends is None or (starts is not None and ends < starts):
            return [f"end_date {change.value} is not a date on or after start_date (V-ORG-06): refused"]
        return []
    if change is None and _calendar_date(scalars.get("end_date")) is not None:
        return []
    if after == "closed" and (before != "closed" or change is not None):
        return ["a closed organization needs an end_date: refused"]
    if after == "archived" and before != "archived":
        return ["an archived organization needs an end_date and can't take one later; run "
                "--close-organization with --end-date first: refused"]
    return []


def _organization_stops(plan: Plan, view: _View, orgs: dict, heads: dict) -> tuple:
    """The org-field row, judged per Organization record on the state the record has after the
    plan: (the stops, {organization_id: (state before, state after)} for each record the plan
    may write)."""
    stops, states, by_record = [], {}, {}
    for act in plan.acts:
        for c in act.changes:
            if c.write_class == "org-field" and not _rel_refusal(c.path):
                by_record.setdefault(c.path, {})[c.field] = c
    for rel, changes in sorted(by_record.items()):
        scalars, status = view.frontmatter(rel)
        if status != "ok" or scalars.get("entity_type") != ORG_TYPE:
            continue
        organization_id = (scalars.get("organization_id") or "").strip()
        before = (scalars.get("lifecycle_state") or "").strip().lower()
        moved = changes.get("lifecycle_state")
        refusal = None
        if moved is not None or "end_date" in changes:      # only the current record closes
            refusal = _superseded_refusal(organization_id, orgs, heads)
        refusal = refusal or _transition_refusal(before, moved)
        if refusal:
            stops.append(f"{rel}: {refusal}")
            continue
        after = before if moved is None else moved.value
        states[organization_id] = (before, after)
        stops.extend(f"{rel}: {field} is locked once an organization is {after} (§ 6.20): refused"
                     for field in sorted(changes)
                     if field in ORG_FIELDS_HARNESS and field not in ORG_FIELDS_BY_STATE[after])
        stops.extend(f"{rel}: {bad}" for bad in
                     _end_date_refusals(before, after, scalars, changes.get("end_date")))
    return stops, states


def _handoff_stops(root: Path, orgs: dict, heads: dict, states: dict, created: dict) -> list:
    """While two or more organizations share one handoff, a session of any of them reads every
    organization's lines. So no organization is closed or archived until the split, and none is
    created beside a closed or an archived one. It follows the change of state, never a verb: a
    corrected date is not stopped, and a reopen never is. `created` is
    {organization_id: (record path, state)} for the records the plan creates."""
    current = set(heads.values())
    if len(current) < 2:
        return []
    after = {oid: created[oid][1] if oid in created else orgs[oid][1] for oid in current}
    after.update({oid: state for oid, (_before, state) in states.items() if oid in current})
    unread = {oid for oid, state in after.items() if state in ("closed", "archived")}
    leaving = [orgs[oid][0] for oid, (before, state) in sorted(states.items())
               if oid in unread and oid in orgs and state != before]
    joining = [f"create {rel}" for oid, (rel, _state) in sorted(created.items()) if unread - {oid}]
    if not (leaving or joining):
        return []
    shape = _handoff_shape(root)
    if shape in ("absent", "index"):
        return []
    if shape is None:
        return [f"{where}: {HANDOFF_FILE} can't be judged, so sessions may still share it; run "
                f"build-handoff-index.py --check: refused" for where in leaving + joining]
    return ([f"{where}: {HANDOFF_FILE} is still the one handoff every organization shares, so sessions "
             f"would go on reading this organization's lines. Give every active organization a home, run "
             f"build-handoff-index.py --split-to, then preview this again (docs/organizations.md): refused"
             for where in leaving]
            + [f"{where}: another organization is closed or archived and {HANDOFF_FILE} is still the one "
               f"shared handoff, so the new organization's sessions would read its lines. Split it first "
               f"or, when no split is possible yet, move it out of the projects folder "
               f"(docs/organizations.md): refused" for where in joining])


def _create_stops(plan: Plan, view: _View, orgs: dict) -> list:
    stops = []
    seen = set()
    for rel, data in plan.creates:
        where = f"create {rel}"
        bad = _rel_refusal(rel)
        if bad:
            stops.append(f"{where}: {bad}")
            continue
        if rel in seen:
            stops.append(f"{where}: declared twice")
            continue
        seen.add(rel)
        if plan.producer != CREATE_PRODUCER:
            stops.append(f"{where}: producer {plan.producer!r} is not {CREATE_PRODUCER} "
                         f"(protocol § 3.9): refused")
            continue
        if not isinstance(data, bytes):
            stops.append(f"{where}: its body is not bytes")
            continue
        if os.path.lexists(plan.root / rel):
            stops.append(f"{where}: the path exists: a create never overwrites")
            continue
        scalars, status = _read_fm_data(data)
        if status != "ok":
            stops.append(f"{where}: the body has no frontmatter")
            continue
        et = scalars.get("entity_type")
        row = CREATE_ROWS.get(et)
        if row is None:
            stops.append(f"{where}: entity_type {et!r} is not Organization or Person exactly: refused")
            continue
        id_field, pattern, template = row
        m = pattern.match(rel)
        if not m:
            stops.append(f"{where}: a {et} is created only at {template}: refused")
            continue
        stem = m.group(1)
        rid = (scalars.get(id_field) or "").strip()
        if rid != stem:
            stops.append(f"{where}: {id_field} {rid!r} is not the filename stem {stem!r}: refused")
            continue
        if not _SLUG_RE.match(rid) or rid == NEUTRAL:
            stops.append(f"{where}: {id_field} {rid!r} is not a kebab slug, or is the reserved "
                         f"{NEUTRAL!r}: refused")
            continue
        carried = [k for k in CREATE_FORBIDDEN_KEYS if k in scalars]
        if carried:
            stops.append(f"{where}: the body carries {', '.join(carried)}; keys arrive only as "
                         f"owner-key Changes and a sponsor only through initiative-sponsor: refused")
            continue
        if et == ORG_TYPE and rid in orgs:
            stops.append(f"{where}: an Organization record already carries organization_id "
                         f"{rid!r} (V-ORG-02): refused")
    return stops


def admit(plan: Plan) -> Plan:
    """The authority table: every Change and every declared create is judged, and each
    refusal becomes a stop. A plan with stops never applies. While a move is half done, only
    what ends it is admitted."""
    judged = _judged(plan)
    return dataclasses.replace(judged, stops=tuple(dict.fromkeys(judged.stops + tuple(_half_done_stop(plan)))))


def _judged(plan: Plan) -> Plan:
    """admit() on the plan's own terms, whatever move is half done."""
    stops = list(plan.stops)
    root = Path(plan.root).resolve()
    view = _View(root, plan.creates)
    consulted = dict(plan.consulted)
    try:
        orgs, heads = _organizations(root)
        portfolios = _portfolios(root)
    except HarnessStop as exc:
        return dataclasses.replace(plan, stops=tuple(dict.fromkeys(stops + [str(exc)])))
    cp = _composer()
    stops.extend(_create_stops(plan, view, orgs))
    created_orgs = {}         # organization_id -> (record path, state)
    for rel, data in plan.creates:
        if isinstance(data, bytes):
            scalars, status = _read_fm_data(data)
            oid = (scalars.get("organization_id") or "").strip() if status == "ok" else ""
            if status == "ok" and scalars.get("entity_type") == ORG_TYPE and oid:
                created_orgs[oid] = (rel, (scalars.get("lifecycle_state") or "").strip().lower())
    heads_after = dict(heads)
    for oid in created_orgs:
        heads_after.setdefault(oid, oid)
    organizations_after = set(heads_after.values())

    all_changes = [(act, c) for act in plan.acts for c in act.changes]
    after_key = {}            # path -> owner key after the plan, where the plan writes it
    seen_fields = set()
    for _act, c in all_changes:
        if (c.path, c.field) in seen_fields:
            stops.append(f"{c.path}: {c.field} is changed twice in one plan")
        seen_fields.add((c.path, c.field))
        if c.write_class == "owner-key" and c.field == KEY:
            after_key[c.path] = c.value if c.op == "set" else None

    def key_after(rel: str) -> Optional[str]:
        return after_key[rel] if rel in after_key else view.key(rel)

    pkeys = cp.portfolio_owner_keys(root, portfolios)
    projects = None

    def portfolio_key_after(pid: str) -> Optional[str]:
        rels = [r for r, p, _s in portfolios if p == pid]
        keys = sorted({k for k in (key_after(r) for r in rels) if k})
        if keys:
            return keys[0]
        if not rels:
            return pkeys.get(pid, (None, False))[0]
        return None

    for act, c in all_changes:
        where = f"{c.path}"
        bad = _rel_refusal(c.path)
        if bad:
            stops.append(bad)
            continue
        if c.write_class not in WRITE_CLASSES:
            stops.append(f"{where}: write class {c.write_class!r} is not in the authority table: refused")
            continue
        if c.write_class == "anchor" and plan.move is None:
            stops.append(f"{where}: anchor (CW-8) is written only by a move: refused")
            continue
        if c.write_class == "memory-note":
            stops.append(f"{where}: memory-note moves a whole note as a Relocation, never as a "
                         f"Change: refused")
            continue
        if c.write_class == "tracker-organization":
            stops.append(f"{where}: tracker-organization adds a line to the operator config as a "
                         f"ConfigEdit, never as a Change: refused")
            continue
        if c.op not in ("set", "clear") or (c.op == "clear") != (c.value is None):
            stops.append(f"{where}: op {c.op!r} with value {c.value!r} is not a set or a clear")
            continue
        if c.path not in view.creates:
            if not (root / c.path).is_file():
                stops.append(f"{where}: no such record")
                continue
            if c.path not in consulted:
                stops.append(f"{where}: the change target is not among the plan's consulted "
                             f"files, so the digest cannot bind its before-state")
                continue
        scalars, status = view.frontmatter(c.path)
        et = scalars.get("entity_type") if status == "ok" else None

        if c.write_class == "owner-key":
            if c.field != KEY:
                stops.append(f"{where}: the owner-key row writes {KEY} only, not {c.field!r}")
                continue
            raw = view.key(c.path)
            cls = view.classify(c.path)
            if c.op == "set":
                if _in_project_folder(c.path):
                    stops.append(f"{where}: a file in a project's 01-08 folders takes no key; it "
                                 f"inherits its project's (V-OWN-01): refused")
                    continue
                if cls is None:
                    stops.append(f"{where}: not a record the owner-key row admits (an adopter, a "
                                 f"Project fallback or a shared page): refused")
                    continue
                if c.value == NEUTRAL:
                    if cls != "shared-page":
                        stops.append(f"{where}: {NEUTRAL!r} on a {cls} (V-OWN-02): only a shared "
                                     f"page may be neutral: refused")
                        continue
                    new_head = NEUTRAL
                else:
                    if not isinstance(c.value, str) or not _SLUG_RE.match(c.value) \
                            or c.value not in heads_after:
                        stops.append(f"{where}: {c.value!r} resolves to no Organization (V-OWN-03): "
                                     f"refused")
                        continue
                    new_head = heads_after[c.value]
                if raw is not None:
                    disp, head = cp.owner_key_disposition(raw, orgs, heads)
                    if raw == NEUTRAL:
                        head, disp = NEUTRAL, "ok"
                    if disp != "ok":
                        stops.append(f"{where}: carries an unreadable key {raw!r} ({disp}); clear "
                                     f"it or repair it by hand first: refused")
                        continue
                    if raw == c.value:
                        stops.append(f"{where}: already keyed {raw}: the change changes nothing")
                        continue
                    if head != new_head:
                        stops.append(f"{where}: keyed {raw}, another organization than "
                                     f"{c.value}: a key change between organizations is a move "
                                     f"(CW-7, CW-8): refused")
                        continue
                if cls == "Project":
                    pid = _portfolio_of(view, c.path, portfolios)
                    if pid and portfolio_key_after(pid):
                        stops.append(f"{where}: its Portfolio {pid} carries a key, and a project's "
                                     f"own key is a fallback only while its Portfolio carries none "
                                     f"(§ 3.0d, V-PRJ-12): refused")
                        continue
                if cls == "Portfolio":
                    if projects is None:
                        projects = _project_records(root)
                        ended_project = _ended_project(root, orgs, heads, portfolios)
                    pid = (scalars.get("portfolio_id") or "").strip()
                    act_clears = {x.path for x in act.changes
                                  if x.write_class == "owner-key" and x.op == "clear"}
                    ended, by_record, by_place = [], [], []
                    several = sum(p == pid for _r, p, _s in portfolios) > 1     # this key would settle them all
                    for member in projects:
                        if _portfolio_of(view, member, portfolios) != pid:
                            continue
                        view.consult(member)
                        mraw, told = view.key(member), ended_project(member)
                        if (told is not None and pkeys.get(pid, (None, False))[0] is not None
                                and (several or mraw is not None)):
                            by_record.append(told)
                            continue
                        if mraw is None:
                            by_place += [told] if told not in (None, new_head) else []
                            continue
                        mdisp, mhead = cp.owner_key_disposition(mraw, orgs, heads)
                        if _ended_head(mdisp, mhead, orgs, heads) is not None:
                            ended.append(mhead)
                        elif mdisp == "ok" and mhead == new_head:
                            if member not in act_clears:
                                stops.append(f"{where}: member {member}'s fallback {mraw} must be "
                                             f"cleared in the same act (§ 3.0d)")
                        else:
                            stops.append(f"{where}: member {member}'s own key {mraw!r} names "
                                         f"another organization ({mdisp}); the act stops (§ 3.0d)")
                    stops += [f"{where}: {n} member(s) belong to {whose} by {what}; the act stops "
                              f"(§ 3.0d). Name another portfolio in the projects that are not of that "
                              f"organization, and key that one"
                              for what, theirs in (("their own key", [h for h in ended if h != new_head]),
                                                   ("the folder they are in", by_place))
                              for n, whose in _counted(theirs, orgs)]
                    stops += [f"{where}: this act would clear the key of {n} member(s) of {whose}, so it stops "
                              f"(§ 3.0d). They are placed by their own key as they are"
                              + ("; to key this record, reopen the organization first"
                                 if (orgs[new_head][1], "active") in ORG_TRANSITIONS else "")
                              for n, whose in _counted([h for h in ended if h == new_head], orgs)]
                    own, way = (("", "Keep one record of that portfolio first") if several else
                                (", and carry a key of their own", "Take those keys out by hand first"))
                    stops += [f"{where}: {n} member(s) belong to {whose} by the key of a Portfolio record{own}; the act "
                              f"stops (§ 3.0d). {way}" for n, whose in _counted(by_record, orgs)]
            else:  # clear
                if raw is None:
                    stops.append(f"{where}: carries no {KEY}: nothing to clear")
                    continue
                if cls is None:
                    continue    # a copied key on a non-adopter: org(record) is derived
                if cls == "Project":
                    pid = _portfolio_of(view, c.path, portfolios)
                    pkey = portfolio_key_after(pid) if pid else None
                    rdisp, rhead = cp.owner_key_disposition(raw, orgs, heads)
                    if pkey and rdisp == "ok" and heads_after.get(pkey) == rhead:
                        continue
                    stops.append(f"{where}: clearing this project's own key changes org(record): "
                                 f"its Portfolio does not carry the same organization: refused")
                    continue
                stops.append(f"{where}: clearing the key of a {cls} changes org(record) (CW-7): "
                             f"refused")
            continue

        if c.write_class == "org-field":
            if et != ORG_TYPE:
                stops.append(f"{where}: org-field writes only an Organization record (§ 6.20): refused")
                continue
            if c.field in ORG_FIELDS_LOCKED:
                stops.append(f"{where}: {c.field} is locked after create (§ 6.20): refused")
                continue
            if c.field not in ORG_FIELDS_HARNESS:
                stops.append(f"{where}: {c.field!r} is not a harness-owned Organization field "
                             f"(§ 6.20): refused")
                continue
            if c.field not in ORG_FIELD_PRODUCERS.get(plan.producer, ()):
                stops.append(f"{where}: {plan.producer} may not write {c.field} (§ 6.20): refused")
            continue        # the record's state, fields and date are judged per record below

        if c.write_class in ("initiative-sponsor", "anchor"):
            continue        # judged per act and path below; a move is judged whole

    # initiative-sponsor: one act, one path, exactly the two halves.
    for act in plan.acts:
        by_path = {}
        for c in act.changes:
            if c.write_class == "initiative-sponsor":
                by_path.setdefault(c.path, []).append(c)
        for rel, cs in by_path.items():
            shape = sorted((c.op, c.field) for c in cs)
            if shape != [("clear", SPONSOR), ("set", SPONSOR_EXTERNAL)]:
                stops.append(f"{rel}: initiative-sponsor is one act that clears {SPONSOR} and "
                             f"sets {SPONSOR_EXTERNAL}; this act has {shape}: refused")
                continue
            setter = [c for c in cs if c.op == "set"][0]
            if not isinstance(setter.value, str):
                stops.append(f"{rel}: {SPONSOR_EXTERNAL} takes a scalar text: refused")
                continue
            scalars, status = view.frontmatter(rel)
            if status != "ok" or scalars.get("entity_type") != INITIATIVE_TYPE:
                stops.append(f"{rel}: initiative-sponsor writes only a {INITIATIVE_TYPE}: refused")
                continue
            state = (scalars.get("lifecycle_state") or "").strip()
            if state not in INITIATIVE_OPEN_STATES:
                stops.append(f"{rel}: the initiative is {state or 'unset'!s}, not proposed or "
                             f"active (CW-9): refused; route it to the correction protocol")
                continue
            if not (scalars.get(SPONSOR) or "").strip() or (scalars.get(SPONSOR_EXTERNAL) or "").strip():
                stops.append(f"{rel}: CW-9 needs {SPONSOR} set and {SPONSOR_EXTERNAL} empty: refused")
                continue
            if len(organizations_after) < 2:
                stops.append(f"{rel}: CW-9 applies only when two or more organizations hold after "
                             f"the plan ({len(organizations_after)} do): refused")

    organization_stops, states = _organization_stops(plan, view, orgs, heads_after)
    stops.extend(organization_stops)
    stops.extend(_handoff_stops(root, orgs, heads_after, states, created_orgs))

    # V-ORG-08: no write may leave an employer or client organization without protection.
    org_paths = sorted({c.path for _a, c in all_changes if c.write_class == "org-field"})
    for rel in org_paths:
        scalars, status = view.frontmatter(rel)
        if status != "ok" or scalars.get("entity_type") != ORG_TYPE:
            continue
        rel_changes = {c.field: c for _a, c in all_changes
                       if c.path == rel and c.write_class == "org-field"}
        rc = rel_changes.get("relationship")
        relationship = (rc.value if rc and rc.op == "set" else
                        (None if rc else scalars.get("relationship")))
        pc = rel_changes.get("protection")
        if pc is None:
            entries = _protection_entries(view.data(rel))
        elif pc.op == "clear":
            entries = 0
        elif isinstance(pc.value, tuple):
            entries = _protection_count_from_value("", list(pc.value))
        else:
            entries = _protection_count_from_value(pc.value, [])
        if isinstance(relationship, str) and relationship.strip() in EMPLOYER_OR_CLIENT and entries == 0:
            stops.append(f"{rel}: the write leaves a {relationship.strip()} organization with no "
                         f"protection entry (V-ORG-08): refused")

    stops.extend(_relocation_stops(plan))
    stops.extend(_tracker_stops(plan))
    stops.extend(_move_stops(plan))

    # The writer itself: every path's edits must render.
    for rel, edits in _edits_by_path(plan).items():
        before = view.data(rel)
        if before is None:
            continue
        try:
            _apply_edits(before, edits)
        except WriterRefusal as exc:
            stops.append(f"{rel}: {exc}")
    return dataclasses.replace(plan, stops=tuple(dict.fromkeys(stops)))


def _edits_by_path(plan: Plan) -> dict:
    out = {}
    for act in plan.acts:
        for c in act.changes:
            out.setdefault(c.path, []).append((c.field, c.op, c.value))
    return out


# --------------------------------------------------------------------------- #
# Preview and digest.
# --------------------------------------------------------------------------- #

def digest(plan: Plan) -> str:
    """sha256 over the canonical plan: its acts and changes in order, its stops, its
    declared creates (path and sha256), and the consulted (path, sha256) pairs sorted.
    Root-relative POSIX paths only; the root itself is excluded. A memory-note plan adds
    each approved move, and the name and sha256 of MEMORY.md and of every note listed. A
    tracker-organization plan adds the operator config's sha256, each edit, and the trackers
    that stay. A plan with effects adds them, and a move its descriptor; any other plan keeps
    the digest it had before the field existed."""
    payload = {
        "api": API_VERSION,
        "producer": plan.producer,
        "acts": [{"name": a.name,
                  "changes": [[c.path, c.op, c.field,
                               list(c.value) if isinstance(c.value, tuple) else c.value,
                               c.write_class, c.reason] for c in a.changes]}
                 for a in plan.acts],
        "stops": list(plan.stops),
        "consulted": sorted([p, s] for p, s in plan.consulted),
        "creates": [[p, _sha(b) if isinstance(b, bytes) else None] for p, b in plan.creates],
    }
    if plan.memory_root is not None:
        payload["relocations"] = [[r.note, r.organization_id, r.dest_rel, r.before_sha,
                                   list(r.index_lines), list(r.other_lines), list(r.inbound_links)]
                                  for r in plan.relocations]
        payload["memory_files"] = sorted([n, s] for n, s in plan.memory_files)
    if plan.config_root is not None:
        payload["config"] = [plan.config_sha, [list(dataclasses.astuple(e)) for e in plan.config_edits],
                             list(plan.config_bound)]
    if plan.effects:
        payload["effects"] = [list(effect) for effect in plan.effects]
    if plan.move is not None:
        payload["move"] = dataclasses.asdict(plan.move)
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _is_empty(plan: Plan) -> bool:
    return not (plan.creates or plan.relocations or plan.config_edits or any(a.changes for a in plan.acts))


def _record_labels(plan: Plan, labels=None) -> dict:
    """{path: label} for every path the plan creates, changes or moves: the caller's label
    where `labels` gives one, otherwise "record <n>", numbered from 1 in the order the
    preview first shows the path (creates, each act's changes, each note moved and its
    destination, then the operator config)."""
    given = dict(labels or {})
    out = {}
    for rel in ([rel for rel, _d in plan.creates] + [c.path for a in plan.acts for c in a.changes]
                + [p for r in plan.relocations for p in (MEMORY_PREFIX + r.note, r.dest_rel)]
                + ([CONFIG_KEY] if plan.config_root is not None else [])):
        if rel not in out:
            out[rel] = given.get(rel) or f"record {sum(1 for r in out if r not in given) + 1}"
    return out


def _stop_label(stop: str, labels: dict) -> str:
    """The label of the record a stop names (its text starts "<path>:" or
    "create <path>:"), or "the plan" for a stop that names no planned record."""
    for rel, label in labels.items():
        if stop.startswith(f"{rel}:") or stop.startswith(f"create {rel}:"):
            return label
    return "the plan"


_WITHHELD_RECORD = "a planned record"
_WITHHELD_FILE = "a file (name withheld)"


class _Say:
    """How a run's lines name files. Plain (the default): as given. Redacted: a planned
    record by its label, the lock and journal by name, any other file by a fixed token,
    and no value or free text; a path with no label fails closed to the token.
    `memory_root` is the run's memory store and `config_root` its operator config folder, if
    it has one."""

    def __init__(self, redact=False, labels=None, memory_root=None, config_root=None):
        self.memory_root = memory_root
        self.config_root = config_root
        self.redact = bool(redact)
        self.labels = dict(labels or {}) if self.redact else {}

    def record(self, rel: str) -> str:
        return (self.labels.get(rel) or _WITHHELD_RECORD) if self.redact else rel

    def file(self, rel: str) -> str:
        if not self.redact or rel in (f"{CONFIG_DIR}/{LOCK_NAME}", f"{CONFIG_DIR}/{JOURNAL_NAME}"):
            return rel
        return self.labels.get(rel) or _WITHHELD_FILE

    def stop(self, stop: str) -> str:
        if not self.redact:
            return f"STOP: {stop}"
        return f"STOP: {_stop_label(stop, self.labels)}: refused (its text is withheld)"

    def error(self, exc: BaseException, root: Path) -> str:
        """_error_text(); redacted, the OS's message for the errno with each file said
        by file(), and any other error by its class name."""
        if not self.redact:
            return _error_text(exc, root, self.memory_root, self.config_root)
        if isinstance(exc, _ConfigTooShort):
            return exc.unnamed
        if not isinstance(exc, OSError):
            return f"{type(exc).__name__} (its text is withheld)"
        names = [self.file(_shown(f, root, self.memory_root, self.config_root))
                 for f in (exc.filename, exc.filename2) if f is not None]
        text = os.strerror(exc.errno) if isinstance(exc.errno, int) else type(exc).__name__
        return f"{text}: {' -> '.join(names)}" if names else text

    def verdicts(self, v: dict) -> tuple:
        """_verify_run()'s V1, V2, V3 and V4 lines; redacted, per planned record, foreign
        file or copy, with no path, value or reader text."""
        if not self.redact:
            return v["v1"], v["v2"], v["v3"], v["v4"]
        counts = {}
        for rel in v["v1_at"]:
            counts[rel] = counts.get(rel, 0) + 1
        return ([f"V1: {self.record(rel)}: {n} finding(s), detail withheld"
                 for rel, n in counts.items()],
                [f"V2: {_WITHHELD_FILE} {how} outside the plan" for how in v["v2_how"]],
                [f"V3: the copy of {self.record(rel)} no longer matches its before-sha"
                 for rel in v["v3_at"]],
                [f"V4: {self.record(rel)}: not in its organization's home, detail withheld"
                 for rel in v["v4_at"]])


def _run_say(intent: dict) -> _Say:
    """The redaction a run's intent records, if any."""
    return _Say(intent.get("redact"), intent.get("labels"), intent.get("memory_root"),
                intent.get("config_root"))


def _run_workspace(intent: dict):
    """The workspace root a run recorded, if it had one."""
    return intent.get("workspace_root") or (intent.get("move") or {}).get("workspace_root")


def _stopped_by(exc: BaseException, root: Path, say: _Say, changes, workspace_root=None, why="") -> str:
    """say.error() of what stopped a run, its check or the plan of a move. Each reads files that
    no plan names, so the one that cannot be opened may be a closed or an archived organization's:
    _ended_files() says so, and it is counted, with `why` after the count. The files the run
    `changes`, and the harness's own, are named; a redacted run names and counts none."""
    ended, orgs = {}, {}
    try:
        files = [Path(os.path.abspath(os.fsdecode(f))).relative_to(root).as_posix()
                 for f in (getattr(exc, "filename", None), getattr(exc, "filename2", None)) if f is not None]
        if not say.redact:
            ended, orgs = _ended_files(root, [rel for rel in files if rel not in changes and not _excluded(
                rel.rpartition("/")[2])], workspace_root)
    except (OSError, ValueError):               # whose it is cannot be told, or it lies outside the root
        pass
    if not ended:
        return say.error(exc, root)
    return (f"{exc.strerror or type(exc).__name__}: "
            + ", ".join(f"{n} file(s) of {whose}" for n, whose in _counted(ended.values(), orgs)) + why)


def _relocation_lines(plan: Plan, say: _Say) -> list:
    """The memory store as the preview shows it: every note, and what becomes of it."""
    moves = {r.note: r for r in plan.relocations}
    notes = [name for name, _sha256 in plan.memory_files if name != MEMORY_INDEX]
    out = [f"memory store: {len(notes)} note(s). A note moves only when you name it with "
           f"--relocate-note"]
    if say.redact:
        out.append(f"  {len(notes) - len(moves)} note(s) stay (names withheld)")
    for name in notes:
        r = moves.get(name)
        if r is None:
            if not say.redact:
                out.append(f"  {MEMORY_PREFIX}{name}  stays")
            continue
        where, dest = say.record(MEMORY_PREFIX + name), say.record(r.dest_rel)
        out.append(f"  {where}  → {'(organization withheld)' if say.redact else r.organization_id} "
                   f"{dest}  [memory-note]")
        if r.index_lines:
            out.append(f"      {MEMORY_INDEX} loses line {', '.join(map(str, r.index_lines))}")
        if r.other_lines:
            out.append(f"      {MEMORY_INDEX} line {', '.join(map(str, r.other_lines))} may name this note in "
                       f"another form; the move leaves it, so check it by hand")
        if not (r.index_lines or r.other_lines):
            out.append(f"      {MEMORY_INDEX} has no line for it")
        if r.inbound_links:
            out.append(f"      {len(r.inbound_links)} file(s) that stay link it and are not changed"
                       + ("" if say.redact else ": " + ", ".join(r.inbound_links)))
    out.extend(f"no move is offered: {why}" for why in (() if say.redact else plan.withheld))
    if say.redact and plan.withheld:
        out.append("no move is offered (the reason is withheld)")
    return out


def _tracker_lines(plan: Plan, say: _Say) -> list:
    """The operator config as the preview shows it: each tracker named, and what becomes of
    it."""
    out = [f"operator config: {say.record(CONFIG_KEY)}"]
    if say.redact:
        return out + [f"  {len(plan.config_edits)} tracker(s) gain an organization key (names "
                      f"withheld)  [tracker-organization]",
                      f"  {len(plan.config_bound)} tracker(s) carry it already and stay unchanged"]
    out.extend(f"  tracker {e.tracker_id}  set organization: {e.organization_id}, after line "
               f"{e.after_line}  [tracker-organization]" for e in plan.config_edits)
    out.extend(f"  tracker {tracker_id}  carries the organization already: unchanged"
               for tracker_id in plan.config_bound)
    return out


def _effect_lines(plan: Plan, say: _Say) -> list:
    """Each effect on a line of its own; redacted, how many there are of each class."""
    if not say.redact:
        return [f"effect ({cls}): {text}" for cls, text in plan.effects]
    classes = [cls for cls, _text in plan.effects]
    return [f"effect ({cls}): {classes.count(cls)} (text withheld)" for cls in dict.fromkeys(classes)]


def preview(plan: Plan, *, redact: bool = False, labels=None) -> str:
    """The preview: one line per change (path, block, reason), each declared create,
    every note of a memory store with what becomes of it, each effect, each stop, and last
    the plan digest. Writes nothing.

    redact=True (opt-in; the default output is unchanged) prints no record path, value
    or stop text: a path by its label (from `labels`, else "record <n>"), a block by its
    line count, a scalar as "(value withheld)", a create by its size, the effects by class
    and count, a stop by its record's label or "the plan". Act names, fields, classes and
    reasons print as given, so a redacting caller puts no id or value in them. The digest
    line is unchanged."""
    say = _Say(True, _record_labels(plan, labels)) if redact else _Say()
    out = [f"migration harness — preview (writes nothing); producer: {plan.producer}"
           + (" (redacted: record paths, values and stop text withheld)" if redact else "")]
    for rel, data in plan.creates:
        size = len(data) if isinstance(data, bytes) else 0
        if redact:
            out.append(f"  create {say.record(rel)}  ({size} bytes)")
            continue
        sha = _sha(data)[:12] if isinstance(data, bytes) else "-"
        out.append(f"  create {rel}  ({size} bytes, sha256 {sha})")
    for act in plan.acts:
        out.append(f"act: {act.name}")
        for c in act.changes:
            where = say.record(c.path)
            if c.op == "clear":
                out.append(f"  {where}  clear {c.field}  [{c.write_class}] {c.reason}")
            elif redact and isinstance(c.value, tuple):
                out.append(f"  {where}  set {c.field}: {len(c.value)} line(s) withheld  "
                           f"[{c.write_class}] {c.reason}")
            elif redact:
                out.append(f"  {where}  set {c.field}: (value withheld)  [{c.write_class}] {c.reason}")
            elif isinstance(c.value, tuple):
                out.append(f"  {c.path}  set {c.field}:  [{c.write_class}] {c.reason}")
                out.extend(f"      {line}" for line in c.value)
            else:
                out.append(f"  {c.path}  set {c.field}: {c.value}  [{c.write_class}] {c.reason}")
    if plan.memory_root is not None:
        out.extend(_relocation_lines(plan, say))
    if plan.config_root is not None:
        out.extend(_tracker_lines(plan, say))
    out.extend(_effect_lines(plan, say))
    for s in plan.stops:
        out.append(say.stop(s))
    if _is_empty(plan) and not plan.stops:
        out.append("nothing to change")
    out.append(f"plan digest: {digest(plan)}")
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# Journal, lock, population.
# --------------------------------------------------------------------------- #

def _journal_path(root: Path) -> Path:
    return root / CONFIG_DIR / JOURNAL_NAME


def _lock_path(root: Path) -> Path:
    return root / CONFIG_DIR / LOCK_NAME


def _append(root: Path, event: str, run_id: str, producer: str, **fields) -> None:
    record = {"event": event, "run_id": run_id, "ts": _now(), "writer": WRITER,
              "producer": producer}
    record.update(fields)
    line = (json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            + "\n").encode("utf-8")
    fd = os.open(_journal_path(root), os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o666 & ~_umask())
    try:
        size = os.fstat(fd).st_size
        if size and os.pread(fd, 1, size - 1) != b"\n":
            line = b"\n" + line     # the last line was torn: this one starts on a line of its own
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)


def _read_journal(root: Path) -> list:
    path = _journal_path(root)
    events = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return events
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue        # a line torn by a crash mid-write is not an event
        if isinstance(record, dict) and "event" in record and "run_id" in record:
            events.append(record)
    return events


def _runs(root: Path) -> dict:
    runs = {}
    for e in _read_journal(root):
        runs.setdefault(e["run_id"], []).append(e)
    return runs


def _interrupted(root: Path) -> list:
    out = []
    for run_id, events in _runs(root).items():
        if any(e["event"] == "intent" for e in events) and \
                not any(e["event"] in TERMINAL_EVENTS for e in events):
            out.append(run_id)
    return sorted(out)


def _load_run(root: Path, run_id: str) -> tuple:
    if not isinstance(run_id, str) or not _RUN_ID_RE.match(run_id):
        raise UsageError(f"{run_id!r} is not a run id")
    events = _runs(root).get(run_id, [])
    intents = [e for e in events if e["event"] == "intent"]
    if not intents:
        raise UsageError(f"no run {run_id} in {CONFIG_DIR}/{JOURNAL_NAME}")
    intent = intents[0]
    if intent.get("relocations"):       # the journal names the store; judge it again before any use
        refusal = validate_root(intent["memory_root"], "memory-note", MEMORY_STORE,
                                others=(root, intent["workspace_root"]))
        if refusal:
            raise UsageError(f"the memory store run {run_id} recorded: {refusal}")
    if intent.get("config"):            # so is the operator config folder
        refusal = validate_root(intent["config_root"], "tracker-organization", CONFIG_ROOT, others=(root,))
        if refusal:
            raise UsageError(f"the operator config folder run {run_id} recorded: {refusal}")
    return intent, events


def _take_lock(root: Path, run_id: str, producer: str) -> None:
    path = _lock_path(root)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666 & ~_umask())
    except FileExistsError:
        try:
            holder = path.read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            holder = ""
        raise _GateRefused(
            f"the lock {CONFIG_DIR}/{LOCK_NAME} is held ({holder or 'no holder recorded'}): "
            f"another harness run may be in progress. The harness never removes it for you. "
            f"If no run is in progress: confirm that, delete {CONFIG_DIR}/{LOCK_NAME}, then "
            f"run --rollback <run-id> for the interrupted run it names.")
    try:
        os.write(fd, json.dumps({"run_id": run_id, "pid": os.getpid(), "started": _now(),
                                 "producer": producer}, sort_keys=True).encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def _release_lock(root: Path, run_id: str) -> None:
    path = _lock_path(root)
    try:
        holder = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if isinstance(holder, dict) and holder.get("run_id") == run_id:
        try:
            path.unlink()
        except FileNotFoundError:
            pass


class _GateRefused(Exception):
    """Internal: a gate refusal (exit 3)."""


def _excluded(name: str) -> bool:
    """Not in the population: OS metadata, the harness's own files, temps, copies and
    set-aside records (matched by name, never by run id)."""
    if name in OS_METADATA or name.startswith("._"):
        return True
    if name in (LOCK_NAME, JOURNAL_NAME) or name.startswith(TEMP_PREFIX):
        return True
    return name.startswith(".") and (COPY_INFIX in name or SET_ASIDE_INFIX in name)


def _walk(root: Path) -> dict:
    """{rel: (size, mtime_ns, inode)} for every regular file under root, minus the
    excluded names. Symbolic links are not followed and not counted."""
    out = {}
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames:
            if _excluded(name):
                continue
            full = os.path.join(dirpath, name)
            try:
                st = os.lstat(full)
            except OSError:
                continue
            if not stat.S_ISREG(st.st_mode):
                continue
            out[Path(full).relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns, st.st_ino)
    return out


def _snapshot(root: Path) -> dict:
    return {rel: [size, mtime, ino, _sha_file(root / rel)]
            for rel, (size, mtime, ino) in _walk(root).items()}


def _walk_store(memory_root: Path) -> dict:
    """_walk() of the memory store's direct children."""
    return {name: st for name, st in _walk(memory_root).items() if "/" not in name}


def _copy_path(root: Path, rel: str, run_id: str) -> Path:
    p = root / rel
    return p.parent / f".{p.name}{COPY_INFIX}{run_id}"


def _set_aside_path(root: Path, rel: str, run_id: str) -> Path:
    p = root / rel
    return p.parent / f".{p.name}{SET_ASIDE_INFIX}{run_id}"


# --------------------------------------------------------------------------- #
# Writes (the repair-warn-log-escapes.py copy idiom, keyed by run id).
# --------------------------------------------------------------------------- #

class _RunAbort(Exception):
    """A write found the tree other than the plan expected; the run stops. `unnamed` is a
    later edit's text without the file's name: a redacted run prints that, since it says what
    to do before the rollback, and withholds any other text."""

    def __init__(self, text: str, unnamed: str = ""):
        super().__init__(text)
        self.unnamed = unnamed


class _ConfigTooShort(Exception):
    """operator.toml has lost lines since the plan, so a planned line has no place in it. The
    text names no file, so a redacted run prints it too."""
    unnamed = "the operator config is shorter than the one the plan read"

    def __init__(self):
        super().__init__(self.unnamed)


def _edited(name: str, how: str, what: str = "changed") -> _RunAbort:
    """The stop for a later edit of `name`: `what` became of it, `how` it was found, and the
    way back."""
    how = f"{what} under the run, {how} first, or the rollback refuses"
    return _RunAbort(f"{name} {how}", f"a file {how}")


# No file holds the bytes from before the edit, so only the edit's own writer can undo it.
_BEFORE_ITS_COPY = ("before the run had copied it, so no copy holds the earlier bytes: take the "
                    "later edit out by hand")


class _TreeMoved(Exception):
    """A file read for the intent is not the one the plan read; nothing is written yet."""


class _RollbackStopped(Exception):
    """A rollback write the OS refused: the record it stopped at, the error with its
    paths relative to the root, and what the rollback had done before it stopped."""

    def __init__(self, rel: str, text: str, restored: list, set_aside: list):
        super().__init__(f"{rel}: {text}")
        self.rel, self.text = rel, text
        self.restored, self.set_aside = restored, set_aside


def _shown(path, root: Path, memory_root=None, config_root=None) -> str:
    """A path as the operator reads it: relative to the root, `memory:<name>` for a file
    in the run's memory store, `config:<name>` for one in its operator config folder, or its
    basename when it lies outside them all. Never an absolute machine path."""
    raw = os.fsdecode(path)
    full = Path(os.path.abspath(raw))
    try:
        return full.relative_to(root).as_posix()
    except ValueError:
        pass
    if memory_root is not None and full.parent == Path(memory_root):
        return MEMORY_PREFIX + full.name
    if config_root is not None and full.parent == Path(config_root):
        return CONFIG_PREFIX + full.name
    return Path(raw).name


def _error_text(exc: BaseException, root: Path, memory_root=None, config_root=None) -> str:
    """An error's text for the operator, every path in it as _shown() gives it. An OS
    error is rebuilt from its message and the file(s) it names, never from str(),
    which carries the absolute path; any other error has the root cut from its text."""
    if isinstance(exc, OSError):
        names = [_shown(f, root, memory_root, config_root)
                 for f in (exc.filename, exc.filename2) if f is not None]
        text = exc.strerror or type(exc).__name__
        return f"{text}: {' -> '.join(names)}" if names else text
    return str(exc).replace(str(root) + os.sep, "").replace(str(root), ".")


def _write_new(path: Path, data: bytes, name: str, like: Optional[Path] = None) -> None:
    """Create `path`, which a message calls `name`, through a temp file; it takes the mode of
    `like`, or the default."""
    fd, tmp = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if like is None:
            os.chmod(tmp, 0o666 & ~_umask())
        else:
            shutil.copymode(like, tmp)
        if os.path.lexists(path):
            raise _edited(name, "before its create. It is left as found: move it elsewhere", "appeared")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _replace_with_copy(root: Path, rel: str, run_id: str, before_sha: str, after: bytes) -> None:
    path = root / rel
    copy = _copy_path(root, rel, run_id)
    if os.path.lexists(copy):
        raise _RunAbort(f"{copy.name} already exists")
    shutil.copy2(path, copy)
    fd, tmp = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(after)
            fh.flush()
            os.fsync(fh.fileno())
        shutil.copymode(path, tmp)
        if _sha_file(copy) != before_sha:
            raise _edited(rel, _BEFORE_ITS_COPY)
        if _FAULT["before_replace"]:
            raise _SimulatedCrash("before replace")
        # Another writer takes no lock, so an edit can land after the copy. This read narrows
        # that window and does not close it: an edit between this line and the replace is lost.
        if _sha_file(path) != before_sha:
            raise _edited(rel, "after its copy was made. The later edit is left as found: save it "
                               "elsewhere and put its copy back in its place")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _restore_from_copy(root: Path, rel: str, run_id: str) -> None:
    path = root / rel
    copy = _copy_path(root, rel, run_id)
    fd, tmp = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=str(path.parent))
    os.close(fd)
    try:
        shutil.copy2(copy, tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _set_aside(root: Path, rel: str, run_id: str) -> str:
    target = _set_aside_path(root, rel, run_id)
    if os.path.lexists(target):
        raise _RunAbort(f"{target.name} already exists")
    os.rename(root / rel, target)
    return target.relative_to(root).as_posix()


def _make_parents(root: Path, rel: str, run_id: str, producer: str) -> None:
    """Create the missing folders above `rel`, each journaled."""
    missing = []
    parent = (root / rel).parent
    while parent != root and not parent.exists():
        missing.append(parent)
        parent = parent.parent
    for d in reversed(missing):
        d.mkdir()
        _append(root, "dir-created", run_id, producer, path=d.relative_to(root).as_posix())


def _store_moved(plan: Plan) -> list:
    """What moved since the plan read the memory store: MEMORY.md or a listed note that was
    edited, added or removed, and a destination that now exists."""
    if not plan.relocations:
        return []
    was = dict(plan.memory_files)
    now = {name: _sha(data) for name, data in _read_store(plan.memory_root).items()}
    return ([MEMORY_PREFIX + n for n in sorted(was.keys() | now.keys()) if was.get(n) != now.get(n)]
            + [r.dest_rel for r in plan.relocations if os.path.lexists(plan.root / r.dest_rel)])


def _planned_bytes(path: Path, sha: str, name: str) -> bytes:
    """The bytes of a file the run will write, which must be the ones the plan read. Each use
    of them rests on the plan (a line number, an edit judged against them), so bytes read
    again are compared with it and never become the before-state by being read."""
    data = path.read_bytes()
    if _sha(data) != sha:
        raise _TreeMoved(name)
    return data


def _store_population(plan: Plan) -> dict:
    """The memory store's files, for the intent of a memory-note run; nothing for any other."""
    if not plan.relocations:
        return {}
    store = plan.memory_root
    return {"memory_population": {name: [size, mtime, ino, _sha_file(store / name)]
                                  for name, (size, mtime, ino) in _walk_store(store).items()}}


def _relocation_intent(plan: Plan) -> dict:
    """What a memory-note run adds to its intent, beside the store's population; nothing for
    any other run. MEMORY.md's before-sha is the previewed file's, as its line numbers are."""
    if not plan.relocations:
        return {}
    lines = sorted({n for r in plan.relocations for n in r.index_lines})
    was = dict(plan.memory_files)[MEMORY_INDEX]
    index = _planned_bytes(plan.memory_root / MEMORY_INDEX, was, MEMORY_PREFIX + MEMORY_INDEX)
    return {"memory_root": str(plan.memory_root), "workspace_root": str(plan.workspace_root),
            "relocations": [dataclasses.asdict(r) for r in plan.relocations],
            "index": {"lines": lines, "before_sha": was,
                      "after_sha": _sha(_without_lines(index, lines))} if lines else None}


def _move_notes(root: Path, run_id: str, producer: str, intent: dict, step) -> None:
    """The memory-note writes, in an order that leaves each note's content in one place at
    least, whatever stops the run: every destination, then MEMORY.md, then each note is
    renamed to its own copy name. Nothing is deleted. `step` runs after each write."""
    store = Path(intent["memory_root"])
    for r in intent["relocations"]:
        source, dest = store / r["note"], root / r["dest_rel"]
        data = source.read_bytes()
        if _sha(data) != r["before_sha"]:       # before the write: a rollback sets aside only these bytes
            raise _edited(MEMORY_PREFIX + r["note"], _BEFORE_ITS_COPY)
        _make_parents(root, r["dest_rel"], run_id, producer)
        _write_new(dest, data, r["dest_rel"], like=source)
        _append(root, "relocated-in", run_id, producer, path=r["dest_rel"], sha=_sha_file(dest))
        step()
    index = intent["index"]
    if index:
        after = _without_lines((store / MEMORY_INDEX).read_bytes(), index["lines"])
        _replace_with_copy(store, MEMORY_INDEX, run_id, index["before_sha"], after)
        _append(root, "changed", run_id, producer, path=MEMORY_PREFIX + MEMORY_INDEX,
                after_sha=index["after_sha"])
        step()
    for r in intent["relocations"]:
        copy = _copy_path(store, r["note"], run_id)
        if os.path.lexists(copy):
            raise _RunAbort(f"{copy.name} already exists")
        if _sha_file(store / r["note"]) != r["before_sha"]:
            raise _edited(MEMORY_PREFIX + r["note"], "after it was written to the organization's home. "
                          "The file there holds the earlier bytes: save the later edit elsewhere and "
                          "put them back")
        os.rename(store / r["note"], copy)
        _append(root, "relocated-out", run_id, producer, path=MEMORY_PREFIX + r["note"],
                to=MEMORY_PREFIX + copy.name)
        step()


def _config_moved(plan: Plan) -> list:
    """The operator config, when it is not the file the plan read."""
    if not plan.config_edits or _sha_file(plan.config_root / CONFIG_FILE) == plan.config_sha:
        return []
    return [CONFIG_KEY]


def _config_intent(plan: Plan) -> dict:
    """What a tracker-organization run adds to its intent; nothing for any other run. The
    before-sha is the previewed file's, so the write refuses any other content."""
    if not plan.config_edits:
        return {}
    after = _with_tracker_keys(_planned_bytes(plan.config_root / CONFIG_FILE, plan.config_sha, CONFIG_KEY),
                               plan.config_edits)
    return {"config_root": str(plan.config_root),
            "config": {"before_sha": plan.config_sha, "after_sha": _sha(after),
                       "edits": [dataclasses.asdict(e) for e in plan.config_edits]}}


def _planned_edits(intent: dict) -> list:
    return [ConfigEdit(**e) for e in intent["config"]["edits"]]


def _write_config(root: Path, run_id: str, producer: str, intent: dict, step) -> None:
    """The tracker-organization write: one copy and one replace of the operator config."""
    folder, config = Path(intent["config_root"]), intent["config"]
    try:
        after = _with_tracker_keys((folder / CONFIG_FILE).read_bytes(), _planned_edits(intent))
    except IndexError:
        raise _ConfigTooShort() from None
    _replace_with_copy(folder, CONFIG_FILE, run_id, config["before_sha"], after)
    _append(root, "changed", run_id, producer, path=CONFIG_KEY, after_sha=config["after_sha"])
    step()


def _move_intent(plan: Plan) -> dict:
    """What a move adds to its run's intent: its descriptor and the workspace root, so the
    state it leaves can be told without the operator's arguments; nothing for any other run."""
    if plan.move is None:
        return {}
    return {"move": {**dataclasses.asdict(plan.move), "workspace_root": str(plan.workspace_root)}}


# --------------------------------------------------------------------------- #
# Verify.
# --------------------------------------------------------------------------- #

def _intent_files(intent: dict) -> list:
    return intent.get("files", [])


def _changed_paths(events: list) -> set:
    return {e["path"] for e in events if e["event"] == "changed"}


def _v1(root: Path, run_id: str, f: dict) -> list:
    """V1 for one planned file: bytes against copy + planned edits, the reader
    round-trip, and the frontmatter line delta."""
    rel = f["path"]
    edits = [(e[0], e[1], tuple(e[2]) if isinstance(e[2], list) else e[2]) for e in f.get("edits", [])]
    current_path = root / rel
    try:
        current = current_path.read_bytes()
    except OSError:
        return [f"V1: {rel} is missing"]
    if not edits:               # a declared create the run did not change
        if _sha(current) != f.get("created_sha"):
            return [f"V1: {rel} is not the bytes the run created"]
        return []
    if f.get("created") and not os.path.lexists(_copy_path(root, rel, run_id)):
        return [f"V1: {rel} has no copy to verify against"]
    try:
        base = _copy_path(root, rel, run_id).read_bytes()
    except OSError:
        return [f"V1: {rel} has no copy to verify against"]
    diags = []
    try:
        expected = _apply_edits(base, edits)
        delta = _planned_delta(base, edits)
    except WriterRefusal as exc:
        return [f"V1: {rel}: the planned edits no longer apply to its copy ({exc})"]
    cur_s, cur_st = read_frontmatter(current_path)
    base_s, _base_st = _read_fm_data(base)
    planned = {field: (op, value) for field, op, value in edits}
    if cur_st != "ok":
        diags.append(f"V1: {rel}: the reader finds no frontmatter after the write")
    for field, (op, value) in planned.items():
        if op == "set":
            want = value if isinstance(value, str) else ""
            got = cur_s.get(field)
            if got != want:
                diags.append(f"V1: {rel}: the reader returns {field} = {got!r}, planned {want!r}")
        elif field in cur_s:
            diags.append(f"V1: {rel}: the reader still finds {field}, planned cleared")
    for k, v in base_s.items():
        if k not in planned and cur_s.get(k) != v:
            diags.append(f"V1: {rel}: unplanned key {k} reads {cur_s.get(k)!r}, its copy {v!r}")
    for k in cur_s:
        if k not in planned and k not in base_s:
            diags.append(f"V1: {rel}: unplanned key {k} appeared")
    text_base = base.decode("utf-8", errors="replace")
    text_cur = current.decode("utf-8", errors="replace")
    be = frontmatter_end(text=text_base)
    ce = frontmatter_end(text=text_cur)
    moved = None if ce is None else ce - (be if be is not None else -1)
    if moved != delta:
        diags.append(f"V1: {rel}: the frontmatter end moved by {moved}, planned {delta}")
    if current != expected:
        diags.append(f"V1: {rel} differs from its copy plus the planned edits on an unplanned line")
    return diags


def _v1_frontmatter(root: Path, run_id: str, f: dict, _intent: dict) -> list:
    return _v1(root, run_id, f)


def _v1_memory_note(root: Path, _run_id: str, r: dict, intent: dict) -> list:
    """V1 for one moved note: byte for byte at its destination, and gone from the store.
    A note need not carry frontmatter, so none is read."""
    where = MEMORY_PREFIX + r["note"]
    diags = []
    if _sha_file(root / r["dest_rel"]) != r["before_sha"]:
        diags.append(f"V1: {r['dest_rel']} is not {where} byte for byte")
    if os.path.lexists(Path(intent["memory_root"]) / r["note"]):
        diags.append(f"V1: {where} is still in the memory store")
    return diags


def _v1_index(run_id: str, intent: dict) -> list:
    """V1 for MEMORY.md: its copy, less exactly the moved notes' lines."""
    if not intent.get("index"):
        return []
    store, where = Path(intent["memory_root"]), MEMORY_PREFIX + MEMORY_INDEX
    try:
        base = _copy_path(store, MEMORY_INDEX, run_id).read_bytes()
        current = (store / MEMORY_INDEX).read_bytes()
    except OSError:
        return [f"V1: {where} or its copy is missing"]
    if current != _without_lines(base, intent["index"]["lines"]):
        return [f"V1: {where} differs from its copy less the moved notes' lines"]
    return []


def _v1_tracker_organization(_root: Path, run_id: str, _config: dict, intent: dict) -> list:
    """V1 for the operator config: less the planned lines it is its copy, byte for byte, and
    the tracker reader returns each row as it was, with the organization on the planned ones."""
    folder, edits = Path(intent["config_root"]), _planned_edits(intent)
    copy = _copy_path(folder, CONFIG_FILE, run_id)
    try:
        base, current = copy.read_bytes(), (folder / CONFIG_FILE).read_bytes()
    except OSError:
        return [f"V1: {CONFIG_KEY} or its copy cannot be read"]
    diags = []
    if not _only_keys_added(base, current, edits):
        diags.append(f"V1: {CONFIG_KEY} differs from its copy plus the planned lines")
    try:
        was, now = _tracker_rows(copy), _tracker_rows(folder / CONFIG_FILE)
    except HarnessStop as exc:
        return diags + [f"V1: {CONFIG_KEY}: {exc}"]
    planned = {e.tracker_id: e.organization_id for e in edits}
    want = [row + planned.get(row.split("\t", 1)[0], "") for row in was]
    if now != want or not planned.keys() <= {row.split("\t", 1)[0] for row in was}:
        diags.append(f"V1: {CONFIG_KEY}: the tracker reader does not return the planned organization "
                     f"on each planned tracker and every other row as it was")
    return diags


# V1 by write class: predicate(root, run id, the intent's entry, the intent). A class whose
# files the frontmatter reader cannot judge brings its own.
V1_BY_CLASS = {"anchor": _v1_frontmatter, "owner-key": _v1_frontmatter, "org-field": _v1_frontmatter,
               "initiative-sponsor": _v1_frontmatter, "create": _v1_frontmatter,
               "tracker-organization": _v1_tracker_organization,
               "memory-note": _v1_memory_note}


def _v1_predicates(intent: dict, rel: str) -> list:
    """The V1 predicates of one planned file, by the classes of the changes its run made to
    it; a file only created is the create class's."""
    classes = [c[4] for act in intent.get("acts", []) for c in act["changes"] if c[0] == rel]
    return list(dict.fromkeys(V1_BY_CLASS.get(cls, _v1_frontmatter) for cls in classes or ["create"]))


def _foreign(base: Path, population: dict, now: dict, planned: set, created: set, prefix="") -> list:
    """[(path, how)] for each file that changed, went or appeared outside the plan."""
    foreign = []
    for rel, (size, mtime, ino, sha) in sorted(population.items()):
        if rel in planned:
            continue
        st = now.get(rel)
        if st is None:
            foreign.append((prefix + rel, "removed"))
        elif st != (size, mtime, ino) and _sha_file(base / rel) != sha:
            foreign.append((prefix + rel, "changed"))
    for rel in sorted(now):
        if rel not in population and rel not in planned and rel not in created:
            foreign.append((prefix + rel, "appeared"))
    return foreign


def _v2(root: Path, intent: dict) -> list:
    """V2: the foreign paths (changed, removed or appeared outside the plan), in the
    projects root and, for a memory-note run, in the memory store. A config root is not
    walked: other tools write there, and its one planned file is V1's."""
    relocations = intent.get("relocations", [])
    out = _foreign(root, intent.get("population", {}), _walk(root),
                   {f["path"] for f in _intent_files(intent)},
                   {c["path"] for c in intent.get("creates", [])} | {r["dest_rel"] for r in relocations})
    if relocations:
        store = Path(intent["memory_root"])
        out += _foreign(store, intent["memory_population"], _walk_store(store),
                        {name for name, _sha256 in _store_writes(intent)}, set(), MEMORY_PREFIX)
    return out


def _store_writes(intent: dict) -> list:
    """[(name, before-sha)] of each store file a memory-note run writes or moves out."""
    out = [(r["note"], r["before_sha"]) for r in intent.get("relocations", [])]
    if intent.get("index"):
        out.append((MEMORY_INDEX, intent["index"]["before_sha"]))
    return out


def _v3(root: Path, run_id: str, intent: dict, events: list, at=None) -> list:
    diags = []
    changed = _changed_paths(events)
    for f in _intent_files(intent):
        if f["path"] not in changed:
            continue
        copy = _copy_path(root, f["path"], run_id)
        if _sha_file(copy) != f["before_sha"]:
            diags.append(f"V3: {copy.relative_to(root).as_posix()} no longer matches the "
                         f"before-sha of {f['path']}")
            if at is not None:
                at.append(f["path"])
    for name, sha in _store_writes(intent):
        copy = _copy_path(Path(intent["memory_root"]), name, run_id)
        if _sha_file(copy) != sha:
            diags.append(f"V3: {MEMORY_PREFIX}{copy.name} no longer matches the before-sha of "
                         f"{MEMORY_PREFIX}{name}")
            if at is not None:
                at.append(MEMORY_PREFIX + name)
    if intent.get("config"):
        copy = _copy_path(Path(intent["config_root"]), CONFIG_FILE, run_id)
        if _sha_file(copy) != intent["config"]["before_sha"]:
            diags.append(f"V3: {CONFIG_PREFIX}{copy.name} no longer matches the before-sha of "
                         f"{CONFIG_KEY}")
            if at is not None:
                at.append(CONFIG_KEY)
    return diags


def _v4(root: Path, intent: dict, at: list) -> list:
    """V4: the path resolver gives each moved note to its organization, by owned_paths, and
    each record of a move to the organization its act leaves it with."""
    diags = []
    for r in intent.get("relocations", []):
        why = _ownership_refusal(root, Path(intent["workspace_root"]), r["dest_rel"],
                                 r["organization_id"], None)
        if why:
            diags.append(f"V4: {r['dest_rel']}: {why}")
            at.append(r["dest_rel"])
    for rel, why in _move_owners(root, intent.get("move")):
        diags.append(f"V4: {rel}: {why}")
        at.append(rel)
    return diags


def _move_owners(root: Path, move: Optional[dict]) -> list:
    """[(path, why)] for each record a move's act left with another owner than it should:
    after the first act the record is no longer the old organization's, after the second it and
    its members are the new one's, and after a put-back the old one's."""
    if not move:
        return []
    left = move["act"] == "deregister"
    owner = move["target"] if move["act"] == "register" else move["source"]
    out = []
    for rel in [move["record"]] + ([] if left else list(move["members"])):
        try:
            res = _ask_resolver("resolve_path", root / rel, root, Path(move["workspace_root"]), None)
        except HarnessStop as exc:
            out.append((rel, str(exc)))
            continue
        if (res.cls == "resolved" and res.organization_id == owner) == left:
            out.append((rel, f"the path resolver answers {_answered(res)}"
                             + (f", {res.organization_id}" if res.organization_id else "")
                             + f", {'and it should have left' if left else 'not'} {owner}"))
    return out


def _touched(root: Path, intent: dict) -> int:
    n = 0
    for f in _intent_files(intent):
        cur = _sha_file(root / f["path"])
        if f.get("created"):
            n += cur is not None
        else:
            n += cur is not None and cur != f["before_sha"]
    for r in intent.get("relocations", []):
        n += not os.path.lexists(Path(intent["memory_root"]) / r["note"])
    if intent.get("config"):
        n += _sha_file(Path(intent["config_root"]) / CONFIG_FILE) not in (None, intent["config"]["before_sha"])
    return n


def _verify_run(root: Path, run_id: str, intent: dict, events: list) -> dict:
    v1, v1_at, v3_at = [], [], []
    changed = _changed_paths(events)
    for f in _intent_files(intent):
        if f.get("edits") and f["path"] not in changed:
            v1.append(f"V1: {f['path']} was never changed by the run")
            v1_at.append(f["path"])
            continue
        found = [d for check in _v1_predicates(intent, f["path"]) for d in check(root, run_id, f, intent)]
        v1.extend(found)
        v1_at.extend([f["path"]] * len(found))
    for r in intent.get("relocations", []):
        found = V1_BY_CLASS["memory-note"](root, run_id, r, intent)
        v1.extend(found)
        v1_at.extend([MEMORY_PREFIX + r["note"]] * len(found))
    found = _v1_index(run_id, intent)
    v1.extend(found)
    v1_at.extend([MEMORY_PREFIX + MEMORY_INDEX] * len(found))
    config = [intent["config"]] if intent.get("config") else []
    for c in config:
        found = V1_BY_CLASS["tracker-organization"](root, run_id, c, intent)
        v1.extend(found)
        v1_at.extend([CONFIG_KEY] * len(found))
    v4_at = []
    foreign = _v2(root, intent)
    ended, orgs = _ended_files(root, [rel for rel, _how in foreign], _run_workspace(intent))
    v2 = [f"V2: {rel} {how} outside the plan" for rel, how in foreign if rel not in ended]
    for how in ("changed", "removed", "appeared"):
        v2 += [f"V2: {n} file(s) of {whose} {how} outside the plan"
               for n, whose in _counted([ended[rel] for rel, h in foreign if h == how and rel in ended], orgs)]
    v3 = _v3(root, run_id, intent, events, v3_at)
    return {"v1": v1, "v2": v2, "v3": v3, "foreign": [rel for rel, _how in foreign],
            "v4": _v4(root, intent, v4_at), "ended": sorted(ended),
            "v1_at": v1_at, "v2_how": [how for _rel, how in foreign], "v3_at": v3_at, "v4_at": v4_at,
            "planned": len(_intent_files(intent)) + len(intent.get("relocations", [])) + len(config),
            "touched": _touched(root, intent)}


def _where_named(v: dict, events: list) -> list:
    """The line that says where the operator finds the files V2 counts, if it counts any: the
    run's verify-failed entry, when that lists them, else the population in its intent."""
    if not v["ended"]:
        return []
    listed = {rel for e in events if e["event"] == "verify-failed" for rel in e.get("foreign", ())}
    where = f"entry in {CONFIG_DIR}/{JOURNAL_NAME}"
    return [f"the files that V2 counts: this run's verify-failed {where} names them"
            if listed.issuperset(v["ended"]) else
            f"the files that V2 counts: compare with this run's intent {where}, which holds every file as it was"]


def verify(root, run_id) -> dict:
    """Re-verify a run against the population its intent recorded. Never undoes
    anything. Exit 0 clean, 1 findings, 2 unknown run."""
    root = Path(root).resolve()
    intent, events = _load_run(root, run_id)
    kinds = [e["event"] for e in events]
    res = {"run_id": run_id, "exit": EXIT_CLEAN, "findings": [], "lines": []}
    if "rolled-back" in kinds:
        res["lines"].append(f"run {run_id} was rolled back: nothing to verify")
        return res
    if not any(k in TERMINAL_EVENTS for k in kinds):
        res["exit"] = EXIT_FINDINGS
        res["findings"].append(f"run {run_id} never completed: roll it back with --rollback {run_id}")
        res["lines"] += res["findings"]
        return res
    v = _verify_run(root, run_id, intent, events)
    v1, v2, v3, v4 = _run_say(intent).verdicts(v)
    findings = v1 + v2 + v3 + v4 + ([] if intent.get("redact") else _where_named(v, events))
    opened = open_move(root) if intent.get("move") else None
    if opened and opened.first_run == run_id:
        findings += ["the move this run began is half done, detail withheld"] if intent.get("redact") else \
            list(opened.lines)
    res["findings"] = findings
    res["lines"] += findings
    if findings:
        res["exit"] = EXIT_FINDINGS
    else:
        res["lines"].append(f"planned {v['planned']} = touched {v['touched']}; no other change")
    return res


# --------------------------------------------------------------------------- #
# Rollback.
# --------------------------------------------------------------------------- #

def _classify_rollback(root: Path, run_id: str, intent: dict) -> list:
    """[(rel, action, current sha)] for each planned file, per the ROLLBACK table."""
    out = []
    for f in _intent_files(intent):
        rel = f["path"]
        cur = _sha_file(root / rel)
        created = bool(f.get("created"))
        edited = bool(f.get("edits"))
        copy_ok = _sha_file(_copy_path(root, rel, run_id)) == f["before_sha"]
        if not created:
            if cur == f["after_sha"]:
                action = "restore" if copy_ok else "foreign"
            elif cur == f["before_sha"]:
                action = "nothing"
            else:
                action = "foreign"
        elif cur is None:
            action = "nothing"
        elif edited and cur == f["after_sha"]:
            action = "restore+set-aside" if copy_ok else "foreign"
        elif cur == f["created_sha"]:
            action = "set-aside"
        else:
            action = "foreign"
        out.append((rel, action, cur))
    return out + _classify_notes(root, run_id, intent) + _classify_config(run_id, intent)


def _classify_config(run_id: str, intent: dict) -> list:
    """_classify_rollback() for a tracker-organization run: the operator config, as a changed
    file."""
    config = intent.get("config")
    if not config:
        return []
    folder = Path(intent["config_root"])
    cur = _sha_file(folder / CONFIG_FILE)
    if cur == config["before_sha"]:
        action = "nothing"
    elif cur == config["after_sha"] and \
            _sha_file(_copy_path(folder, CONFIG_FILE, run_id)) == config["before_sha"]:
        action = "restore"
    else:
        action = "foreign"
    return [(CONFIG_KEY, action, cur)]


def _classify_notes(root: Path, run_id: str, intent: dict) -> list:
    """_classify_rollback() for a memory-note run. Each note and MEMORY.md come before the
    destinations, so a note is back in the store before its moved file is set aside."""
    out = []
    index = intent.get("index") or {}
    for name, before in _store_writes(intent):
        store = Path(intent["memory_root"])
        cur = _sha_file(store / name)
        ran = index["after_sha"] if name == MEMORY_INDEX else None     # what the run left there
        if cur == before:
            action = "nothing"
        elif cur == ran and _sha_file(_copy_path(store, name, run_id)) == before:
            action = "restore"
        else:
            action = "foreign"
        out.append((MEMORY_PREFIX + name, action, cur))
    for r in intent.get("relocations", []):
        cur = _sha_file(root / r["dest_rel"])
        action = "nothing" if cur is None else "set-aside" if cur == r["before_sha"] else "foreign"
        out.append((r["dest_rel"], action, cur))
    return out


def _note_holders(root: Path, run_id: str, intent: dict, foreign: list) -> dict:
    """{moved file: (note, the file that holds the note's content, or None)} for each note among
    `foreign`: its place in the store is another writer's, so a restore cannot put it back."""
    out = {}
    for r in intent.get("relocations", []):
        if MEMORY_PREFIX + r["note"] not in foreign:
            continue
        copy = _copy_path(Path(intent["memory_root"]), r["note"], run_id)
        holder = None
        for rel, folder, name in ((r["dest_rel"], root, r["dest_rel"]),
                                  (MEMORY_PREFIX + copy.name, copy.parent, copy.name)):
            if _sha_file(folder / name) == r["before_sha"]:
                holder = rel
                break
        out[r["dest_rel"]] = (MEMORY_PREFIX + r["note"], holder)
    return out


def _located(root: Path, intent: dict, rel: str) -> tuple:
    """(folder, path under it) of a file a rollback names. A store file is `memory:<name>`
    with no folder part, and every destination has one, so the two cannot be confused. A
    tracker-organization run names the operator config alone."""
    if intent.get("relocations") and rel.startswith(MEMORY_PREFIX) and "/" not in rel:
        return Path(intent["memory_root"]), rel[len(MEMORY_PREFIX):]
    if intent.get("config") and rel == CONFIG_KEY:
        return Path(intent["config_root"]), CONFIG_FILE
    return root, rel


def _ways_back(root: Path, run_id: str, say: _Say) -> str:
    """What an interrupted run's message adds to its reason: for each file the rollback would
    refuse as it reads now, what to do before it. Empty when there is none, and when the files
    cannot be read, so that the reason itself always prints."""
    out = []
    try:
        events = _runs(root)[run_id]
        intent = next(e for e in events if e["event"] == "intent")
        placed = {e["path"] for e in events if e["event"] in ("created", "relocated-in")}
        before = {f["path"]: f["before_sha"] for f in _intent_files(intent)}
        before.update((MEMORY_PREFIX + name, sha) for name, sha in _store_writes(intent))
        before[CONFIG_KEY] = (intent.get("config") or {}).get("before_sha")
        moved = {MEMORY_PREFIX + r["note"]: r["dest_rel"] for r in intent.get("relocations", [])}
        new = {c["path"] for c in intent["creates"]} | set(moved.values())
        for rel, action, cur in _classify_rollback(root, run_id, intent):
            if action != "foreign":
                continue
            base, name = _located(root, intent, rel)
            what = "went missing" if cur is None else "changed"
            save = ": " if cur is None else ". The later edit is left as found: save it elsewhere and "
            if rel in new:
                what = "changed" if rel in placed else "appeared"
                how = "and is left as found: move it elsewhere"
            elif _sha_file(_copy_path(base, name, run_id)) == before[rel]:
                how = f"after its copy was made{save}put its copy back in its place"
            elif rel in moved and _sha_file(root / moved[rel]) == before[rel]:
                how = ("after it was written to the organization's home. The file there holds the "
                       "earlier bytes: " + ("" if cur is None else "save the later edit elsewhere and ")
                       + "put them back")
            else:
                how = "and no copy holds the earlier bytes: put them back by hand"
            way = _edited(rel, how, what)
            out.append(way.unnamed if say.redact else str(way))
    except Exception:
        return ""
    return "".join(f". {way}" for way in out)


def _later_act_stands(root: Path, run_id: str, intent: dict, events: list) -> Optional[str]:
    """Why an act of a move is not rolled back yet, or None, as for every other run. While a later
    act on the same record stands, the record is where that one left it. To take an earlier act
    back would clear its owner, or write a `rolled-back` line for nothing, and once the later acts
    were rolled back too, no run would say that the record has no owner."""
    record = (intent.get("move") or {}).get("record")
    if not record or any(e["event"] == "rolled-back" for e in events):
        return None
    runs = list(_runs(root).items())
    here = [run for run, _found in runs].index(run_id)
    for later, found in reversed(runs[here + 1:]):
        move = found[0].get("move") or {}
        if move.get("record") != record:
            continue
        returned = (move.get("act"), move.get("first_run")) == ("return", run_id)
        if _in_place(found) or _left_its_record(found):
            if returned:
                return (f"rollback refused: run {later} put this move back, so there is nothing to roll back. To undo "
                        f"that, roll back run {later} (--rollback {later})")
            return (f"rollback refused: run {later} moved this record later. Roll that run back first "
                    f"(--rollback {later})")
        if not any(e["event"] in TERMINAL_EVENTS for e in found):
            return (f"rollback refused: run {later}, {'the put-back of this move' if returned else 'a later act on this record'}, "
                    f"was interrupted, or is still running. Once no run is in progress, roll that run back first "
                    f"(--rollback {later})")
    return None


def _rollback_digest(run_id: str, actions: list) -> str:
    blob = json.dumps({"run_id": run_id, "actions": sorted([list(a) for a in actions])},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def rollback_preview(root, run_id) -> str:
    """What --rollback RUN_ID would do, file by file; ends "plan digest: <64 hex>"."""
    root = Path(root).resolve()
    intent, events = _load_run(root, run_id)
    actions = _classify_rollback(root, run_id, intent)
    out = [f"migration harness — rollback preview of run {run_id} (writes nothing)"]
    if any(e["event"] == "rolled-back" for e in events):
        out.append(f"run {run_id} is already rolled back")
    stands = _later_act_stands(root, run_id, intent, events)
    if stands:
        out.append(stands)
    labels = {"restore": "restore from its copy", "nothing": "nothing to do",
              "set-aside": f"set aside as .<name>{SET_ASIDE_INFIX}{run_id}",
              "restore+set-aside": "restore the created bytes, then set aside",
              "foreign": "FOREIGN EDIT: the whole rollback refuses"}
    say = _run_say(intent)
    for rel, action, _cur in actions:
        out.append(f"  {say.record(rel)}  {labels[action]}")
    restores = sum(a in ("restore", "restore+set-aside") for _r, a, _c in actions)
    asides = sum(a in ("set-aside", "restore+set-aside") for _r, a, _c in actions)
    out.append(f"{restores} restore(s), {asides} set aside")
    out.append(f"plan digest: {_rollback_digest(run_id, actions)}")
    return "\n".join(out)


_MOVED_UNDER_LOCK = ("it no longer reads what the rollback classified under its lock, so it "
                     "is left as found")


def _perform_rollback(root: Path, run_id: str, intent: dict, actions: list, producer: str,
                      say=None) -> tuple:
    """Each write first re-reads its file: a restore expects the sha the classification
    read, and a set-aside expects that sha, or the copy's before-sha once the same step
    has restored it. A file that reads otherwise stops the rollback there."""
    restored, set_aside = [], []
    before = {f["path"]: f["before_sha"] for f in _intent_files(intent)}
    for rel, action, cur in actions:
        base, name = _located(root, intent, rel)
        try:
            if action in ("restore", "restore+set-aside"):
                if _sha_file(base / name) != cur:
                    raise _RollbackStopped(rel, _MOVED_UNDER_LOCK, restored, set_aside)
                _restore_from_copy(base, name, run_id)
                restored.append(rel)
                _append(root, "restored", run_id, producer, path=rel, sha=_sha_file(base / name))
            if action in ("set-aside", "restore+set-aside"):
                expect = before[rel] if action == "restore+set-aside" else cur
                if _sha_file(root / rel) != expect:
                    raise _RollbackStopped(rel, _MOVED_UNDER_LOCK, restored, set_aside)
                target = _set_aside(root, rel, run_id)
                set_aside.append(rel)
                _append(root, "set-aside", run_id, producer, path=rel, to=target)
        except OSError as exc:
            raise _RollbackStopped(rel, (say or _Say()).error(exc, root), restored,
                                   set_aside) from None
    return restored, set_aside


def _at_before_state(root: Path, intent: dict) -> list:
    """The planned files that do not read their before state."""
    off = []
    for f in _intent_files(intent):
        cur = _sha_file(root / f["path"])
        if f.get("created"):
            if cur is not None:
                off.append(f["path"])
        elif cur != f["before_sha"]:
            off.append(f["path"])
    for name, before in _store_writes(intent):
        if _sha_file(Path(intent["memory_root"]) / name) != before:
            off.append(MEMORY_PREFIX + name)
    if intent.get("config") and \
            _sha_file(Path(intent["config_root"]) / CONFIG_FILE) != intent["config"]["before_sha"]:
        off.append(CONFIG_KEY)
    off += [r["dest_rel"] for r in intent.get("relocations", []) if os.path.lexists(root / r["dest_rel"])]
    return off


def rollback(root, run_id, *, plan_digest) -> dict:
    """Whole-file restore from copies, by the ROLLBACK table, gated by the rollback
    preview's digest, which is checked again under the lock. Exit 0 done, 1 refused (a
    foreign edit, or a later act that stands) or incomplete, 2 unknown run, 3 gate refused
    (no or stale digest, or one gone stale before the lock was taken; lock held)."""
    root = Path(root).resolve()
    intent, events = _load_run(root, run_id)
    producer = intent.get("producer", PRODUCER)
    say = _run_say(intent)
    res = {"run_id": run_id, "exit": EXIT_CLEAN, "findings": [], "lines": [],
           "restored": [], "set_aside": []}
    actions = _classify_rollback(root, run_id, intent)
    if not plan_digest or plan_digest != _rollback_digest(run_id, actions):
        res["exit"] = EXIT_GATE
        res["findings"].append("rollback refused: --plan does not match the rollback preview's "
                               "digest (none given, or the tree moved since the preview)")
        res["lines"] += res["findings"]
        return res
    stands = _later_act_stands(root, run_id, intent, events)
    if stands:
        res["exit"] = EXIT_FINDINGS
        res["findings"].append(stands)
        res["lines"] += res["findings"]
        return res
    foreign = [rel for rel, a, _c in actions if a == "foreign"]
    if foreign:
        res["exit"] = EXIT_FINDINGS
        res["findings"] = [f"{say.record(rel)}: changed since the run (a foreign edit); the rollback "
                           f"refuses and changes nothing" for rel in foreign]
        res["lines"] += res["findings"]
        return res
    if any(e["event"] == "rolled-back" for e in events):
        res["lines"].append(f"run {run_id} is already rolled back: nothing to do")
        return res
    try:
        _take_lock(root, run_id, producer)
    except _GateRefused as exc:
        res["exit"] = EXIT_GATE
        res["findings"].append(str(exc))
        res["lines"] += res["findings"]
        return res
    except OSError as exc:
        res["exit"] = EXIT_FINDINGS
        res["findings"].append(f"rollback of run {run_id} stopped before it wrote a record: the "
                               f"lock {CONFIG_DIR}/{LOCK_NAME} could not be taken "
                               f"({say.error(exc, root)})")
        res["lines"] += res["findings"]
        return res
    try:
        # The preview's digest was checked before the lock; another run could have
        # written in between. Classify again under the lock, and act only on that.
        now = _classify_rollback(root, run_id, intent)
        was = {rel: (a, c) for rel, a, c in actions}
        moved = sorted(rel for rel, a, c in now if a == "foreign" or was.get(rel) != (a, c))
        if moved or _rollback_digest(run_id, now) != plan_digest:
            res["exit"] = EXIT_GATE
            res["findings"].append(
                f"rollback refused: the tree moved since the rollback preview "
                f"({', '.join(say.record(r) for r in moved) or 'its planned files'}); preview "
                f"again with --rollback "
                f"{run_id}. Nothing was changed")
            res["lines"] += res["findings"]
            return res
        restored, set_aside = _perform_rollback(root, run_id, intent, now, producer, say)
        res["restored"], res["set_aside"] = restored, set_aside
        off = _at_before_state(root, intent)
        if off:
            res["exit"] = EXIT_FINDINGS
            res["findings"] = [f"{say.record(rel)} does not read its before state after the rollback"
                               for rel in off]
            res["lines"] += res["findings"]
        else:
            _append(root, "rolled-back", run_id, producer, restored=restored, set_aside=set_aside)
            res["lines"].append(f"run {run_id} rolled back: {len(restored)} restored, "
                                f"{len(set_aside)} set aside; every planned file reads its "
                                f"before state")
    except _RollbackStopped as exc:
        res["exit"] = EXIT_FINDINGS
        res["restored"], res["set_aside"] = exc.restored, exc.set_aside
        res["findings"].append(f"rollback of run {run_id} stopped at {say.record(exc.rel)}: {exc.text}. "
                               f"{len(exc.restored)} restored and {len(exc.set_aside)} set aside "
                               f"before it stopped; correct the cause, then --rollback {run_id} "
                               f"again")
        res["lines"] += res["findings"]
    except OSError as exc:
        res["exit"] = EXIT_FINDINGS
        res["findings"].append(f"rollback of run {run_id} stopped: {say.error(exc, root)}; "
                               f"correct the cause, then --rollback {run_id} again")
        res["lines"] += res["findings"]
    finally:
        _release_lock(root, run_id)
    return res


# --------------------------------------------------------------------------- #
# Apply.
# --------------------------------------------------------------------------- #

def _write_classes(plan: Plan) -> list:
    classes = {c.write_class for a in plan.acts for c in a.changes}
    if plan.creates:
        classes.add("create")
    if plan.relocations:
        classes.add("memory-note")
    if plan.config_edits:
        classes.add("tracker-organization")
    return sorted(classes)


def _plan_root_refusal(plan: Plan) -> Optional[str]:
    """The first root the plan's write classes may not use, each class judged on every
    root class it writes to."""
    roots = {OPERATOR_TREE: plan.root, MEMORY_STORE: plan.memory_root, CONFIG_ROOT: plan.config_root}
    for cls in _write_classes(plan):
        roles = WRITE_ROOTS.get(cls, ())
        for role in [r for r in ROOT_LIMBS if r in roles] or (OPERATOR_TREE,):
            if roots[role] is None:
                return f"write class {cls!r} writes to a {role!r} root, and the plan names none: refused"
            others = [r for other, r in roots.items() if other != role] + [plan.workspace_root]
            refusal = validate_root(roots[role], cls, role, others=[r for r in others if r is not None])
            if refusal:
                return refusal
    return None


def apply(plan: Plan, *, plan_digest, redact: bool = False, labels=None) -> dict:
    """Apply an admitted plan whose digest is `plan_digest`, then verify it. Returns
    {run_id, verified, rolled_back, findings, exit, lines}. redact=True: as preview(),
    and the intent records it, so verify() and the rollback print the run the same way."""
    res = {"run_id": None, "verified": False, "rolled_back": False, "findings": [],
           "exit": EXIT_CLEAN, "lines": []}

    def done(code: int, *msgs) -> dict:
        res["exit"] = code
        res["findings"] += [m for m in msgs if m]
        res["lines"] += [m for m in msgs if m]
        return res

    root = Path(plan.root).resolve()
    plan = dataclasses.replace(plan, root=root, **{
        name: Path(getattr(plan, name)).resolve() for name in ("memory_root", "workspace_root", "config_root")
        if getattr(plan, name) is not None})
    say = _Say(redact, _record_labels(plan, labels) if redact else None, plan.memory_root, plan.config_root)
    refusal = _plan_root_refusal(plan)
    if refusal:
        return done(EXIT_USAGE, refusal)
    given = digest(plan)
    admitted = admit(plan)
    if admitted.stops:
        return done(EXIT_FINDINGS, *[say.stop(s) for s in admitted.stops])
    if not plan_digest:
        return done(EXIT_GATE, "apply refused: --apply needs --plan <digest> from a preview")
    if plan_digest != given:
        return done(EXIT_GATE, "apply refused: the plan digest does not match this plan "
                               "(stale or mistyped); preview again")
    if _is_empty(plan):
        res["lines"].append("nothing to change")
        return res

    edits = _edits_by_path(plan)
    creates = {rel: data for rel, data in plan.creates}

    def stopped_by(exc: Exception, why="") -> str:
        return _stopped_by(exc, root, say, {*creates, *edits}, plan.workspace_root, why)

    def tree_moved(names) -> dict:
        names = sorted(set(names))
        ended, orgs = ({}, {}) if say.redact else _ended_files(     # those this plan does not change
            root, [rel for rel in names if rel not in creates and rel not in edits], plan.workspace_root)
        what = f"{len(names)} record(s)" if say.redact else ", ".join(
            [rel for rel in names if rel not in ended]
            + [f"{n} record(s) of {whose}" for n, whose in _counted(ended.values(), orgs)])
        return done(EXIT_GATE, f"apply refused: the tree moved since the plan was made "
                               f"({what}); preview again")

    run_id = _new_run_id()
    res["run_id"] = run_id
    try:
        _take_lock(root, run_id, plan.producer)
    except _GateRefused as exc:
        return done(EXIT_GATE, str(exc))
    except OSError as exc:
        return done(EXIT_FINDINGS, f"run {run_id} stopped before it wrote a record: the lock "
                                   f"{CONFIG_DIR}/{LOCK_NAME} could not be taken "
                                   f"({say.error(exc, root)})")

    intent_written = False
    crashed = False
    try:
        pending = _interrupted(root)
        if pending:
            return done(EXIT_GATE, f"apply refused: run {pending[0]} was interrupted and awaits "
                                   f"--rollback {pending[0]}")
        half = _half_done_stop(plan)            # one may have become half done since admission
        if half:
            return done(EXIT_FINDINGS, *[say.stop(s) for s in half])
        # The populations first: hashing both roots takes the longest, and an edit that lands
        # meanwhile is then seen by the re-hash, not recorded as how the roots were before.
        population, stored = _snapshot(root), _store_population(plan)
        moved = [rel for rel, sha in plan.consulted if _sha_file(root / rel) != sha]
        moved += [rel for rel in creates if os.path.lexists(root / rel)]
        moved += _store_moved(plan) + _config_moved(plan)
        if moved:
            return tree_moved(moved)
        files, consulted = [], dict(plan.consulted)
        for rel in list(creates) + [r for r in edits if r not in creates]:
            before = creates[rel] if rel in creates else _planned_bytes(root / rel, consulted[rel], rel)
            after = _apply_edits(before, edits.get(rel, []))
            files.append({"path": rel, "created": rel in creates,
                          "created_sha": _sha(before) if rel in creates else None,
                          "before_sha": _sha(before), "after_sha": _sha(after),
                          "edits": [[f, o, list(v) if isinstance(v, tuple) else v]
                                    for f, o, v in edits.get(rel, [])],
                          "_after": after})
        _append(root, "intent", run_id, plan.producer, plan_digest=plan_digest,
                files=[{k: v for k, v in f.items() if k != "_after"} for f in files],
                creates=[{"path": rel, "sha": _sha(data)} for rel, data in plan.creates],
                acts=[{"name": a.name, "changes": [[c.path, c.op, c.field,
                                                     list(c.value) if isinstance(c.value, tuple)
                                                     else c.value, c.write_class, c.reason]
                                                    for c in a.changes]} for a in plan.acts],
                population=population, agent_session=bool(os.environ.get("CLAUDECODE")),
                **stored, **_relocation_intent(plan), **_config_intent(plan), **_move_intent(plan),
                **({"redact": True, "labels": say.labels} if say.redact else {}))
        intent_written = True
        intent, _ = _load_run(root, run_id)

        for rel in creates:
            _make_parents(root, rel, run_id, plan.producer)
        for rel, data in plan.creates:
            _write_new(root / rel, data, rel)
            _append(root, "created", run_id, plan.producer, path=rel, sha=_sha(data))
        n = 0

        def step():
            nonlocal n
            n += 1
            if _FAULT["after_files"] is not None and n == _FAULT["after_files"]:
                raise _SimulatedCrash(f"after file {n}")

        for f in files:
            if not f["edits"]:
                continue
            _replace_with_copy(root, f["path"], run_id, f["before_sha"], f["_after"])
            _append(root, "changed", run_id, plan.producer, path=f["path"],
                    after_sha=f["after_sha"])
            step()
        if plan.relocations:
            _move_notes(root, run_id, plan.producer, intent, step)
        if plan.config_edits:
            _write_config(root, run_id, plan.producer, intent, step)

        if callable(_FAULT["before_verify"]):
            _FAULT["before_verify"](root)
        events = _runs(root).get(run_id, [])
        v = _verify_run(root, run_id, intent, events)
        v1, v2, v3, v4 = say.verdicts(v)
        if v["v1"] or v["v3"] or v["v4"]:
            actions = _classify_rollback(root, run_id, intent)
            left = [rel for rel, a, _c in actions if a == "foreign"]
            held = _note_holders(root, run_id, intent, left)
            safe = [a for a in actions if a[1] != "foreign" and a[0] not in held]
            restored, set_aside = _perform_rollback(root, run_id, intent, safe, plan.producer, say)
            holds = "".join(f"; the content of {say.record(note)} is in "
                            + ("no file of this run" if rel is None else
                               f"the copy of {say.record(note)}" if say.redact and rel not in held else
                               say.record(rel)) for note, rel in held.values())
            res["rolled_back"] = not left
            _append(root, "verify-failed", run_id, plan.producer, kept=False,
                    findings=v["v1"] + v["v3"] + v["v4"], restored=restored, set_aside=set_aside, left=left,
                    **({"foreign": v["foreign"]} if v["ended"] else {}))
            msgs = v1 + v3 + v4 + v2 + ([] if say.redact else _where_named(v, _runs(root).get(run_id, [])))
            msgs.append(f"verify failed: the run's own files were put back ({len(restored)} "
                        f"restored, {len(set_aside)} set aside" +
                        (f"; left as found: {', '.join(say.record(r) for r in left)}" if left
                         else "") + holds + ")")
            return done(EXIT_FINDINGS, *msgs)
        if v["v2"]:
            _append(root, "verify-failed", run_id, plan.producer, kept=True, foreign=v["foreign"],
                    findings=v["v2"])
            where = (f"the files this run's verify-failed entry in {CONFIG_DIR}/{JOURNAL_NAME} "
                     f"names" if say.redact or v["ended"] else "the files named")
            return done(EXIT_FINDINGS, *v2,
                        f"verify failed outside the plan: run {run_id} is kept applied; check "
                        f"{where} and --rollback {run_id} if you need to")
        _append(root, "verified", run_id, plan.producer, planned=v["planned"], touched=v["touched"])
        res["verified"] = True
        res["lines"].append(f"run {run_id}: planned {v['planned']} = touched {v['touched']}; "
                            f"no other change")
        return res
    except _TreeMoved as exc:
        return tree_moved([str(exc)])
    except _RunAbort as exc:
        why = exc.unnamed or "a write found the tree other than the plan expected (its text is withheld)"
        return done(EXIT_FINDINGS, f"run {run_id} stopped: {why if say.redact else exc}; roll "
                                   f"it back with --rollback {run_id}")
    except _SimulatedCrash:
        crashed = intent_written
        raise
    except Exception as exc:
        if intent_written:
            crashed = True
            raise RunInterrupted(run_id, stopped_by(exc) + _ways_back(root, run_id, say)) from exc
        if isinstance(exc, OSError) or say.redact:
            why = " (a run reads every file first, so each must be readable)"
            return done(EXIT_FINDINGS, f"run {run_id} stopped: {stopped_by(exc, why)}; no "
                                       f"record was changed. If the next apply reports run "
                                       f"{run_id} as interrupted, --rollback {run_id} clears it")
        raise
    finally:
        if not crashed:
            _release_lock(root, run_id)


# --------------------------------------------------------------------------- #
# CLI.
# --------------------------------------------------------------------------- #

def _records_or_usage(root: Path, records: list) -> list:
    out = []
    for rel in records:
        bad = _rel_refusal(rel)
        if bad:
            raise UsageError(bad)
        if not (root / rel).is_file():
            raise UsageError(f"{rel}: no such record under --root")
        out.append(rel)
    return out


def _workspace_or_usage(root: Path, args) -> Path:
    workspace_root = Path(args.workspace_root).expanduser().resolve()
    if not workspace_root.is_dir() or not _inside(root, workspace_root):
        raise UsageError("--workspace-root is not a folder that holds --root")
    return workspace_root


def _relocation_plan_or_usage(root: Path, args) -> Plan:
    """The memory-note plan the arguments ask for. Both roots are judged before the store
    is read."""
    approvals = []
    for given in args.relocate_note or ():
        note, sep, organization_id = given.rpartition("=")
        if not (sep and note and organization_id):
            raise UsageError("--relocate-note takes NOTE=ORG")
        approvals.append((note, organization_id))
    workspace_root = _workspace_or_usage(root, args)
    memory_root = Path(args.memory_root).expanduser().resolve()
    refusal = validate_root(memory_root, "memory-note", MEMORY_STORE, others=(root, workspace_root))
    if refusal:
        raise UsageError(refusal)
    return build_relocation_plan(root, memory_root, workspace_root, approvals)


def _tracker_plan_or_usage(root: Path, args) -> Plan:
    """The tracker-organization plan the arguments ask for. The config root is judged before
    the operator config is read."""
    config_root = Path(args.config_root).expanduser().resolve()
    refusal = validate_root(config_root, "tracker-organization", CONFIG_ROOT, others=(root,))
    if refusal:
        raise UsageError(refusal)
    organization_id, *tracker_ids = args.set_tracker_organization
    return build_tracker_plan(config_root, root, organization_id, tracker_ids)


def _lifecycle_usage(args) -> Optional[str]:
    """What is wrong with the arguments of a lifecycle verb, or None."""
    if args.memory_root is not None or args.config_root is not None:
        return "--memory-root and --config-root do not go with a lifecycle verb"
    if args.close_organization is not None and args.end_date is None:
        return "--close-organization needs --end-date YYYY-MM-DD"
    if args.end_date is not None and _calendar_date(args.end_date) is None:
        return "--end-date takes a calendar date, YYYY-MM-DD"
    if not args.workspace_root:
        return ("--close-organization, --archive-organization and --reopen-organization need "
                "--workspace-root, which has no default")
    return None


def main(argv=None) -> int:
    """One action per run; --dry-run is the default and excludes --apply:
      --root PATH --set-key ORG RECORD...  [--dry-run | --apply --plan DIGEST]
      --root PATH --clear-key RECORD...    [--dry-run | --apply --plan DIGEST]
      --root PATH --memory-root PATH --workspace-root PATH [--relocate-note NOTE=ORG]...
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --config-root PATH --set-tracker-organization ORG TRACKER_ID...
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --workspace-root PATH --close-organization ORG --end-date DATE
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --workspace-root PATH --archive-organization ORG
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --workspace-root PATH --reopen-organization ORG
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --workspace-root PATH --move-record ORG RECORD [--portfolio ID]
                                           [--dry-run | --apply --plan DIGEST]
      --root PATH --verify RUN_ID
      --root PATH --rollback RUN_ID        [--dry-run | --apply --plan DIGEST]
      --self-test
    RECORD paths are relative to --root. NOTE is a file name in the memory store, and with
    no --relocate-note the preview is the list of notes. TRACKER_ID is the <id> of a
    [trackers.<id>] block in the config root's operator.toml. DATE is the day the
    organization ended, YYYY-MM-DD; closing a closed organization again corrects it. A move
    names the organization the record goes to, and for a project the portfolio it joins; its
    --apply runs both acts, and the same verb finishes a half-done move or puts it back.
    --apply and --rollback RUN_ID --apply are operator acts (see OPERATOR ACTS)."""
    parser = argparse.ArgumentParser(
        prog="migration-harness.py",
        description="Preview, apply, verify and roll back a change to live operations records.")
    parser.add_argument("--root", help="the projects root (no default)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--set-key", nargs="+", metavar="ARG", help="ORG RECORD...")
    action.add_argument("--clear-key", nargs="+", metavar="RECORD")
    action.add_argument("--relocate-note", action="append", metavar="NOTE=ORG",
                        help="move one memory note to ORG's home (repeat per note)")
    action.add_argument("--set-tracker-organization", nargs="+", metavar="ARG",
                        help="ORG TRACKER_ID...: add the organization key to trackers that have none")
    action.add_argument("--close-organization", metavar="ORG",
                        help="record that ORG ended on --end-date")
    action.add_argument("--archive-organization", metavar="ORG", help="archive a closed ORG for good")
    action.add_argument("--reopen-organization", metavar="ORG", help="make a closed ORG active again")
    action.add_argument("--move-record", nargs=2, metavar=("ORG", "RECORD"),
                        help="move RECORD, and what belongs to it, to ORG")
    action.add_argument("--verify", metavar="RUN_ID")
    action.add_argument("--rollback", metavar="RUN_ID")
    action.add_argument("--self-test", action="store_true")
    parser.add_argument("--memory-root", help="the auto-memory store (no default)")
    parser.add_argument("--workspace-root", help="the workspace that holds --root (no default)")
    parser.add_argument("--config-root", help="the folder that holds operator.toml (no default)")
    parser.add_argument("--end-date", metavar="DATE", help="with --close-organization (no default)")
    parser.add_argument("--portfolio", metavar="ID",
                        help="with --move-record: the portfolio of ORG that a project joins")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--plan", metavar="DIGEST")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_CLEAN if exc.code in (0, None) else EXIT_USAGE

    if args.self_test:
        return _self_test()

    def usage(msg: str) -> int:
        print(f"migration-harness: {msg}", file=sys.stderr)
        return EXIT_USAGE

    keyed = args.set_key or args.clear_key or args.verify or args.rollback
    lifecycle = [(organization_id, state) for organization_id, state in (
        (args.close_organization, "closed"), (args.archive_organization, "archived"),
        (args.reopen_organization, "active")) if organization_id is not None]
    moves = args.move_record is not None
    notes = not moves and (args.memory_root or args.relocate_note or (args.workspace_root and not lifecycle))
    trackers = args.set_tracker_organization
    if args.end_date is not None and args.close_organization is None:
        return usage("--end-date goes only with --close-organization")
    wrong = _lifecycle_usage(args) if lifecycle else None
    if wrong:
        return usage(wrong)
    if args.portfolio is not None and not moves:
        return usage("--portfolio goes only with --move-record")
    if moves and args.memory_root is not None:
        return usage("--memory-root does not go with --move-record")
    if moves and not args.workspace_root:
        return usage("--move-record needs --workspace-root, which has no default")
    if args.config_root is not None and not trackers:
        return usage("--config-root goes only with --set-tracker-organization (--verify and "
                     "--rollback read it from the run)")
    if trackers and not args.config_root:
        return usage("--set-tracker-organization needs --config-root, which has no default")
    if trackers and len(trackers) < 2:
        return usage("--set-tracker-organization takes ORG and one or more TRACKER_IDs")
    if not (keyed or notes or trackers or lifecycle or moves):
        return usage("one of --set-key, --clear-key, --memory-root with --workspace-root, "
                     "--set-tracker-organization with --config-root, --move-record with "
                     "--workspace-root, --close-organization, "
                     "--archive-organization or --reopen-organization with --workspace-root, "
                     "--verify, --rollback or --self-test is required")
    if (keyed or trackers) and notes:
        return usage("--memory-root and --workspace-root go only with --relocate-note or on their "
                     "own (--verify and --rollback read them from the run)")
    if notes and not (args.memory_root and args.workspace_root):
        return usage("--memory-root and --workspace-root are required together and have no default")
    if not args.root:
        return usage("--root is required and has no default")
    if args.plan is not None and not args.apply:
        return usage("--plan is given only with --apply")
    if args.plan is not None and not _DIGEST_RE.match(args.plan):
        return usage("--plan takes the 64-hex digest a preview printed")
    if args.verify and (args.apply or args.dry_run):
        return usage("--verify takes no --apply or --dry-run")
    if args.set_key is not None and len(args.set_key) < 2:
        return usage("--set-key takes ORG and one or more RECORD paths")
    root = Path(args.root).expanduser()
    if not root.is_dir():
        return usage(f"--root {args.root} is not a folder")
    root = root.resolve()

    try:
        if args.verify or args.rollback:
            refusal = validate_root(root, "owner-key")
            if refusal:
                return usage(refusal)
            say, intent = _Say(), {}
            try:
                intent = _load_run(root, args.verify or args.rollback)[0]
                say = _run_say(intent)
                if args.verify:
                    res = verify(root, args.verify)
                    print("\n".join(res["lines"]))
                    return res["exit"]
                print(rollback_preview(root, args.rollback))
                if not args.apply:
                    return EXIT_CLEAN
                if not args.plan:
                    print("rollback refused: --apply needs --plan <digest> from the rollback preview")
                    return EXIT_GATE
                res = rollback(root, args.rollback, plan_digest=args.plan)
                print("\n".join(res["lines"]))
                return res["exit"]
            except Exception as exc:
                # A read the OS refuses: a planned record, a copy or the journal, read by
                # verify or by the rollback's classification before any lock is taken.
                # The rollback's restores and set-asides report their own errors from
                # inside rollback(), under its lock, and release it. Any other error
                # raises as before, except on a redacted run, which prints its class.
                if isinstance(exc, UsageError) or not (isinstance(exc, OSError) or say.redact):
                    raise
                act, run_id = ("verify", args.verify) if args.verify else ("rollback", args.rollback)
                changes = {f["path"] for f in _intent_files(intent)}
                print(f"{act} of run {run_id} stopped: "
                      f"{_stopped_by(exc, root, say, changes, _run_workspace(intent))}. Correct the "
                      f"cause, then --{act} {run_id} again.", file=sys.stderr)
                return EXIT_FINDINGS

        refusal = validate_root(root, "owner-key")
        if refusal:
            return usage(refusal)
        if notes:
            plan = admit(_relocation_plan_or_usage(root, args))
        elif trackers:
            plan = admit(_tracker_plan_or_usage(root, args))
        elif lifecycle:
            organization_id, state = lifecycle[0]
            plan = admit(build_lifecycle_plan(root, organization_id, state, end_date=args.end_date,
                                              workspace_root=_workspace_or_usage(root, args)))
        elif moves:
            organization_id, record = args.move_record
            if _rel_refusal(record):
                return usage(_rel_refusal(record))
            plan = admit(build_move_plan(root, record, organization_id, portfolio=args.portfolio,
                                         workspace_root=_workspace_or_usage(root, args)))
        else:
            if args.set_key is not None:
                organization_id, records, clear = args.set_key[0], args.set_key[1:], False
            else:
                organization_id, records, clear = None, args.clear_key, True
            records = _records_or_usage(root, records)
            plan = admit(build_key_plan(root, organization_id, records, clear=clear))
        refusal = _plan_root_refusal(plan)
        if refusal:
            return usage(refusal)
        print(preview(plan))
        if plan.stops:
            return EXIT_FINDINGS
        if not args.apply:
            return EXIT_CLEAN
        if not args.plan:
            print("apply refused: --apply needs --plan <digest> from a preview")
            return EXIT_GATE
        res = apply(plan, plan_digest=args.plan)
        print("\n".join(res["lines"]))
        if plan.move is not None and res["exit"] in (EXIT_CLEAN, EXIT_FINDINGS):
            code, lines = _after_move(plan, res)
            print("\n".join(lines), end="\n" if lines else "")
            return code
        return res["exit"]
    except UsageError as exc:
        return usage(str(exc))
    except RunInterrupted as exc:
        print(f"run {exc.run_id} was interrupted: {exc}. The lock is left in place: confirm no "
              f"run is in progress, delete {CONFIG_DIR}/{LOCK_NAME}, then --rollback "
              f"{exc.run_id}.", file=sys.stderr)
        return EXIT_FINDINGS


# --------------------------------------------------------------------------- #
# Self-test (function-level arms; the CLI is driven end to end by
# tests/test_migration_harness.py).
# --------------------------------------------------------------------------- #

_ORG = ("---\nentity_type: Organization\norganization_id: {oid}\nlifecycle_state: {state}\n"
        "relationship: {rel}\nprotection:\n- kind: name\n  value: {name}\n  confidence: high\n"
        "{extra}---\n# {name}\n")

_SELFTEST_TREE = {
    "_config/org-a.md": _ORG.format(oid="org-a", state="active", rel="employer",
                                    name="Organization A", extra="supersedes: org-a-old\n"),
    "_config/org-a-old.md": _ORG.format(oid="org-a-old", state="closed", rel="employer",
                                        name="Organization A former", extra=""),
    "_config/org-b.md": _ORG.format(oid="org-b", state="active", rel="client",
                                    name="Example Client", extra=""),
    "_config/port-a.md": "---\nentity_type: Portfolio\nportfolio_id: port-a\nlifecycle_state: active\n---\n",
    "proj-one/PROJECT.md": "---\nid: proj-one\nportfolio_id: port-a\nowner_org_id: org-a-old\n---\n# One\n",
    "proj-two/PROJECT.md": "---\nid: proj-two\nportfolio_id: port-a\n---\n# Two\n",
    "proj-one/01-Governance/raid.md": "---\nentity_type: RAID Item\nproject_id: proj-one\n---\n",
    "_pmo/people/person-a.md": "---\nentity_type: Person\nperson_id: person-a\n---\n# A\n",
    "_pmo/people/person-b.md": "---\nentity_type: Person\nperson_id: person-b\n---\n# B\n",
    "_pmo/people/person-c.md": "---\nentity_type: Person\nperson_id: person-c\n---\n# C\n",
    "_pmo/systems/sys-a.md": "---\nentity_type: System\nsystem_id: sys-a\n---\n",
    "_pmo/terms.md": "---\ntitle: Terms\n---\n# Terms\n",
    "_pmo/initiatives/init-open.md": ("---\nentity_type: Strategic Initiative\n"
                                      "lifecycle_state: active\nsponsor: person-a\n---\n"),
    "_pmo/initiatives/init-done.md": ("---\nentity_type: Strategic Initiative\n"
                                      "lifecycle_state: completed\nsponsor: person-a\n---\n"),
}


def _st_tree(base: Path, files=None) -> Path:
    root = base / "projects"
    (root / CONFIG_DIR).mkdir(parents=True)
    for rel, text in (_SELFTEST_TREE if files is None else files).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    return root.resolve()


def _st_memory(base: Path) -> tuple:
    """(root, store, workspace): two organizations with a home each, and a memory store
    with one organization note and one that stays."""
    ws = base / "ws"
    root = _st_tree(ws, {
        f"_config/{oid}.md": _ORG.format(oid=oid, state="active", rel="client", name=name,
                                         extra=f"owned_paths:\n- projects/{oid}-home\n")
        for oid, name in (("org-a", "Organization A"), ("org-b", "Example Client"))})
    store = base / "mem"
    store.mkdir()
    for name, text in (("org-note.md", "Organization A closes its year in June.\n"),
                       ("k5-note.md", "Lead every brief with the decision.\n"),
                       (MEMORY_INDEX, "# Memory\n- [Org](org-note.md) - year end\n"
                                      "- [Briefs](k5-note.md) - lead with the decision\n")):
        (store / name).write_bytes(text.encode("utf-8"))
    return root, store.resolve(), ws.resolve()


@contextlib.contextmanager
def _st_home(folder: Path):
    """HOME set to `folder`, which the memory-store limb reads."""
    was = os.environ.get("HOME")
    os.environ["HOME"] = str(folder)
    try:
        yield
    finally:
        if was is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = was


def _st_person(pid: str, extra: str = "") -> bytes:
    return f"---\nentity_type: Person\nperson_id: {pid}\n{extra}---\n# {pid}\n".encode("utf-8")


def _st_org(oid: str, extra: str = "", et: str = ORG_TYPE) -> bytes:
    return (f"---\nentity_type: {et}\norganization_id: {oid}\nlifecycle_state: active\n"
            f"relationship: self\nprotection: []\n{extra}---\n").encode("utf-8")


def _st_config(base: Path) -> Path:
    """A config root whose operator.toml has two trackers with no organization key."""
    folder = base / "config-root"
    folder.mkdir()
    (folder / CONFIG_FILE).write_bytes(
        b'[trackers.one]\nplatform = "github"\nidentifier = "example/one"\n# a comment\n\n'
        b'[trackers.two]\nplatform = "github"\nidentifier = "example/two"\n')
    return folder.resolve()


def _st_reset_faults() -> None:
    _FAULT["after_files"] = None
    _FAULT["before_replace"] = False
    _FAULT["before_verify"] = None
    _FAULT["between_acts"] = None


def _st_apply(plan: Plan) -> dict:
    plan = admit(plan)
    return apply(plan, plan_digest=digest(plan))


def _self_test() -> int:
    results = []

    def arm(name):
        def wrap(fn):
            with tempfile.TemporaryDirectory(prefix="migration-harness-selftest-") as tmp:
                _st_reset_faults()
                try:
                    problems = fn(Path(tmp))
                except Exception as exc:     # a crash in an arm is that arm's failure
                    problems = [f"raised {type(exc).__name__}: {exc}"]
                finally:
                    _st_reset_faults()
            results.append((name, problems))
            return fn
        return wrap

    def expect(problems, cond, msg):
        if not cond:
            problems.append(msg)

    # ---- D-11 function arms --------------------------------------------- #

    @arm("writer-cases")
    def _(tmp):
        p = []
        lf = b"---\na: 1\n---\nbody\n"
        expect(p, _write_block(lf, KEY, "set", "org-a") == b"---\na: 1\nowner_org_id: org-a\n---\nbody\n",
               "set on an absent key (LF)")
        crlf = b"---\r\na: 1\r\n---\r\nbody\r\n"
        out = _write_block(crlf, KEY, "set", "org-a")
        expect(p, out == b"---\r\na: 1\r\nowner_org_id: org-a\r\n---\r\nbody\r\n", "set keeps CRLF")
        expect(p, _write_block(b"---\nowner_org_id: x\nb: 2\n---\n", KEY, "set", "org-a")
               == b"---\nowner_org_id: org-a\nb: 2\n---\n", "replace a scalar in place")
        block = b"---\nprotection:\n- kind: name\n  value: A\nb: 2\n---\n"
        expect(p, _write_block(block, "protection", "set", ("  - kind: domain", "    value: a.example"))
               == b"---\nprotection:\n  - kind: domain\n    value: a.example\nb: 2\n---\n",
               "a column-0 list under its key is part of the block")
        expect(p, _write_block(b"---\na: 1\nowner_org_id: org-a\n---\n", KEY, "clear", None)
               == b"---\na: 1\n---\n", "clear a key")
        expect(p, _write_block(b"# Terms\n", KEY, "set", NEUTRAL)
               == b"---\nowner_org_id: neutral\n---\n# Terms\n", "a page with no frontmatter gains one")
        for label, data, field, op, value in (
                ("duplicate key", b"---\nowner_org_id: a\nowner_org_id: b\n---\n", KEY, "set", "org-a"),
                ("unclosed block", b"---\na: 1\nbody\n", KEY, "set", "org-a"),
                ("'#' in a value", b"---\na: 1\n---\n", KEY, "set", "org-a # note"),
                ("clear of an absent key", b"---\na: 1\n---\n", KEY, "clear", None),
                ("padded value", b"---\na: 1\n---\n", KEY, "set", " org-a")):
            try:
                _write_block(data, field, op, value)
                p.append(f"{label} was not refused")
            except WriterRefusal:
                pass
        expect(p, _planned_delta(lf, [(KEY, "set", "org-a")]) == 1, "planned delta of one set")
        expect(p, _planned_delta(b"# x\n", [(KEY, "set", NEUTRAL)]) == 3, "planned delta of a new block")
        return p

    @arm("atomic-fault-before-replace")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_pmo/people/person-a.md"
        before = (root / rel).read_bytes()
        plan = admit(build_key_plan(root, "org-a", [rel]))
        _FAULT["before_replace"] = True
        try:
            apply(plan, plan_digest=digest(plan))
            p.append("the injected fault did not fire")
        except _SimulatedCrash:
            pass
        _FAULT["before_replace"] = False
        expect(p, (root / rel).read_bytes() == before, "the file changed although replace never ran")
        temps = [n for n in os.listdir(root / "_pmo/people") if n.startswith(TEMP_PREFIX)]
        expect(p, not temps, f"temp files left behind: {temps}")
        expect(p, _lock_path(root).exists(), "a crashed run must leave its lock")
        pending = _interrupted(root)
        expect(p, len(pending) == 1, f"interrupted runs: {pending}")
        if pending:
            _lock_path(root).unlink()
            preview_text = rollback_preview(root, pending[0])
            dig = preview_text.rsplit("plan digest: ", 1)[-1].strip()
            res = rollback(root, pending[0], plan_digest=dig)
            expect(p, res["exit"] == 0 and not res["restored"], f"rollback of an unwritten run: {res}")
            expect(p, not _interrupted(root), "the gate did not clear after rollback")
        return p

    @arm("digest-stability")
    def _(tmp):
        p = []
        root = _st_tree(tmp / "one")
        twin = _st_tree(tmp / "two")
        recs = ["_pmo/people/person-a.md", "_pmo/terms.md"]
        d1 = digest(admit(build_key_plan(root, "org-a", recs[:1])))
        d2 = digest(admit(build_key_plan(root, "org-a", recs[:1])))
        d3 = digest(admit(build_key_plan(twin, "org-a", recs[:1])))
        expect(p, d1 == d2, "two builds of one plan differ")
        expect(p, d1 == d3, "the same tree at another root gives another digest")
        (root / recs[0]).write_bytes((root / recs[0]).read_bytes() + b"more\n")
        expect(p, digest(admit(build_key_plan(root, "org-a", recs[:1]))) != d1,
               "a consulted file changed but the digest did not")
        expect(p, _DIGEST_RE.match(d1) is not None, "the digest is not 64 hex")
        return p

    @arm("authority-table")
    def _(tmp):
        p = []
        root = _st_tree(tmp)

        def stops(changes, producer="test-producer.py", creates=()):
            view = _View(root)
            for c in changes:
                view.consult(c.path)
            return admit(Plan(root, producer, (Act("t", tuple(changes)),), (),
                              view.consulted_tuple(), tuple(creates))).stops

        ok_person = Change("_pmo/people/person-a.md", "set", KEY, "org-a", "owner-key", "t")
        expect(p, not stops([ok_person]), "control: an unkeyed Person keyed to org-a is admitted")
        expect(p, not stops([Change("_pmo/terms.md", "set", KEY, NEUTRAL, "owner-key", "t")]),
               "control: neutral on a shared page is admitted")
        refused = {
            "neutral on an entity": Change("_pmo/people/person-a.md", "set", KEY, NEUTRAL, "owner-key", "t"),
            "unknown organization": Change("_pmo/people/person-a.md", "set", KEY, "org-z", "owner-key", "t"),
            "a 01-08 file": Change("proj-one/01-Governance/raid.md", "set", KEY, "org-a", "owner-key", "t"),
            "a move": Change("proj-one/PROJECT.md", "set", KEY, "org-b", "owner-key", "t"),
            "a locked org field": Change("_config/org-b.md", "set", "start_date", "2026-12-02", "org-field", "t"),
            "an org field on a non-Organization": Change("_pmo/people/person-a.md", "set",
                                                         "relationship", "self", "org-field", "t"),
            "an unlisted org field": Change("_config/org-b.md", "set", "notes", "x", "org-field", "t"),
            "anchor": Change("_pmo/people/person-a.md", "set", KEY, "org-a", "anchor", "t"),
            "an unknown class": Change("_pmo/people/person-a.md", "set", KEY, "org-a", "rename", "t"),
            "owner-key on another field": Change("_pmo/people/person-a.md", "set", "title", "x", "owner-key", "t"),
        }
        for label, change in refused.items():
            expect(p, stops([change]), f"{label} was admitted")
        expect(p, not stops([Change("_config/org-b.md", "set", "end_date", "2026-12-02", "org-field", "t")],
                            producer=PRODUCER),
               "control: a harness-owned org field is refused")
        half = Change("_pmo/initiatives/init-open.md", "clear", SPONSOR, None, "initiative-sponsor", "t")
        other = Change("_pmo/initiatives/init-open.md", "set", SPONSOR_EXTERNAL, "Example Client sponsor",
                       "initiative-sponsor", "t")
        expect(p, not stops([half, other]), "control: the two-half CW-9 act is admitted")
        expect(p, stops([half]), "one CW-9 half alone was admitted")
        expect(p, stops([dataclasses.replace(half, path="_pmo/initiatives/init-done.md"),
                         dataclasses.replace(other, path="_pmo/initiatives/init-done.md")]),
               "CW-9 on a completed initiative was admitted")
        one_org = _st_tree(tmp / "single", {k: v for k, v in _SELFTEST_TREE.items()
                                            if k not in ("_config/org-b.md",)})
        view = _View(one_org)
        view.consult(half.path)
        single = admit(Plan(one_org, "t.py", (Act("t", (half, other)),), (), view.consulted_tuple()))
        expect(p, single.stops, "CW-9 with one organization was admitted")
        return p

    @arm("move-acts")
    def _(tmp):
        p = []
        keyed = {rel: text.replace("\n---\n", "\nowner_org_id: org-a\n---\n", 1) for rel, text in _SELFTEST_TREE.items()
                 if rel in ("_config/port-a.md", "_pmo/systems/sys-a.md", "_pmo/terms.md")}
        tree = {**_SELFTEST_TREE, **keyed,
                "proj-one/PROJECT.md": "---\nid: proj-one\nportfolio_id: port-a\n---\n# One\n",
                "_config/port-b.md": "---\nentity_type: Portfolio\nportfolio_id: port-b\nlifecycle_state: active\n"
                                     "owner_org_id: org-b\n---\n",
                "_pmo/vendors/ven-a.md": "---\nentity_type: Vendor\nvendor_id: ven-a\nowner_org_id: org-a\n---\n"}
        for n, (kind, rel, portfolio) in enumerate((
                ("Project", "proj-one/PROJECT.md", "port-b"), ("Portfolio", "_config/port-a.md", None),
                ("System", "_pmo/systems/sys-a.md", None), ("Vendor", "_pmo/vendors/ven-a.md", None),
                ("shared-page", "_pmo/terms.md", None))):
            root = _st_tree(tmp / str(n), tree)
            before = read_frontmatter(root / rel)[0]

            def act(organization_id):
                return admit(build_move_plan(root, rel, organization_id, workspace_root=root.parent,
                                             portfolio=portfolio if organization_id == "org-b" else None))

            plan = act("org-b")
            expect(p, not plan.stops and plan.move.kind == kind and plan.move.act == "deregister",
                   f"control: a move of a {kind} is refused: {plan.stops}")
            tampered = dataclasses.replace(plan, move=dataclasses.replace(plan.move, was=()))
            expect(p, admit(tampered).stops, f"{kind}: a move whose descriptor was changed is admitted")
            if plan.stops or apply(plan, plan_digest=digest(plan))["exit"]:
                p.append(f"{kind}: the first act did not apply")
                continue
            opened = open_move(root)
            expect(p, opened and opened.can_finish and opened.can_put_back,
                   f"{kind}: the move does not read as half done")
            expect(p, admit(build_key_plan(root, "org-b", ["_pmo/people/person-a.md"])).stops,
                   f"{kind}: another plan was admitted while the move was half done")
            second, back = act("org-b"), act("org-a")
            expect(p, not second.stops and second.move.act == "register", f"{kind}: no second act: {second.stops}")
            expect(p, not back.stops and back.move.act == "return", f"{kind}: no put-back: {back.stops}")
            res = apply(back, plan_digest=digest(back))
            expect(p, res["exit"] == 0 and read_frontmatter(root / rel)[0] == before and open_move(root) is None,
                   f"{kind}: the put-back did not restore the record: {res['lines']}")
        return p

    @arm("chain-head")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        cp = _composer()
        heads = cp.organization_heads(cp.discover_organization_records(root))
        for oid in ("org-a", "org-a-old", "org-b"):
            expect(p, chain_head(root, oid) == heads[oid], f"chain_head({oid}) disagrees with the composer")
        expect(p, chain_head(root, "org-a-old") == "org-a", "org-a-old does not resolve to org-a")
        expect(p, chain_head(root, "org-z") is None, "an unknown organization has a head")
        fixture = Path(__file__).resolve().parent / "tests" / "fixtures" / \
            "portfolio-composer-two-organization"
        fixture_heads = cp.organization_heads(cp.discover_organization_records(fixture))
        expect(p, len(fixture_heads) == 2, f"the two-organization fixture reads {sorted(fixture_heads)}")
        for oid, head in sorted(fixture_heads.items()):
            expect(p, chain_head(fixture, oid) == head,
                   f"chain_head({oid}) disagrees with the composer on the two-organization fixture")
        rel_form = dict(_SELFTEST_TREE)
        rel_form["_config/org-a.md"] = _ORG.format(
            oid="org-a", state="active", rel="employer", name="Organization A",
            extra="relationships:\n  - type: SUPERSEDES\n    target: org-a-old\n")
        root2 = _st_tree(tmp / "rel", rel_form)
        heads2 = cp.organization_heads(cp.discover_organization_records(root2))
        expect(p, chain_head(root2, "org-a-old") == heads2["org-a-old"] == "org-a",
               "the relationships carrier does not resolve through the composer")
        fork = dict(_SELFTEST_TREE)
        fork["_config/org-b.md"] = _ORG.format(oid="org-b", state="active", rel="client",
                                               name="Example Client", extra="supersedes: org-a-old\n")
        root3 = _st_tree(tmp / "fork", fork)
        try:
            chain_head(root3, "org-a")
            p.append("a supersession fork was not a stop")
        except HarnessStop:
            pass
        plan = build_key_plan(root3, "org-a", ["_pmo/people/person-a.md"])
        expect(p, plan.stops and not plan.acts, "a composer error did not become a plan stop")
        return p

    @arm("journal-order")
    def _(tmp):
        p = []
        root = _st_tree(tmp, {k: v for k, v in _SELFTEST_TREE.items() if not k.startswith("_pmo/")})
        person = "_pmo/people/person-new.md"
        plan = Plan(root, CREATE_PRODUCER,
                    (Act("key", (Change(person, "set", KEY, "org-c", "owner-key", "t"),)),), (), (),
                    (("_config/org-c.md", _st_org("org-c")), (person, _st_person("person-new"))))
        res = _st_apply(plan)
        expect(p, res["exit"] == 0, f"apply: {res['lines']}")
        events = [e for e in _read_journal(root) if e["run_id"] == res["run_id"]]
        kinds = [e["event"] for e in events]
        expect(p, kinds == ["intent", "dir-created", "dir-created", "created", "created", "changed",
                            "verified"], f"journal order {kinds}")
        expect(p, all(e["writer"] == WRITER and e["producer"] == CREATE_PRODUCER for e in events),
               "an event lacks the writer or producer")
        return p

    @arm("copy-names")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_pmo/people/person-a.md"
        run_id = _new_run_id()
        for path in (_copy_path(root, rel, run_id), _set_aside_path(root, rel, run_id)):
            expect(p, not is_corpus_path(path, root), f"{path.name} is a corpus path")
            expect(p, not path.name.endswith(".md"), f"{path.name} ends in .md")
            expect(p, _excluded(path.name), f"{path.name} is in the population")
        expect(p, _excluded(".DS_Store") and _excluded("._x.md") and _excluded(LOCK_NAME)
               and _excluded(JOURNAL_NAME) and not _excluded("x.md"), "population exclusions")
        return p

    @arm("load-by-path")
    def _(tmp):
        p = []
        name = "_migration_harness_selftest_load"
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve())
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
            c = mod.Change("a.md", "set", KEY, "org-a", "owner-key", "t")
            plan = mod.Plan(tmp, "x.py", (mod.Act("a", (c,)),), (), ())
            expect(p, mod.API_VERSION == 1 and plan.creates == (), "API_VERSION or Plan.creates default")
            expect(p, callable(mod.validate_root) and callable(mod.eligible)
                   and callable(mod.in_platform_repository), "an API function is missing")
        finally:
            sys.modules.pop(name, None)
        return p

    # ---- A3 arms --------------------------------------------------------- #

    def create_stops(tmp, creates, producer=CREATE_PRODUCER):
        root = _st_tree(tmp, {})
        return admit(Plan(root, producer, (), (), (), tuple(creates))).stops

    @arm("create-refused-triple")
    def _(tmp):
        p = []
        good = ("_config/org-c.md", _st_org("org-c"))
        expect(p, not create_stops(tmp / "c", [good]), "control: the Organization create is refused")
        expect(p, create_stops(tmp / "a", [good], producer="other-tool.py"),
               "a create by another producer was admitted")
        expect(p, create_stops(tmp / "b", [("_config/orgs/org-c.md", _st_org("org-c"))]),
               "a create outside the two patterns was admitted")
        return p

    @arm("create-refused-type")
    def _(tmp):
        p = []
        expect(p, create_stops(tmp / "a", [("_config/org-a.md", _st_org("org-a", et="Organisation"))]),
               "entity_type Organisation was admitted")
        expect(p, not create_stops(tmp / "b", [("_config/org-a.md", _st_org("org-a"))]),
               "control: entity_type Organization was refused")
        return p

    @arm("create-refused-stem")
    def _(tmp):
        p = []
        expect(p, create_stops(tmp / "a", [("_config/org-b.md", _st_org("org-a"))]),
               "an id that is not the stem was admitted")
        expect(p, not create_stops(tmp / "b", [("_config/org-b.md", _st_org("org-b"))]),
               "control: the stem equal to the id was refused")
        return p

    for field_name, arm_name in ((KEY, "create-refused-owner-key"), (SPONSOR, "create-refused-sponsor"),
                                 (SPONSOR_EXTERNAL, "create-refused-sponsor-external")):
        @arm(arm_name)
        def _(tmp, field_name=field_name):
            p = []
            rel = "_pmo/people/person-x.md"
            expect(p, create_stops(tmp / "a", [(rel, _st_person("person-x", f"{field_name}: org-a\n"))]),
                   f"a create carrying {field_name} was admitted")
            expect(p, not create_stops(tmp / "b", [(rel, _st_person("person-x"))]),
                   "control: the same body without it was refused")
            return p

    @arm("org-field-v-org-08")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_config/org-a.md"
        view = _View(root)
        view.consult(rel)

        def plan_for(value):
            return admit(Plan(root, PRODUCER, (Act("t", (Change(rel, "set", "protection", value,
                                                                 "org-field", "t"),)),), (),
                              view.consulted_tuple()))

        expect(p, plan_for("[]").stops, "protection [] on an employer Organization was admitted")
        expect(p, not plan_for(("- kind: name", "  value: Organization A", "  confidence: high")).stops,
               "control: one protection entry was refused")
        return p

    _ENDED = "end_date: 2026-01-31\n"

    def org_stops(folder, state, *changes, producer=PRODUCER, extra=_ENDED):
        """The stops of one act on one Organization record in `state`, which carries an
        end date unless `extra` says otherwise. `changes`: (op, field, value)."""
        rel = "_config/org-b.md"
        root = _st_tree(folder, {rel: _ORG.format(oid="org-b", state=state, rel="client",
                                                  name="Example Client", extra=extra)})
        view = _View(root)
        view.consult(rel)
        return admit(Plan(root, producer, (Act("t", tuple(
            Change(rel, op, field, value, "org-field", "t") for op, field, value in changes)),),
            (), view.consulted_tuple())).stops

    @arm("org-field-transitions")
    def _(tmp):
        p = []
        allowed = {("active", "closed"), ("closed", "archived"), ("closed", "active")}
        states = ("active", "closed", "archived")
        for pair in [(before, after) for before in states for after in states]:
            got = org_stops(tmp / "-".join(pair), pair[0], ("set", "lifecycle_state", pair[1]))
            if pair in allowed:
                expect(p, not got, f"{pair} was refused: {got}")
                continue
            why = ("; archived is terminal" if pair[0] == "archived" else
                   "; close it first" if pair[1] == "archived" else "")
            expect(p, got == (f"_config/org-b.md: lifecycle_state {pair[0]} → {pair[1]} is not a "
                              f"transition (lifecycle protocol § 3.9){why}: refused",),
                   f"{pair} answered {got}")
        cleared = org_stops(tmp / "clear", "closed", ("clear", "lifecycle_state", None))
        expect(p, cleared == ("_config/org-b.md: lifecycle_state cannot be cleared: refused",),
               f"a cleared state answered {cleared}")
        for name, present, planned, shown in (("planned", "active", "Closed", "Closed"),
                                              ("present", "dormant", "active", "dormant")):
            got = org_stops(tmp / name, present, ("set", "lifecycle_state", planned))
            expect(p, got == (f"_config/org-b.md: lifecycle_state {shown!r} is not active, closed or "
                              f"archived (V-ORG-10): refused",), f"{present} → {planned} answered {got}")
        expect(p, not org_stops(tmp / "case", "Closed", ("set", "lifecycle_state", "archived")),
               "control: a present state in another letter case is not read as every reader reads it")
        return p

    @arm("org-field-sets-by-state")
    def _(tmp):
        p = []
        locked = {"active": (), "closed": ("relationship",),
                  "archived": ("organization_name", "relationship", "end_date", "owned_paths", "policy")}
        values = {"organization_name": "Sample Renamed", "relationship": "self", "end_date": "2026-02-28",
                  "owned_paths": ("- projects/org-b-home",), "policy": "kept",
                  "protection": ("- kind: name", "  value: Example Client", "  confidence: high")}
        expect(p, set(values) == set(ORG_FIELDS_HARNESS) - {"lifecycle_state"}, "a harness field has no case")
        for state, fields in locked.items():
            for field, value in values.items():
                got = org_stops(tmp / f"{state}-{field}", state, ("set", field, value))
                want = ((f"_config/org-b.md: {field} is locked once an organization is {state} "
                         f"(§ 6.20): refused",) if field in fields else ())
                expect(p, got == want, f"{field} while {state} answered {got}")
        return p

    @arm("org-field-producers")
    def _(tmp):
        p = []
        entry = ("- kind: name", "  value: Example Client", "  confidence: high")
        for name, producer, change, refused in (
                ("own", PRODUCER, ("set", "organization_name", "Sample Renamed"), False),
                ("add", CREATE_PRODUCER, ("set", "protection", entry), False),
                ("add-other", CREATE_PRODUCER, ("set", "organization_name", "Sample Renamed"), True),
                ("other", "other-tool.py", ("set", "protection", entry), True)):
            got = org_stops(tmp / name, "active", change, producer=producer)
            want = ((f"_config/org-b.md: {producer} may not write {change[1]} (§ 6.20): refused",)
                    if refused else ())
            expect(p, got == want, f"{producer} writing {change[1]} answered {got}")
        return p

    @arm("effects-digest")
    def _(tmp):
        p = []
        plan = Plan(Path("/x"), PRODUCER, (Act("t", (Change("_config/org-b.md", "set", "policy", "p",
                                                            "org-field", "t"),)),), (),
                    (("_config/org-b.md", "0" * 64),))
        # The digest this plan had before a plan could carry effects.
        expect(p, digest(plan) == "d408ffc7da59d856f927cf89704da1a0de865501fb0895eba39c452056bd1ead",
               "a plan with no effects has another digest than it had before the field")
        one, two = (dataclasses.replace(plan, effects=(("runs", text),)) for text in ("one", "two"))
        expect(p, len({digest(plan), digest(one), digest(two)}) == 3, "the digest does not cover the effects")
        expect(p, "effect (runs): one" in preview(one).splitlines(), "an effect is not printed")
        expect(p, "effect (runs): 1 (text withheld)" in preview(one, redact=True).splitlines()
               and "): one" not in preview(one, redact=True), "a redacted preview prints an effect's text")
        expect(p, not one.stops, "an effect stops a plan")
        return p

    _RA, _RC = "_config/organization-a.md", "_config/example-client.md"
    _RWHY = "list entries move into protection"
    _RSECRET = ("organization-a", "example-client", "Organization A", "sample-domain.example")

    def _redact_case(base, second):
        """Organization A (employer) and Example Client, and an admitted plan setting a
        protection block on the first (its first entry kept, so V1 passes) and `second`,
        a (field, value), on the other."""
        root = _st_tree(base, {
            _RA: _ORG.format(oid="organization-a", state="active", rel="employer",
                             name="Organization A", extra=""),
            _RC: _ORG.format(oid="example-client", state="active", rel="client",
                             name="Example Client", extra="")})
        view = _View(root)
        view.consult(_RA)
        view.consult(_RC)
        block = ("- kind: name", "  value: Organization A", "  confidence: high",
                 "- kind: domain", "  value: sample-domain.example", "  confidence: fuzzy")
        return root, admit(Plan(root, PRODUCER, (Act("move list entries into protection", (
            Change(_RA, "set", "protection", block, "org-field", _RWHY),
            Change(_RC, "set", *second, "org-field", _RWHY))),), (), view.consulted_tuple()))

    @arm("preview-redact")
    def _(tmp):
        p = []
        _root, plan = _redact_case(tmp, ("protection", "[]"))
        plain, red = preview(plan), preview(plan, redact=True)
        named = preview(plan, redact=True, labels={_RA: "organization 2"})
        secret = _RSECRET + ("_config/",)
        expect(p, len(plan.stops) == 1, f"the fixture must carry one stop: {plan.stops}")
        expect(p, all(s in plain for s in secret), "control: the plain preview lacks one")
        expect(p, not [s for s in secret if s in red + named],
               f"the redacted preview carries {[s for s in secret if s in red + named]}")
        for line in (f"  record 1  set protection: 6 line(s) withheld  [org-field] {_RWHY}",
                     f"  record 2  set protection: (value withheld)  [org-field] {_RWHY}",
                     "STOP: record 2: refused (its text is withheld)"):
            expect(p, line in red, f"the redacted preview lacks {line!r}")
        expect(p, "  organization 2  set protection: 6 line(s) withheld" in named
               and "  record 1  set protection: (value withheld)" in named,
               "a caller label is not used, or the default numbering skips it")
        last = plain.splitlines()[-1]
        expect(p, last.startswith("plan digest: ") and red.splitlines()[-1] == last
               == named.splitlines()[-1], "the digest line differs between the forms")
        expect(p, preview(plan, redact=False) == plain, "redact=False is not the default output")
        return p

    @arm("run-redact")
    def _(tmp):
        import contextlib
        import io
        p = []

        def raising(exc):
            def raise_(*_args):
                raise exc
            return raise_

        def misplaced(data, field, op, value):
            lines = _lines(data)
            close = _fence(lines)
            lines[close + 1:close + 1] = _set_lines(field, value, _eol(lines))
            return b"".join(lines)

        def swapped(swap, fn):
            saved = {k: globals()[k] for k in swap}
            globals().update(swap)
            try:
                return fn()
            finally:
                globals().update(saved)

        def every_line(redact):
            """What a run prints: a clean run, a later edit, a rollback the OS stops, a
            foreign file, a misplaced write, a stopped write, an interrupted run, and a
            --verify and a pre-intent error that are not the OS's, each naming a record."""
            kw = {"redact": True, "labels": {_RA: "organization 1"}} if redact else {}
            out, codes = [], []

            def go(name, swap=(), plant=None, fault=None):
                root, plan = _redact_case(tmp / f"{redact}-{name}",
                                          ("organization_name", "Sample Renamed"))
                if plant:
                    plant(root)
                _FAULT["before_verify"] = fault
                try:
                    res = swapped(dict(swap), lambda: apply(plan, plan_digest=digest(plan), **kw))
                except RunInterrupted as exc:
                    out.append(f"interrupted: {exc}")
                    codes.append("interrupted")
                    _lock_path(root).unlink()
                    return root, exc.run_id
                except ValueError as exc:       # a plain run raises a pre-intent error
                    out.append(str(exc))
                    codes.append("raised")
                    return root, None
                finally:
                    _FAULT["before_verify"] = None
                out.extend(res["lines"])
                codes.append(res["exit"])
                return root, res["run_id"]

            def back(root, rid, swap=()):
                text = rollback_preview(root, rid)
                res = swapped(dict(swap), lambda: rollback(
                    root, rid, plan_digest=text.rsplit("plan digest: ", 1)[-1].strip()))
                out.extend([text] + res["lines"])
                codes.append(res["exit"])

            def cli(root, rid):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    try:
                        codes.append(swapped({"verify": raising(ValueError(f"{_RA} is odd"))},
                                             lambda: main(["--root", str(root), "--verify", rid])))
                    except ValueError as exc:
                        print(exc)
                        codes.append("raised")
                out.append(buf.getvalue())

            def unreadable(r):
                raise ValueError(f"{r / _RA} could not be read")

            root, rid = go("clean")
            intent = _load_run(root, rid)[0]
            out.extend(verify(root, rid)["lines"])
            kept = (root / _RA).read_bytes()
            (root / _RA).write_bytes(kept + b"a later edit\n")
            out.extend(verify(root, rid)["lines"])
            back(root, rid)
            (root / _RA).write_bytes(kept)
            back(root, rid, {"_restore_from_copy": raising(PermissionError(
                13, "Permission denied", str(root / _RA), None, str(_copy_path(root, _RA, rid))))})
            back(root, rid)
            cli(root, rid)
            go("foreign", fault=lambda r: (r / "_config/organization-b.md").write_bytes(b"x\n"))
            go("v1", {"_write_block": misplaced})
            rid = "20260101T000000Z-abcdef"
            back(*go("abort", {"_new_run_id": lambda: rid},
                     lambda r: _copy_path(r, _RA, rid).write_bytes(b"planted\n")))
            back(*go("interrupted", fault=unreadable))
            go("pre", {"_snapshot": raising(ValueError(f"{_RA} could not be read"))})
            return "\n".join(out), codes, intent

        plain, plain_codes, plain_intent = every_line(False)
        red, red_codes, red_intent = every_line(True)
        expect(p, plain_codes == [0, 1, 1, 0, "raised", 1, 1, 1, 0, "interrupted", 0, "raised"]
               and red_codes == [0, 1, 1, 0, 1, 1, 1, 1, 0, "interrupted", 0, 1],
               f"exit codes: plain {plain_codes}, redacted {red_codes}")
        shown = ("organization-a", "example-client", "organization-b", "Sample Renamed")
        expect(p, all(s in plain for s in shown), "control: the plain lines lack one")
        secret = shown + _RSECRET + ("Example Client",)
        expect(p, not [s for s in secret if s in red],
               f"the redacted lines carry {[s for s in secret if s in red]}")
        for line in ("  organization 1  restore from its copy", "  record 1  restore from its copy",
                     "organization 1: changed since the run (a foreign edit)",
                     "stopped at organization 1: Permission denied: organization 1 -> a file "
                     "(name withheld).", "V1: organization 1: ", "V1: record 1: ",
                     "V2: a file (name withheld) appeared outside the plan",
                     "(its text is withheld); roll it back", "interrupted: ValueError (its text is withheld)",
                     "stopped: ValueError (its text is withheld). Correct the cause",
                     "stopped: ValueError (its text is withheld); no record was changed"):
            expect(p, line in red, f"the redacted lines lack {line!r}")
        expect(p, _Say(True).error(OSError(13, "organization-a", "x"), tmp)
               == "Permission denied: a file (name withheld)", "an OS error's own text prints")
        expect(p, "redact" not in plain_intent and "labels" not in plain_intent,
               "a plain run records a redaction in its intent")
        expect(p, red_intent.get("redact") is True
               and red_intent.get("labels") == {_RA: "organization 1", _RC: "record 1"},
               f"the redacted intent records {red_intent.get('redact')!r}, {red_intent.get('labels')!r}")
        return p

    @arm("rollback-after-partial")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        recs = ["_pmo/people/person-a.md", "_pmo/people/person-b.md", "_pmo/people/person-c.md"]
        before = {r: (root / r).read_bytes() for r in recs}
        plan = admit(build_key_plan(root, "org-a", recs))
        _FAULT["after_files"] = 1
        try:
            apply(plan, plan_digest=digest(plan))
            p.append("the injected fault did not fire")
        except _SimulatedCrash:
            pass
        _FAULT["after_files"] = None
        written = [r for r in recs if (root / r).read_bytes() != before[r]]
        expect(p, len(written) == 1, f"files written before the fault: {written}")
        pending = _interrupted(root)
        expect(p, len(pending) == 1, "the interrupted run is not pending")
        retry = admit(build_key_plan(root, "org-a", recs[1:]))
        _lock_path(root).unlink()
        refused = apply(retry, plan_digest=digest(retry))
        expect(p, refused["exit"] == EXIT_GATE, f"an apply over an interrupted run: {refused['exit']}")
        if pending:
            text = rollback_preview(root, pending[0])
            res = rollback(root, pending[0], plan_digest=text.rsplit("plan digest: ", 1)[-1].strip())
            expect(p, res["exit"] == 0 and res["restored"] == written,
                   f"rollback restored {res['restored']}, expected {written}")
            expect(p, all((root / r).read_bytes() == before[r] for r in recs), "a file is not at its before-sha")
            kinds = [e["event"] for e in _read_journal(root) if e["run_id"] == pending[0]]
            expect(p, kinds[-1] == "rolled-back", f"terminal event {kinds[-1:]}")
        again = admit(build_key_plan(root, "org-a", recs))
        res = apply(again, plan_digest=digest(again))
        expect(p, res["exit"] == 0 and res["verified"], f"control: an uninterrupted run: {res['lines']}")
        return p

    @arm("apply-rehash-under-lock")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_pmo/people/person-a.md"
        plan = admit(build_key_plan(root, "org-a", [rel]))
        dig = digest(plan)
        (root / rel).write_bytes((root / rel).read_bytes() + b"edited after the plan\n")
        snap = _walk(root)
        res = apply(plan, plan_digest=dig)
        expect(p, res["exit"] == EXIT_GATE, f"a stale consulted sha: exit {res['exit']}")
        expect(p, _walk(root) == snap and not _read_journal(root), "something was written")
        expect(p, not _lock_path(root).exists(), "the lock was left")
        fresh = admit(build_key_plan(root, "org-a", [rel]))
        expect(p, apply(fresh, plan_digest=digest(fresh))["exit"] == 0, "control: a fresh plan")
        return p

    @arm("v1-reader-roundtrip")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_pmo/people/person-a.md"
        before = (root / rel).read_bytes()
        real = globals()["_write_block"]

        def misplaced(data, field, op, value):
            if op != "set":
                return real(data, field, op, value)
            lines = _lines(data)
            close = _fence(lines)
            lines[close + 1:close + 1] = _set_lines(field, value, _eol(lines))
            return b"".join(lines)

        globals()["_write_block"] = misplaced
        try:
            res = _st_apply(build_key_plan(root, "org-a", [rel]))
        finally:
            globals()["_write_block"] = real
        expect(p, res["exit"] == EXIT_FINDINGS, f"a misplaced key passed V1: {res['lines']}")
        expect(p, any("reader returns" in m for m in res["findings"]), "V1 did not name the reader round-trip")
        expect(p, (root / rel).read_bytes() == before, "the run's own file was not put back")
        res = _st_apply(build_key_plan(root, "org-a", [rel]))
        expect(p, res["exit"] == 0, f"control: the real writer: {res['lines']}")
        return p

    @arm("v2-foreign-kept-applied")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        rel = "_pmo/people/person-a.md"
        _FAULT["before_verify"] = lambda r: (r / "_pmo/systems/sys-a.md").write_bytes(b"foreign\n")
        plan = admit(build_key_plan(root, "org-a", [rel]))
        res = apply(plan, plan_digest=digest(plan))
        _FAULT["before_verify"] = None
        expect(p, res["exit"] == EXIT_FINDINGS, f"exit {res['exit']}")
        expect(p, any("_pmo/systems/sys-a.md" in m for m in res["findings"]), "the foreign path is not named")
        events = [e for e in _read_journal(root) if e["run_id"] == res["run_id"]]
        last = events[-1] if events else {}
        expect(p, last.get("event") == "verify-failed" and last.get("kept") is True,
               f"terminal event {last.get('event')} kept={last.get('kept')}")
        files = {f["path"]: f for f in events[0]["files"]} if events else {}
        expect(p, rel in files and _sha_file(root / rel) == files[rel]["after_sha"],
               "the planned file did not keep its after-sha")
        other = "_pmo/people/person-b.md"
        res = _st_apply(build_key_plan(root, "org-a", [other]))
        expect(p, res["exit"] == 0, f"control: nothing foreign: {res['lines']}")
        return p

    @arm("root-class")
    def _(tmp):
        p = []
        root = _st_tree(tmp)
        expect(p, validate_root(root, "rename") is not None, "an unknown class has a root class")
        expect(p, in_platform_repository(Path(__file__)), "this checkout is not the platform repository")
        expect(p, not in_platform_repository(root), "a temp root reads as inside the repository")
        here = Path(__file__).resolve().parent
        inside = validate_root(here, "owner-key") or ""
        expect(p, "platform repository" in inside,
               f"a root inside this checkout was not refused by the repository limb ({inside!r})")
        no_config = validate_root(tmp, "owner-key") or ""
        expect(p, f"no {CONFIG_DIR}/" in no_config,
               f"a root with no {CONFIG_DIR}/ was not refused by the config limb ({no_config!r})")
        for cls in ("owner-key", "org-field", "initiative-sponsor", "create", "anchor"):
            expect(p, validate_root(root, cls) is None, f"control: {cls} refused a temp operator root")
        return p

    @arm("memory-store-limb")
    def _(tmp):
        p = []
        root, store, ws = _st_memory(tmp)

        def refusal(path, others=(root, ws)):
            return validate_root(path, "memory-note", MEMORY_STORE, others=others) or ""

        with _st_home(tmp):
            expect(p, refusal(store) == "", f"control: a valid store was refused ({refusal(store)!r})")
            expect(p, "platform repository" in refusal(Path(__file__).resolve().parent),
                   "a store inside this checkout was not refused by the repository test")
            expect(p, "beneath your home" in refusal(tmp), "the home folder itself was admitted")
            (tmp / "empty").mkdir()
            expect(p, f"no {MEMORY_INDEX}" in refusal(tmp / "empty"), "a folder with no index was admitted")
            (tmp / "empty" / MEMORY_INDEX).symlink_to(store / MEMORY_INDEX)
            expect(p, f"no {MEMORY_INDEX}" in refusal(tmp / "empty"), "a linked index was admitted")
            for name, want in ((CONFIG_DIR, "projects root"), ("operator.toml", "operator config"),
                               ("platform-config.toml", "operator config")):
                other = tmp / f"with-{name}"
                (other / name).mkdir(parents=True)
                (other / MEMORY_INDEX).write_text("# Memory\n")
                expect(p, want in refusal(other), f"a store that holds {name} was not refused by its own test")
            for name, others in (("equal", (store,)), ("inside", (store.parent,)),
                                 ("holding", (store / "sub",))):
                expect(p, "separate folders" in refusal(store, others), f"a store {name} another root was admitted")
        with _st_home(tmp / "ws"):
            expect(p, "beneath your home" in refusal(store), "a store outside the home folder was admitted")
        expect(p, "does not write to" in (validate_root(store, "owner-key", MEMORY_STORE) or ""),
               "owner-key was admitted on a memory store")
        return p

    @arm("limbs-mutually-exclusive")
    def _(tmp):
        p = []
        root, store, ws = _st_memory(tmp)
        with _st_home(tmp):
            expect(p, validate_root(store, "memory-note") is not None, "the operator-tree limb admits a store")
            (root / MEMORY_INDEX).write_text("# Memory\n")
            expect(p, validate_root(root, "memory-note", MEMORY_STORE) is not None,
                   "the memory-store limb admits a projects root")
            expect(p, validate_root(root, "memory-note") is None and
                   validate_root(store, "memory-note", MEMORY_STORE, others=(root, ws)) is None,
                   "control: each limb refused its own root")
        return p

    @arm("config-root-limb")
    def _(tmp):
        p = []
        root, store, ws = _st_memory(tmp)
        folder = _st_config(tmp)

        def refusal(path, others=(root,)):
            return validate_root(path, "tracker-organization", CONFIG_ROOT, others=others) or ""

        expect(p, refusal(folder) == "", f"control: a valid config root was refused ({refusal(folder)!r})")
        expect(p, "platform repository" in refusal(Path(__file__).resolve().parent),
               "a folder inside this checkout was not refused by the repository test")
        (tmp / "empty").mkdir()
        expect(p, f"no {CONFIG_FILE}" in refusal(tmp / "empty"), "a folder with no operator config was admitted")
        (tmp / "empty" / CONFIG_FILE).symlink_to(folder / CONFIG_FILE)
        expect(p, f"no {CONFIG_FILE}" in refusal(tmp / "empty"), "a linked operator config was admitted")
        for name, want in ((MEMORY_INDEX, "memory store"), (CONFIG_DIR, "projects root")):
            other = tmp / f"with-{name}"
            (other / name).mkdir(parents=True)
            (other / CONFIG_FILE).write_text("")
            expect(p, want in refusal(other), f"a config root that holds {name} was not refused by its own test")
        for name, others in (("equal", (folder,)), ("inside", (folder.parent,)), ("holding", (folder / "sub",))):
            expect(p, "separate folders" in refusal(folder, others), f"a config root {name} --root was admitted")
        with _st_home(tmp):
            expect(p, validate_root(folder, "memory-note", MEMORY_STORE, others=(root, ws)) is not None,
                   "the memory-store limb admits a config root")
            (folder / MEMORY_INDEX).write_text("# Memory\n")
            expect(p, "operator config" in (validate_root(folder, "memory-note", MEMORY_STORE, others=(root, ws)) or ""),
                   "the memory-store limb's operator-config test does not hold")
        expect(p, validate_root(folder, "owner-key") is not None, "the operator-tree limb admits a config root")
        for path, name in ((store, "memory store"), (root, "projects root")):
            expect(p, refusal(path, ()) != "", f"the config-root limb admits a {name}")
        expect(p, "does not write to" in (validate_root(folder, "owner-key", CONFIG_ROOT) or ""),
               "owner-key was admitted on a config root")
        return p

    @arm("tracker-organization-authority")
    def _(tmp):
        p = []
        root, _store, _ws = _st_memory(tmp)
        folder = _st_config(tmp)
        plan = build_tracker_plan(folder, root, "org-a", ["one", "two"])
        expect(p, admit(plan).stops == (), f"control: the plan stops: {admit(plan).stops}")
        change = Change("_config/org-a.md", "set", "organization", "org-a", "tracker-organization", "")
        act = Act("x", (change,))
        edit = plan.config_edits[0]
        for name, bad, want in (
                ("a plain Change", Plan(root, PRODUCER, (act,), (), ()), "never as a Change"),
                ("another producer", dataclasses.replace(plan, producer="other.py"), "is not " + PRODUCER),
                ("a Change beside the edit", dataclasses.replace(plan, acts=(act,)), "carries no Change"),
                ("no config root", dataclasses.replace(plan, config_root=None), "names no config root"),
                ("another line", dataclasses.replace(plan, config_edits=(
                    dataclasses.replace(edit, after_line=edit.after_line - 1),)), "preview again"),
                ("another value", dataclasses.replace(plan, config_edits=(
                    dataclasses.replace(edit, organization_id='org-a"\nx = "y'),)), "is not an organization id"),
                ("one tracker twice", dataclasses.replace(plan, config_edits=(edit, edit)), "edited twice")):
            stops = admit(bad).stops
            expect(p, any(want in s for s in stops), f"{name} was not refused by its own test: {stops}")
        return p

    @arm("tracker-organization-v1")
    def _(tmp):
        p = []
        real = globals()["_with_tracker_keys"]

        def next_block(data, edits):
            return real(data, [dataclasses.replace(e, after_line=e.after_line + 3) for e in edits])

        def comment_lost(data, edits):
            return real(data, edits).replace(b"# a comment\n", b"# a commenT\n")

        def foreign(folder):
            with open(folder / CONFIG_FILE, "ab") as fh:
                fh.write(b"# a later edit\n")

        for name, writer, plant, verdict, undone in (
                ("control", None, None, None, False),
                ("key in the next block", next_block, None, "V1: config:operator.toml", True),
                ("a comment changed", comment_lost, None, "differs from its copy", True),
                ("a foreign edit", None, foreign, "differs from its copy", False)):
            (tmp / name).mkdir()
            root, _store, _ws = _st_memory(tmp / name)
            folder = _st_config(tmp / name)
            before = (folder / CONFIG_FILE).read_bytes()
            globals()["_with_tracker_keys"] = writer or real
            if plant:
                _FAULT["before_verify"] = lambda _r, plant=plant, folder=folder: plant(folder)
            try:
                res = _st_apply(build_tracker_plan(folder, root, "org-a", ["one"]))
            finally:
                globals()["_with_tracker_keys"] = real
                _st_reset_faults()
            now = (folder / CONFIG_FILE).read_bytes()
            if verdict is None:
                expect(p, res["exit"] == 0 and now != before, f"{name}: exit {res['exit']}, {res['findings']}")
                continue
            expect(p, res["exit"] == EXIT_FINDINGS and any(verdict in f for f in res["findings"]),
                   f"{name}: exit {res['exit']}, {res['findings']}")
            expect(p, res["rolled_back"] is undone and (now == before) is undone,
                   f"{name}: rolled back is {res['rolled_back']}, back to its bytes is {now == before}")
        return p

    @arm("index-line-drop")
    def _(tmp):
        p = []
        index = (b"# Memory\r\n- [A](a.md) - one\r\n- [B](<./b.md#top>) - two\n"
                 b"- [A again](./a.md)\n- [Site](https://example.com/a.md)\n- a.md in prose\n")
        lines, shared = _index_lines(index, "a.md", {"a"})
        expect(p, (lines, shared) == ((2, 4), ()), f"a.md lines {lines}, shared {shared}")
        expect(p, _index_lines(index, "b.md", {"b"}) == ((3,), ()), "a target in <>, ./ or with a #fragment is missed")
        kept = index.replace(b"- [A](a.md) - one\r\n", b"").replace(b"- [A again](./a.md)\n", b"")
        expect(p, _without_lines(index, lines) == kept, "dropping the lines changed another byte")
        for line in (b"- [A](a.md) and [B](b.md)\n", b"- [A](a.md), see [[b-note]]\n"):
            expect(p, _index_lines(line, "a.md", {"a"})[1] == (1,), f"a shared line passes: {line!r}")
        expect(p, _index_lines(b"- [A](a.md), also [[a]]\n", "a.md", {"a"}) == ((1,), ()),
               "control: a line that links only its own note reads as shared")
        return p

    @arm("relocation-crash-order")
    def _(tmp):
        p = []
        moves = (("org-note.md", "org-a"), ("k5-note.md", "org-b"))
        with _st_home(tmp):
            for n in range(1, 6):       # two destinations, MEMORY.md, two notes renamed out
                (tmp / str(n)).mkdir()
                root, store, ws = _st_memory(tmp / str(n))
                before = {f.name: f.read_bytes() for f in store.iterdir()}
                _FAULT["after_files"] = n
                try:
                    _st_apply(build_relocation_plan(root, store, ws, moves))
                    expect(p, False, f"write {n}: no crash")
                except _SimulatedCrash:
                    pass
                _st_reset_faults()
                held = {f.read_bytes() for base in (root, store) for f in base.rglob("*") if f.is_file()}
                expect(p, all(body in held for body in before.values()), f"write {n}: a note's content is nowhere")
                run_id = _interrupted(root)[0]
                _lock_path(root).unlink()
                res = rollback(root, run_id, plan_digest=rollback_preview(root, run_id)[-64:])
                expect(p, res["exit"] == EXIT_CLEAN, f"write {n}: rollback exit {res['exit']} {res['findings']}")
                expect(p, {f.name: f.read_bytes() for f in store.iterdir() if f.name in before} == before,
                       f"write {n}: the store does not read its before state")
                expect(p, not [f for f in root.rglob("*.md") if FACTS_DIR in f.parts],
                       f"write {n}: a destination is still in place")
        return p

    @arm("relocation-v1-v4-restore")
    def _(tmp):
        p = []

        def index_edited(root, store):
            (store / MEMORY_INDEX).write_text("# Rewritten\n")

        def destination_edited(root, store):
            (root / "org-a-home" / FACTS_DIR / "org-note.md").write_text("Edited.\n")

        def home_shared(root, _store):
            rec = root / "_config/org-b.md"
            rec.write_text(rec.read_text().replace("- projects/org-b-home", "- projects/org-a-home"))

        with _st_home(tmp):
            for name, plant, verdict, undone in (
                    ("index", index_edited, "V1: memory:MEMORY.md", False),
                    ("destination", destination_edited, "V1: org-a-home/", False),
                    ("ownership", home_shared, "V4: org-a-home/", True)):
                (tmp / name).mkdir()
                root, store, ws = _st_memory(tmp / name)
                _FAULT["before_verify"] = lambda r, plant=plant, store=store: plant(r, store)
                res = _st_apply(build_relocation_plan(root, store, ws, (("org-note.md", "org-a"),)))
                _st_reset_faults()
                expect(p, res["exit"] == EXIT_FINDINGS and any(f.startswith(verdict) for f in res["findings"]),
                       f"{name}: exit {res['exit']}, {res['findings']}")
                expect(p, res["rolled_back"] is undone, f"{name}: rolled back is {res['rolled_back']}")
                expect(p, (store / "org-note.md").is_file(), f"{name}: the note is not back in the store")
        return p

    @arm("relocation-source-edited-mid-run")
    def _(tmp):
        p = []
        root, store, ws = _st_memory(tmp)
        with _st_home(tmp):
            plan = admit(build_relocation_plan(root, store, ws, (("org-note.md", "org-a"),)))
            real = globals()["_relocation_intent"]

            def then_edited(plan_):
                out = real(plan_)
                (store / "org-note.md").write_text("Edited under the run.\n")
                return out

            globals()["_relocation_intent"] = then_edited
            try:
                res = apply(plan, plan_digest=digest(plan))
            finally:
                globals()["_relocation_intent"] = real
            expect(p, res["exit"] == EXIT_FINDINGS and "changed under the run" in " ".join(res["findings"]),
                   f"exit {res['exit']}, {res['findings']}")
            expect(p, not (root / "org-a-home").exists(), "bytes the plan did not bind were written")
            expect(p, (store / "org-note.md").read_text() == "Edited under the run.\n", "the later edit was lost")
        return p

    @arm("relocation-digest-binds-approvals")
    def _(tmp):
        p = []
        root, store, ws = _st_memory(tmp)

        def plan(*approvals):
            return admit(build_relocation_plan(root, store, ws, approvals))

        none, one, other = plan(), plan(("org-note.md", "org-a")), plan(("org-note.md", "org-b"))
        expect(p, not (none.stops or one.stops or other.stops), f"stops {none.stops + one.stops + other.stops}")
        expect(p, len({digest(none), digest(one), digest(other)}) == 3, "the digest does not bind the approvals")
        expect(p, digest(plan(("org-note.md", "org-a"))) == digest(one), "control: one plan has two digests")
        (store / "k5-note.md").write_text("Edited.\n")
        expect(p, digest(plan(("org-note.md", "org-a"))) != digest(one), "the digest does not bind the notes listed")
        forged = dataclasses.replace(one, relocations=tuple(
            dataclasses.replace(r, dest_rel="org-b-home/organization-facts/org-note.md") for r in one.relocations))
        expect(p, any("not the one" in s for s in admit(forged).stops), "admit() took a destination it did not derive")
        as_change = Plan(root, PRODUCER, (Act("x", (Change("_config/org-a.md", "set", "title", "x",
                                                           "memory-note", "x"),)),), (),
                         (("_config/org-a.md", _sha_file(root / "_config/org-a.md")),))
        expect(p, any("never as a Change" in s for s in admit(as_change).stops), "a memory-note Change was admitted")
        return p

    failed = 0
    for name, problems in results:
        if problems:
            failed += 1
            print(f"FAIL {name}: " + "; ".join(problems))
        else:
            print(f"PASS {name}")
    print(f"migration-harness self-test: {len(results) - failed}/{len(results)} arms pass")
    return EXIT_FINDINGS if failed else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
