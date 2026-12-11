#!/usr/bin/env bash
# append-pipeline-event.sh — Pipeline event log writer
# Appends one row to the operator-instance pipeline event log at
# <OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md
# (canonical default: ${CLAUDE_WORKSPACE_ROOT}/pmo-instance/evals/results/),
# per the schema at release/references/standards/pipeline-event-log-schema.md.
#
# Per the pipeline-event spec (Stage 5).
#
# Usage:
#   ./append-pipeline-event.sh \
#       --version version-binding-lifecycle \   # milestone slug — NEVER a version
#       --stage 5 \
#       --event-type decision \
#       --event-subtype scope-lock \
#       --actor operator \
#       --subject milestone:#N \
#       --reversibility EXPENSIVE \
#       --outcome resolved \
#       --payload 'verdict:approved; cross-d-scan:clean'
#
# Flags:
#   --dry-run     : validate + print row without appending
#   --self-test   : exercise the append path against a PRIVATE TEMP COPY of the
#                   log; the live log is never opened for write. Exit 0 on
#                   success. (It used to append to the live log and revert by
#                   truncation — see #6116.)
#   --help        : print usage
#
# Cutover: events captured strictly AFTER the cutover merge SHA. Writers are
# expected to honor the cutover; this script does not gate by version.
#
# Exit codes: 0 = success, 1 = validation failure, 2 = I/O failure

set -euo pipefail

# Pin PATH to system tools per bypass-mode-readiness.md
export PATH="/usr/bin:/bin"

# ─── Path resolution ─────────────────────────────────────────────────────────
#
# Repo root is TWO levels up from this script (release/tools/) — NOT three. The
# prior `../../..` walked above the repo and, from a worktree at
# .claude/worktrees/<name>/release/tools/, mis-anchored entirely (the extinct-path
# log-writer bug).
#
# The event log is OPERATOR-INSTANCE content (gitignored, not in the repo tree):
# it lives at <OPERATOR_INSTANCE_EVALS_RESULTS_PATH>/pipeline-event-log.md per the
# schema doc + core/standards/depersonalization-spec.md §4.
#
# The path is NOT resolved here. core/deploy/lib-instance-path.sh's
# pmo_evals_results_path() is the single resolution site for it, and this writer
# calls it — as does query-pipeline-event.sh, the reader. Resolving it inline
# (which this file used to do) is what let a reader drift from its writer: the
# resolver's rung-3 base was two steps where this block's was four, so deploy.sh
# Check 19 and the decision-emission gate read a directory this writer never wrote
# to on any instance setting $WORKSPACE_ROOT or the claude_workspace_root key. One
# site cannot disagree with itself. See that function's header for the full ladder.

SCRIPT_DIR="$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/../.." && pwd )"
SCHEMA_FILE="$REPO_ROOT/release/references/standards/pipeline-event-log-schema.md"

# Fail-closed on an absent resolver — the shape used by produce-learnings-register.sh,
# the shipped precedent for a release/tools/ script sourcing this cross-module lib.
# The empty positional is load-bearing: a sourced file inherits the caller's "$@",
# so sourcing while $1 is still `--self-test` would run the LIBRARY's self-test and
# exit. Fail-OPEN was considered and rejected: a silent fallback would restore the
# duplicate resolution this change exists to remove, and hide it.
INSTANCE_LIB="$REPO_ROOT/core/deploy/lib-instance-path.sh"
[[ -r "$INSTANCE_LIB" ]] || { echo "ERROR: instance-path resolver missing at $INSTANCE_LIB" >&2; exit 2; }
# shellcheck source=/dev/null
source "$INSTANCE_LIB" ""

# Captured, then checked, with this checkout named as --repo: a refusal stops the
# writer (exit 2, its I/O-failure code) rather than composing a root-anchored log path.
EVALS_RESULTS_PATH="$(pmo_evals_results_path --repo "$REPO_ROOT")" \
  || { echo "ERROR: event-log directory unresolvable — core/deploy/lib-instance-path.sh refused member event-log" >&2; exit 2; }

LOG_FILE="$EVALS_RESULTS_PATH/pipeline-event-log.md"
WRITE_LOG="$EVALS_RESULTS_PATH/pipeline-event-log-write.log"

# ─── Enum definitions (parsed from pipeline-event-log-schema.md § 3) ─────────
#
# The event-type enum and per-type literal subtypes are read DATA-DRIVEN from the
# schema's § 3 table (the source of truth) so the validator cannot drift out of
# sync with the doc. Only backtick-wrapped tokens OUTSIDE parentheses are
# extracted: a parenthetical span of a cell is prose, so neither its words (which
# may contain "/" — e.g. ALIGNED/DIVERGED/MISALIGNED) nor a backticked citation
# inside it can leak into the enum. Falls back to a static mirror if the schema is
# unreadable (e.g. invoked outside the repo tree). The `iteration` subtypes are a
# PREFIX pattern (`dt-eng-pass-N` / `qa-dt-pass-N`), not literal enum members, so
# they remain a hardcoded prefix list — validated by starts-with, below.

# Parse the schema § 3 table → "type|subtype subtype …" lines on stdout.
# Each data row: | `type` | description | `s1` / `s2` / … |
# We extract col-1's backtick token as the type and col-3's backtick tokens
# outside every parenthetical span as the literal subtypes. The `iteration`
# row's subtypes are ignored here (prefix-validated separately).
#
# Optional $1: the schema file to parse (default $SCHEMA_FILE) — the seam
# --self-test uses to parse a seeded private copy.
parse_schema_enum() {
  local _schema="${1:-$SCHEMA_FILE}"
  [[ -r "$_schema" ]] || return 1
  # Field map with FS="|" on a leading-pipe row "| col1 | col2 | col3 |":
  #   $1="" (before leading pipe)  $2=col1 (type)  $3=col2 (description)
  #   $4=col3 (subtypes)  $5="" (after trailing pipe)
  # Taking col-3 ($4) ONLY means a backtick token in the description ($3) — e.g.
  # a doc link — cannot leak into the subtype list.
  awk -F'|' '
    # Bound the scan to the "## 3." section ONLY, so other tables in the doc
    # (the §11 mode table, the §11.3 field-rationale table, etc.) cannot leak
    # bogus event types into the enum.
    /^## 3\./        { in_s3 = 1; next }
    in_s3 && /^## /  { in_s3 = 0 }
    # Table rows whose col-1 is a backtick-quoted token. Token char class allows
    # "." so subtypes like `phase-0.5-row` are captured whole.
    in_s3 && $2 ~ /^ *`[a-z0-9.-]+` *$/ {
      t = $2; sub(/^ *`/, "", t); sub(/` *$/, "", t)   # type from col-1
      rest = $4                                          # subtypes from col-3 ONLY
      # A parenthetical span of the cell is PROSE, never enum data: remove every
      # balanced "( ... )" before extracting, so a backticked citation inside one
      # cannot register as a subtype. Three properties are load-bearing:
      #  - LOOP TO A FIXED POINT. One pass removes only innermost spans, which
      #    leaves the outer span of a nested pair, and any token in it, in place.
      #  - REPLACE WITH A SPACE, never the empty string, or the text on either
      #    side of a span fuses into a token the cell does not contain.
      #  - LEAVE AN UNBALANCED PARENTHESIS ALONE. Cutting to end-of-cell would drop
      #    the live subtypes after it and reject valid events at emit time; left in
      #    place the worst case is an extra token, which --self-test reports.
      # check-event-record-integrity.sh carries the same rule in its own
      # parse_schema_enum: change both or neither. The label-table loop in
      # parse_schema_labels, below, still reads every backticked token of its
      # col-3, parentheses included: narrowing it too is a recorded deferral.
      while (gsub(/\([^()]*\)/, " ", rest) > 0) { }
      subs = ""
      while (match(rest, /`[a-z0-9.-]+`/)) {
        tok = substr(rest, RSTART+1, RLENGTH-2)
        subs = (subs == "" ? tok : subs " " tok)
        rest = substr(rest, RSTART+RLENGTH)
      }
      print t "|" subs
    }
  ' "$_schema"
}

# Build the enum from the schema (or static fallback). bash 3.2 (the macOS system
# bash this corpus pins to via PATH=/usr/bin:/bin) has NO associative arrays, so
# the map is held as two plain strings:
#   EVENT_TYPES   — space-separated list of valid event types
#   SUBTYPES_LINES — one "type<TAB>subtype subtype …" line per type (looked up by
#                    validate_subtype via a tab-anchored grep)
# `iteration` carries a line with an EMPTY subtype field: it contributes TYPE
# membership only. Its subtypes stay PREFIX-validated (`dt-eng-pass-N` /
# `qa-dt-pass-N`) by validate_subtype's short-circuit, which fires BEFORE the
# table lookup — so the empty field is never read.

# Static fallback (used only when the schema file is unreadable, e.g. invoked
# outside the repo tree). Its membership is asserted against § 3 BIDIRECTIONALLY
# by --self-test, so a one-sided edit to either site fails the self-test rather
# than shipping silently.
_FALLBACK_SUBTYPES_LINES="$(printf '%s\n' \
  "gate-outcome	g1-g2 g3-release-readiness dt-pass dt-conditional-pass dt-return qa-acceptance qa-rejection plan-review-go plan-review-no-go plan-review-readiness-scan goal-conformance" \
  "decision	d-class adr-closed adr-opened scope-lock a6-new-track-rationale a7-bundle-amend a7-bundle-rebundle a7-bundle-defer cross-d-upstream-compat empirical-verification-finding action-item-opened action-item-started action-item-resolved action-item-cancelled action-item-superseded queued-pending-approval approval-deferred cascade-sweep-block outcome-statement-authored delegation recommendation-choice-delta decision-superseded" \
  "escalation	tier-0 tier-1 tier-2 tier-3" \
  "self-repair	retry escalate rollback" \
  "iteration	" \
  "scope-change	tier-1-adjust tier-2-scope-change tier-3-plan-rejection redaction" \
  "re-review	phase-a0-row phase-0.5-row" \
  "deployment-status	deploy-skill deploy-harness deploy-package deploy-rules-mirror deploy-helper" \
  "release-synthesis	learnings-triple qc4-05-result qc4-06-result" \
  "test-run	suite-pass suite-fail suite-skip" \
  "spoke-launch	quota-reservation" \
  "session-retro	learning operator-feedback no-learning")"

_schema_rows="$(parse_schema_enum 2>/dev/null || true)"
if [[ -n "$_schema_rows" ]]; then
  # parse_schema_enum emits "type|subtypes"; convert "|" → TAB for the lookup table.
  SUBTYPES_LINES="$(printf '%s\n' "$_schema_rows" | sed 's/|/\t/')"
else
  SUBTYPES_LINES="$_FALLBACK_SUBTYPES_LINES"
fi
# EVENT_TYPES = the first field (the type) of every line, space-joined.
EVENT_TYPES="$(printf '%s\n' "$SUBTYPES_LINES" | awk -F'\t' 'NF{print $1}' | tr '\n' ' ')"

# `iteration` subtypes are a PREFIX pattern, not literal members (validated below).
SUBTYPES_iteration_prefixes="dt-eng-pass- qa-dt-pass-"

# ─── Recognized payload labels (parsed from schema § 11.8) ───────────────────
#
# WHY THIS GATE EXISTS. The synthesizer terminates each payload field at the next
# RECOGNIZED label. An unrecognized label is therefore swallowed into the
# PRECEDING field's content and tokenized as if it were signal — one stray label
# after `theme:` inflated a single real cluster into three. The event log is
# append-only, so a bad row can never be deleted, only redacted. The read side is
# hardened too, but only a write-side gate stops the bad row existing.
#
# SCOPE — deliberately narrow, and empirically grounded. Only event types that
# DECLARE a label set in § 11.8 are validated: `release-synthesis` and
# `session-retro`, the two grains the synthesizer parses; § 11.8.1 additionally
# declares per-subtype sets for `release-synthesis`'s two QC4 subtypes, which are
# registry entries rather than synthesizer grains. A census of the live
# event log found the other event types (`decision`, `gate-outcome`, `escalation`,
# `test-run`) using open free-form payload keys across the great majority of rows;
# validating those would reject nearly every existing caller for no read-side
# benefit. An event type absent from § 11.8 is NOT validated — that is the design,
# not an omission.
#
# § 11.8 is the SINGLE AUTHORITY for the label set (schema over tool). Parsing it
# here rather than restating it is what keeps the two from drifting — the drift
# that shipped a 5-label schema against a 6-label tool.

# Parse the schema § 11.8 tables → "key|label label …" lines on stdout, where the
# key is `event_type` or `event_type/event_subtype`. The scan is SECTION-bounded,
# not table-bounded, so it covers the `--source` selection table AND the
# § 11.8.1 subtype payload-vocabulary registry beneath it (a `####` heading does
# not terminate the scan; a `###` one does).
# Row shape: | `source` … | `--event-type …` | `l1` / `l2` / … | clustered | zero-state |
# FS="|" on a leading-pipe row: $2=col1(source) $3=col2(filter) $4=col3(labels).
#
# THE KEY COMES FROM COL-2, NOT COL-1. § 11.8 declares each label set's SCOPE in
# col-2 (the "Input filter" cell) as `--event-type X [--event-subtype Y]`. Col-1
# is a `--source` enum value consumed by synthesize-release-learnings.sh and only
# coincidentally shaped like an event type. Reading col-1 as the key is what
# scoped validation by event_type alone, imposing the learnings-triple label set
# on every release-synthesis subtype and making qc4-05-result / qc4-06-result
# structurally un-emittable — zero such rows exist across the log's history.
parse_schema_labels() {
  [[ -r "$SCHEMA_FILE" ]] || return 1
  awk -F'|' '
    /^### 11\.8/       { in_s = 1; next }
    in_s && /^#{1,3} / { in_s = 0 }
    # col-1 must START with a backtick token (the source name); trailing prose in
    # the same cell — e.g. "(default — …)" — is ignored.
    #
    # CHARSET CONTRACT: the token charset here matches the write-side extractor
    # `payload_labels` ([A-Za-z0-9_-]). A NARROWER charset here does not fail — it
    # silently DROPS a declared label, and the conforming payload is then rejected
    # as unrecognized. Keep this a superset of every token § 11.8 / § 11.8.1
    # declares. The `outcome_excerpt` guard in --self-test fails if it is re-narrowed.
    in_s && $2 ~ /^ *`[A-Za-z0-9_-]+`/ {
      filt = $3; et = ""; es = ""                       # declared scope from col-2
      if (match(filt, /--event-type +[a-z0-9-]+/)) {
        t = substr(filt, RSTART, RLENGTH); sub(/^--event-type +/, "", t); et = t
      }
      if (match(filt, /--event-subtype +[a-z0-9.-]+/)) {
        t = substr(filt, RSTART, RLENGTH); sub(/^--event-subtype +/, "", t); es = t
      }
      # A row declaring no --event-type registers NOTHING rather than
      # mis-registering under a col-1 name. Fail closed on a malformed
      # declaration; this also skips the table HEADER row, whose col-1
      # (`--source`) satisfies the backtick test above.
      if (et == "") next
      key = (es == "" ? et : et "/" es)
      rest = $4; labels = ""                            # labels from col-3 ONLY
      while (match(rest, /`[A-Za-z0-9_-]+`/)) {
        tok = substr(rest, RSTART+1, RLENGTH-2)
        labels = (labels == "" ? tok : labels " " tok)
        rest = substr(rest, RSTART+RLENGTH)
      }
      if (labels != "") print key "|" labels
    }
  ' "$SCHEMA_FILE"
}

# Static fallback (schema unreadable, e.g. invoked outside the repo tree).
# Asserted against § 11.8 by --self-test, so a one-sided edit fails the test
# rather than shipping silently.
#
# The registry it mirrors now spans BOTH tables inside § 11.8: the `--source`
# selection table (§ 11.8) and the subtype payload-vocabulary registry
# (§ 11.8.1), whose col-1 is a registry key rather than a `--source` value.
# The parser does not distinguish them — both are col-2-keyed rows inside the
# § 11.8 scan — so this mirror carries every row from both.
#
# Keys mirror the DECLARED FILTERS, not the col-1 source names or registry keys:
# release-synthesis's § 11.8 filter names a subtype, so its key carries one;
# session-retro's filter names none, so its key stays type-level and all three
# of its subtypes resolve through the type-level rung of labels_for().
_FALLBACK_LABEL_SETS="$(printf '%s\n' \
  "release-synthesis/learnings-triple	surprise would-change watch-for" \
  "session-retro	session source theme domain learning reason" \
  "release-synthesis/qc4-05-result	invariant verdict files" \
  "release-synthesis/qc4-06-result	verdict outcome_excerpt evidence_anchor" \
  "decision/decision-superseded	superseded by reason")"

_schema_labels="$(parse_schema_labels 2>/dev/null || true)"
if [[ -n "$_schema_labels" ]]; then
  LABEL_SETS_LINES="$(printf '%s\n' "$_schema_labels" | sed 's/|/\t/')"
else
  LABEL_SETS_LINES="$_FALLBACK_LABEL_SETS"
fi

# Per-subtype FORBIDDEN labels. A `no-learning` row means "reflected, found
# nothing" and the emission contract requires it to carry no `theme:` — that is
# what makes it contribute no cluster signal. Enforcing it here means the
# zero-state holds by enforcement rather than by emitter discipline.
FORBIDDEN_LABELS_session_retro_no_learning="theme"

REVERSIBILITY_VALUES="CHEAP MODERATE EXPENSIVE IRREVERSIBLE"
OUTCOME_VALUES="resolved pending escalated superseded"

# ─── Release join key: the version grammar, SOURCED not copied ───────────────
# The `version` column is the release JOIN KEY and carries the milestone SLUG
# (§ 2a). The shipped `vX.Y` is NOT a key — it binds only at the Stage-12
# ref-CAS, after emission has begun, so a pre-claim row keyed by it is neither
# unique across releases nor stable within one.
#
# Deciding "is this value version-shaped" requires the canonical version
# grammar. That grammar has exactly ONE home — version-grammar.sh — whose
# consumer contract is binding: "SOURCE, do not copy. A copied-inline regex is
# a divergence defect." So this guard sources the library and calls
# `version_canonical`; it does not restate the regex. The empty positional is
# load-bearing: sourcing inherits the caller's "$@", and the library runs its
# own --self-test and exits when it sees `--self-test` as $1 (the same idiom is
# used by automated-closeout.sh and deploy.sh for this exact reason).
#
# Fail-closed on an absent library. The two files are siblings shipped in the
# same directory at the same commit, so absence means a broken checkout — and a
# guard that silently skips is the silent-failure class this guard exists to
# remove.
VERSION_GRAMMAR_LIB="$SCRIPT_DIR/version-grammar.sh"
if [[ -f "$VERSION_GRAMMAR_LIB" ]]; then
  # shellcheck source=/dev/null
  source "$VERSION_GRAMMAR_LIB" ""
  _APE_HAVE_GRAMMAR=1
else
  _APE_HAVE_GRAMMAR=0
fi

# Reserved key for an emission with NO release context at all. Adopted from
# RELEASE_PROTOCOL.md § Versioning, which already uses `(none)` where a version
# key would sit and explicitly forbids synthesizing a placeholder version. It
# carries a parenthesis and no digits, so it can collide with neither the
# version grammar nor a milestone slug. A version-LESS release is a different
# case: it still keys by its own slug.
VERSION_KEY_NONE='(none)'

# ─── Helpers ─────────────────────────────────────────────────────────────────

die() { echo "ERROR: $*" >&2; exit "${2:-1}"; }

usage() {
  # RANGE IS LOAD-BEARING: it must span the whole Usage + Flags block above. A
  # stale range prints the wrong help SILENTLY. Widened 25 -> 28 when the
  # --self-test flag description grew (#6116).
  /usr/bin/sed -n '10,28p' "${BASH_SOURCE[0]}" | /usr/bin/sed 's/^# \{0,1\}//'
  exit 0
}

# Seed the log + write-log if absent (first emit on a fresh operator instance).
# The log gets the schema header row; the write-log starts empty. Parent dir is
# created if missing (seed-if-absent with the schema header, so the first emit on
# a fresh operator instance does not fail).
seed_if_absent() {
  /bin/mkdir -p "$EVALS_RESULTS_PATH" 2>/dev/null \
    || die "cannot create evals-results dir: $EVALS_RESULTS_PATH" 2
  if [[ ! -f "$LOG_FILE" ]]; then
    {
      printf '%s\n\n' "# Pipeline Event Log"
      printf '%s\n\n' "Append-only structured audit rows per \`release/references/standards/pipeline-event-log-schema.md\`."
      printf '%s\n' "| ts_iso | version | stage | event_type | event_subtype | actor | subject | reversibility | outcome | payload |"
      printf '%s\n' "|---|---|---|---|---|---|---|---|---|---|"
    } > "$LOG_FILE" || die "cannot seed log file: $LOG_FILE" 2
  fi
  [[ -f "$WRITE_LOG" ]] || : > "$WRITE_LOG" || die "cannot seed write-log: $WRITE_LOG" 2
}

# truncate_to_lines <file> <n> — keep the first <n> lines of <file>. Handles n=0
# (BSD `head -n 0` is an error, so empty the file directly).
#
# ⚠️ UNREFERENCED, AND UNSAFE UNDER CONCURRENCY (#6116). Call-site census after
# the self-test redirect landed: ZERO. Do NOT re-introduce a caller on any shared
# surface. This is not a truncate — it is a non-atomic read-modify-write with an
# INODE SWAP (`head > tmp && mv tmp f`), so (a) any append landing in the read →
# rename window is destroyed, not merely rows above <n>, and (b) the `mv`
# replaces the inode, so a concurrent writer holding an open descriptor keeps
# writing into an orphan that nothing will ever read — losing its rows with no
# error on either side. Retained rather than deleted per the #6116 design (S-5);
# any future caller belongs on #6116's follow-up, not on a silent re-use here.
truncate_to_lines() {
  local f="$1" n="$2"
  if [[ "$n" -le 0 ]]; then
    : > "$f"
  else
    /usr/bin/head -n "$n" "$f" > "$f.tmp" && /bin/mv "$f.tmp" "$f"
  fi
}

# is_in_list "value" "space-separated list" — exit 0 if value in list
is_in_list() {
  local needle="$1"
  local haystack=" $2 "
  case "$haystack" in
    *" $needle "*) return 0 ;;
    *) return 1 ;;
  esac
}

# starts_with_any "value" "space-separated prefixes" — exit 0 if value starts with any prefix
starts_with_any() {
  local value="$1"
  shift
  local prefix
  for prefix in $*; do
    case "$value" in
      "$prefix"*) return 0 ;;
    esac
  done
  return 1
}

# Flatten a "type<TAB>subtype subtype …" table into comparable enum tokens:
# one bare `type` token per row (so a type-level divergence is visible even when
# the type carries zero literal subtypes) plus one `type/subtype` token per member.
# Sorted for comm(1). LC_ALL=C pins collation so sort and comm cannot disagree.
enum_tokens() {
  /usr/bin/awk -F'\t' 'NF {
      print $1
      n = split($2, a, " ")
      for (i = 1; i <= n; i++) if (a[i] != "") print $1 "/" a[i]
    }' | LC_ALL=C /usr/bin/sort -u
}

validate_subtype() {
  local event_type="$1"
  local subtype="$2"
  # `iteration` is the one PREFIX-validated type (subtypes carry a trailing N).
  if [[ "$event_type" == "iteration" ]]; then
    starts_with_any "$subtype" "$SUBTYPES_iteration_prefixes"
    return
  fi
  # All other types validate against the schema-derived literal subtype list.
  # Look up the type's line in SUBTYPES_LINES (tab-anchored), strip the type +
  # tab, and test membership. An unknown event_type matches no line → reject.
  local _subs
  _subs="$(printf '%s\n' "$SUBTYPES_LINES" | awk -F'\t' -v t="$event_type" '$1==t{print $2; exit}')"
  [[ -n "$_subs" ]] || return 1
  is_in_list "$subtype" "$_subs"
}

# labels_for <event_type> [<event_subtype>] — the recognized label set for this
# (type, subtype), resolved in three rungs:
#   1. exact      — a set declared for `type/subtype` (a § 11.8 row whose filter
#                   names both)
#   2. type-level — a set declared for `type` alone (a § 11.8 row whose filter
#                   names no subtype); every subtype of that type resolves here
#   3. empty      — no declared set reaches this pair; it is NOT label-validated
#                   (§ 11.8 Scope)
#
# The awk reads a here-string rather than a piped writer. `awk … exit` stops
# reading early; a writer piped into a short-circuiting reader can then die on
# the broken pipe, and `pipefail` promotes ITS status to the pipeline's — so a
# SUCCESSFUL match reports failure. The here-string removes the pipe, so the
# hazard cannot arise regardless of how large the registry grows.
labels_for() {
  local _t="$1" _s="${2:-}" _out
  if [[ -n "$_s" ]]; then
    _out="$(awk -F'\t' -v k="$_t/$_s" '$1==k{print $2; exit}' <<<"$LABEL_SETS_LINES")"
    if [[ -n "$_out" ]]; then
      printf '%s\n' "$_out"
      return 0
    fi
  fi
  awk -F'\t' -v k="$_t" '$1==k{print $2; exit}' <<<"$LABEL_SETS_LINES"
}

# payload_labels <payload> — every label token that OPENS a segment, one per line.
# Segments split on ';'. A segment whose first token is not `name:` yields nothing
# (free-text continuation is legitimate and is not a label).
payload_labels() {
  printf '%s' "$1" | tr ';' '\n' \
    | sed -n -E 's/^[[:space:]]*([A-Za-z][A-Za-z0-9_-]*):.*$/\1/p'
}

# validate_payload_labels <event_type> <subtype> <payload>
# Rejects an unrecognized label for a type that declares a set, and a label the
# subtype explicitly forbids. Dies with the recognized set named, so the caller is
# told what IS allowed rather than only what failed.
validate_payload_labels() {
  local event_type="$1" subtype="$2" payload="$3"
  local allowed lbl forbidden key
  allowed="$(labels_for "$event_type" "$subtype")"
  [[ -n "$allowed" ]] || return 0        # no declared set reaches this pair → not validated

  # Per-subtype forbidden set (variable-name-safe key: non-alphanumerics → _).
  key="$(printf '%s_%s' "$event_type" "$subtype" | tr -c 'A-Za-z0-9' '_')"
  eval "forbidden=\"\${FORBIDDEN_LABELS_${key}:-}\""

  while IFS= read -r lbl; do
    [[ -n "$lbl" ]] || continue
    if [[ -n "$forbidden" ]] && is_in_list "$lbl" "$forbidden"; then
      die "Payload label '${lbl}:' is forbidden on ${event_type}/${subtype} — a ${subtype} row must not carry it (see pipeline-event-log-schema.md § 11.8 and the session-retro emission contract)"
    fi
    is_in_list "$lbl" "$allowed" || die "Unrecognized payload label '${lbl}:' for event_type '${event_type}' (recognized: ${allowed}). An unrecognized label is swallowed into the preceding field by the synthesizer and tokenized as signal — see pipeline-event-log-schema.md § 11.8"
  done <<EOF
$(payload_labels "$payload")
EOF
  return 0
}

# Validate actor: hub | spoke:#N | operator | skill:NAME
validate_actor() {
  local actor="$1"
  case "$actor" in
    hub|operator) return 0 ;;
    spoke:\#*) [[ "$actor" =~ ^spoke:#[0-9]+$ ]] && return 0 ;;
    skill:*) [[ "$actor" =~ ^skill:[a-zA-Z0-9_-]+$ ]] && return 0 ;;
  esac
  return 1
}

validate_ts_iso() {
  [[ "$1" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]]
}

# validate_version_key <value> — exit 0 if admissible as the release join key.
#
# The predicate is NEGATIVE (reject the version grammar) rather than POSITIVE
# (assert a slug grammar), and that shape is forced by the corpus: milestone
# slugs have no enforced grammar — the shipped set contains uppercase segments
# and a parenthetical — so asserting one would reject real slugs. The version
# grammar, by contrast, is canonicalized exactly once and matches no real slug.
#
# Rejected:
#   (i)  a canonical release version (delegated to version_canonical)
#   (ii) an unresolved `{{...}}` substitution token — the caller did not expand it
# Admitted: the reserved `(none)` sentinel, and everything else (i.e. slugs).
validate_version_key() {
  local v="$1"
  # Trim surrounding whitespace and CR. No live value carries either, so this
  # changes no current verdict — but without it a CRLF caller slips `v4.07\r`
  # past an anchored match and re-opens the hole invisibly.
  v="${v#"${v%%[![:space:]]*}"}"
  v="${v%"${v##*[![:space:]]}"}"
  v="${v//$'\r'/}"

  [[ "$v" == "$VERSION_KEY_NONE" ]] && return 0
  case "$v" in *'{{'*|*'}}'*) return 2 ;; esac
  version_canonical "$v" && return 1
  return 0
}

# validate_row_identity <stage> <event_type> <event_subtype> <subject> [<actor>] [<payload>]
#
# Row-identity rules: constraints the schema places on a (stage, event_type,
# event_subtype) triple BEYOND enum membership. Enum validation says the triple
# exists; these rules say what its identity fields must be. One `case` arm per
# event_type/event_subtype pair a rule governs, so a further identity rule
# extends THIS function rather than growing a parallel validator. Dies naming the
# violated rule and the observed value; returns 0 for every pair no arm governs,
# which is the overwhelmingly common case and the reason each arm is keyed on the
# full pair and tests the stage inside it, never on the subtype alone. Arguments
# 5 (actor) and 6 (payload) are optional; an arm that reads one fails closed when
# it is absent.
#
# Rule: a stage-4 decision/delegation row MUST carry a milestone:#N subject
# (pipeline-event-log-schema.md § 3, the delegation payload convention). The only
# Stage-4 delegation is the release-scoped planning spoke, so the release scope is
# the only honest subject; a sub-task:#N or issue:#N subject would present a
# phantom card to any reader that selects stage-4 decision rows by subject. The
# stage is matched as ^0*4$ because the stage check below admits a zero-padded
# 04. A delegation row at any other stage keeps a free subject: issue, milestone,
# sub-task and release scopes all occur live. The subject is matched as written,
# untrimmed, so a padded subject is refused: compute-front-cluster-telemetry.sh
# strips a subject, but the awk-based readers split on " | " and keep the
# padding, so a padded row would read differently across readers.
#
# Rule: a stage-4 decision/d-class row on a card (issue:#N, or the bare #N) MUST
# carry exactly one payload segment card-disposition:carried or
# card-disposition:removed (stage-04-planning.md § 11, the per-card gate
# disposition; pipeline-event-log-schema.md § 3). compute-front-cluster-telemetry.sh
# reads the segment (a card removed at the first gate leaves that release's
# population; one removed at a re-plan is scored broken); a removal written without
# it would be scored as a surviving plan, and the log is append-only. A
# segment opens at the payload start or after a ';', leading blanks ignored (the
# grammar payload_labels reads); the value is trimmed and must be one of the two
# words exactly. Milestone- and sub-task-grain d-class rows, and d-class rows at
# any other stage, are not governed.
# The rule RECOGNIZES a row the way that reader reads it, and ACCEPTS only the
# canonical spelling. The card grain is tested on the trimmed subject (the reader
# strips a subject), so padding cannot take a card row out of the rule; a padded
# card subject is then refused, as the delegation rule refuses one, because the
# awk-based readers keep the padding. A segment label is recognized in any letter
# case (the reader matches it case-insensitively), so a case-variant segment
# counts toward the one; the one segment must still be spelled in lowercase. The
# stage is matched as ^0*4$, which the reader mirrors by reading a stage as its
# integer value.
#
# Rule: a decision/scope-lock row MUST carry stage 4 or 5 and actor operator —
# the two gates that render one, the Stage-4 plan approval (stage-04-planning.md
# § 11) and the Collective Review scope-lock (stage-05-solutioning.md § 11). A
# change after the lock is a scope-change row, never a second lock at a later
# stage; a lock at another stage or under another actor is off both emission
# contracts, and compute-front-cluster-telemetry.sh I11/I15 select the Collective
# Review lock by that identity. The stage is matched as ^0*[45]$ for the
# zero-padded form the stage check admits, and that reader reads a stage as its
# integer value, so a lock written at 05 is the stage-5 lock to both. A call with
# no actor is refused.
#
# Rule: a gate-outcome/plan-review-go or gate-outcome/plan-review-no-go row MUST
# carry stage 9 and actor operator (pipeline-event-log-schema.md § 3, the Stage-9
# verdict identity rule). Each records the operator's rendered Stage-9 verdict —
# plan-review-go the GO, a GO WITH CONDITIONS included, and plan-review-no-go the
# NO-GO — and compute-cycle-time.sh anchors T_GO on the earliest plan-review-go row
# of that identity: borrowed rows inflated cycle time with no check noticing. The
# stage is matched as ^9$ (the stage check refuses a zero-padded 09 as octal before
# this runs), and a call with no actor is refused. The refusal opens with what the
# subtype records, so a row that is not that verdict is re-typed rather than
# relabelled with the passing stage and actor, and then names where each refused
# class goes.
validate_row_identity() {
  local stage="$1" event_type="$2" subtype="$3" subject="$4" actor="${5:-}" payload="${6:-}"
  case "$event_type/$subtype" in
    decision/delegation)
      if [[ "$stage" =~ ^0*4$ ]] && ! [[ "$subject" =~ ^milestone:#[0-9]+$ ]]; then
        die "Row identity: a stage-4 decision/delegation row must carry a milestone:#N subject; got '$subject'. The only Stage-4 delegation is the release-scoped planning spoke: pass --subject milestone:#<milestone-number> (pipeline-event-log-schema.md § 3, the delegation payload convention)."
      fi
      ;;
    decision/d-class)
      local _cd_card_re='^(issue:)?#[0-9]+$' _cd_subj="$subject"
      _cd_subj="${_cd_subj#"${_cd_subj%%[![:space:]]*}"}"
      _cd_subj="${_cd_subj%"${_cd_subj##*[![:space:]]}"}"
      if [[ "$stage" =~ ^0*4$ ]] && [[ "$_cd_subj" =~ $_cd_card_re ]]; then
        if [[ "$subject" != "$_cd_subj" ]]; then
          die "Row identity: a stage-4 decision/d-class row on a card must carry its subject without surrounding whitespace; got '$subject'. The plan-survival reader strips a subject, but the awk-based readers split on ' | ' and keep the padding, so a padded card row would read differently across readers: pass --subject '$_cd_subj' (stage-04-planning.md § 11, the per-card gate disposition)."
        fi
        local _cd_nl=$'\n' _cd_seg _cd_lab _cd_n=0 _cd_v="" _cd_spell=""
        while IFS= read -r _cd_seg; do
          _cd_seg="${_cd_seg#"${_cd_seg%%[![:space:]]*}"}"
          # The label is RECOGNIZED case-insensitively, as the plan-survival reader matches
          # it, so a case-variant segment counts toward the one. Bash 3.2 has no ${v,,}.
          _cd_lab="$(/usr/bin/printf '%s' "${_cd_seg:0:17}" | /usr/bin/tr '[:upper:]' '[:lower:]')"
          if [[ "$_cd_lab" == "card-disposition:" ]]; then
            _cd_n=$((_cd_n + 1))
            _cd_spell="${_cd_seg:0:17}"
            _cd_v="${_cd_seg:17}"
            _cd_v="${_cd_v#"${_cd_v%%[![:space:]]*}"}"
            _cd_v="${_cd_v%"${_cd_v##*[![:space:]]}"}"
          fi
        done <<< "${payload//;/$_cd_nl}"
        if [[ "$_cd_n" -ne 1 ]] || [[ "$_cd_spell" != "card-disposition:" ]] \
            || { [[ "$_cd_v" != "carried" ]] && [[ "$_cd_v" != "removed" ]]; }; then
          die "Row identity: a stage-4 decision/d-class row on a card records that card's gate disposition and must carry exactly one payload segment card-disposition:carried or card-disposition:removed, spelled in lowercase; subject '$subject' carries ${_cd_n}${_cd_spell:+ (last written '${_cd_spell}${_cd_v}')}. A label in any letter case counts toward the one, because the plan-survival reader matches it case-insensitively. carried = the approved plan keeps the card in this release; removed = it does not (deferred, withdrawn, closed, split out or moved). Add the segment to --payload (stage-04-planning.md § 11, the per-card gate disposition; pipeline-event-log-schema.md § 3)."
        fi
      fi
      ;;
    decision/scope-lock)
      if ! [[ "$stage" =~ ^0*[45]$ && "$actor" == "operator" ]]; then
        die "Row identity: a decision/scope-lock row records a gate's scope lock and must carry stage 4 (the plan approval) or stage 5 (the Collective Review) with actor operator; got stage '$stage', actor '$actor'. A change after the lock is written as a scope-change row (tier-1-adjust, tier-2-scope-change or tier-3-plan-rejection), not as a second lock (stage-04-planning.md § 11; stage-05-solutioning.md § 11)."
      fi
      ;;
    gate-outcome/plan-review-go|gate-outcome/plan-review-no-go)
      if ! [[ "$stage" =~ ^9$ && "$actor" == "operator" ]]; then
        die "Row identity: gate-outcome/$subtype records only the operator's rendered Stage-9 verdict (plan-review-go the GO, a GO WITH CONDITIONS included; plan-review-no-go the NO-GO), written at stage 9 with actor operator; got stage '$stage', actor '$actor'. If this row is not that verdict, it is not this subtype at any stage or under any actor: do not re-emit it as stage 9 by operator. Where it goes instead: a Stage-7 Dev Testing verdict is dt-pass, dt-conditional-pass or dt-return; a Stage-8 QA verdict is qa-acceptance or qa-rejection; a Stage-4 plan approval or a Collective Review outcome is decision/scope-lock; a Stage-12 execute authorization is decision/d-class; a stage or milestone completion note is the sub-task comment alone, with no event row. Only the operator's own Stage-9 verdict, typed with another stage or actor, is re-emitted at stage 9 with actor operator (pipeline-event-log-schema.md § 3, the Stage-9 verdict identity rule)."
      fi
      ;;
  esac
  return 0
}

# ─── Argument parsing ────────────────────────────────────────────────────────

VERSION=""
STAGE=""
EVENT_TYPE=""
EVENT_SUBTYPE=""
ACTOR=""
SUBJECT=""
REVERSIBILITY=""
OUTCOME=""
PAYLOAD=""
DRY_RUN=false
SELF_TEST=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --version) VERSION="$2"; shift 2 ;;
    --stage) STAGE="$2"; shift 2 ;;
    --event-type) EVENT_TYPE="$2"; shift 2 ;;
    --event-subtype) EVENT_SUBTYPE="$2"; shift 2 ;;
    --actor) ACTOR="$2"; shift 2 ;;
    --subject) SUBJECT="$2"; shift 2 ;;
    --reversibility) REVERSIBILITY="$2"; shift 2 ;;
    --outcome) OUTCOME="$2"; shift 2 ;;
    --payload) PAYLOAD="$2"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    --self-test) SELF_TEST=true; shift ;;
    --help|-h) usage ;;
    *) die "Unknown flag: $1" ;;
  esac
done

# ─── Self-test mode ──────────────────────────────────────────────────────────

if [[ "$SELF_TEST" == "true" ]]; then
  # Validates schema enums; appends a test row then reverts.
  # Liveness: the resolver MUST be in scope. Without this, a future edit that
  # dropped or renamed the source would leave EVALS_RESULTS_PATH empty and the
  # whole self-test would run against "/pipeline-event-log.md" — a probe that
  # still passes while asserting nothing about the real path.
  declare -F pmo_evals_results_path >/dev/null \
    || die "self-test: pmo_evals_results_path not in scope — the instance-path resolver was not sourced" 2
  [[ -n "$EVALS_RESULTS_PATH" ]] || die "self-test: EVALS_RESULTS_PATH resolved empty" 2

  # ── Workspace-root cascade assertion (value-pinned, hermetic) ─────────────
  # The resolver's rung-3 base is a four-step cascade. This asserts each step
  # against a LITERAL expected value under a throwaway HOME — not against another
  # resolver. A parity assertion between this tool and the resolver cannot fail,
  # because this tool's path IS the resolver's return value; only a pinned literal
  # can catch a future narrowing of the cascade (the exact regression that put a
  # reader and its writer in different directories until #5634).
  _cas_home="$(/usr/bin/mktemp -d)" || die "self-test: cannot create cascade sandbox" 2
  /bin/mkdir -p "$_cas_home/.config/pmo-platform" || die "self-test: cannot seed cascade sandbox" 2
  # Expectations are written in ROOTED form (a workspace root immediately followed
  # by the governed stem). The bare stem is never assigned to a variable of its
  # own: an unrooted operator-instance leaf is exactly what the path-portability
  # detector exists to keep out of tracked files, and the rooted form is both the
  # governed spelling and the one these assertions actually mean.
  _cas_fail=0
  _cas_chk() {
    if [[ "$2" != "$3" ]]; then
      echo "ERROR: self-test: cascade $1 — want '$2' got '$3'" >&2
      _cas_fail=1
    fi
  }
  # 3c — operator.toml claude_workspace_root (no env root set)
  printf '[paths]\nclaude_workspace_root = "%s"\n' "$_cas_home/wsK" > "$_cas_home/.config/pmo-platform/operator.toml"
  _cas_got="$( unset EVALS_RESULTS_PATH PMO_INSTANCE_PATH WORKSPACE_ROOT CLAUDE_WORKSPACE_ROOT
               HOME="$_cas_home"; pmo_evals_results_path )"
  _cas_chk "3c toml claude_workspace_root" "$_cas_home/wsK/pmo-instance/evals/results" "$_cas_got"
  # 3a — $WORKSPACE_ROOT, with no toml key present
  printf '[paths]\noperator_homedir_path = ""\n' > "$_cas_home/.config/pmo-platform/operator.toml"
  _cas_got="$( unset EVALS_RESULTS_PATH PMO_INSTANCE_PATH CLAUDE_WORKSPACE_ROOT
               HOME="$_cas_home"; WORKSPACE_ROOT="$_cas_home/wsE"; pmo_evals_results_path )"
  _cas_chk "3a env WORKSPACE_ROOT" "$_cas_home/wsE/pmo-instance/evals/results" "$_cas_got"
  # 3d — specificity arm: nothing set anywhere, so the HOME-rooted default stands.
  # This arm must pass both before and after any cascade change; it is what
  # discriminates "the cascade works" from "every arm returns the same thing".
  _cas_got="$( unset EVALS_RESULTS_PATH PMO_INSTANCE_PATH WORKSPACE_ROOT CLAUDE_WORKSPACE_ROOT
               HOME="$_cas_home"; pmo_evals_results_path )"
  _cas_chk "3d default" "$_cas_home/Claude/pmo-instance/evals/results" "$_cas_got"
  /bin/rm -rf "$_cas_home"
  [[ "$_cas_fail" -eq 0 ]] || die "self-test: workspace-root cascade assertion FAILED (see above)" 1
  echo "self-test: workspace-root cascade OK (3a env / 3c toml / 3d default, value-pinned)"

  # ── LIVE-LOG ASSERTION (S-4) — non-mutating, named, attributable ──────────
  # The append path below runs against a PRIVATE TEMP COPY (S-1), so nothing in
  # this run may open the live log for write. This step restores — and widens —
  # the coverage the old append-then-revert cycle provided incidentally: it
  # asserts the path RESOLVES, that its parent is reachable, and that both
  # surfaces are WRITABLE, without appending a byte. The original never asserted
  # writability at all; it wrote and hoped.
  _live_log="$LOG_FILE"
  _live_write_log="$WRITE_LOG"
  _live_dir="$(dirname "$_live_log")"
  [[ -n "$_live_log" ]] || die "self-test: live LOG_FILE resolved empty" 2
  [[ -d "$_live_dir" ]] || /bin/mkdir -p "$_live_dir" 2>/dev/null \
    || die "self-test: resolved log parent dir not creatable: $_live_dir" 2
  [[ -w "$_live_dir" ]] \
    || die "self-test: resolved log parent dir is NOT writable: $_live_dir" 2
  for _lf in "$_live_log" "$_live_write_log"; do
    if [[ -e "$_lf" ]]; then
      [[ -w "$_lf" ]] || die "self-test: live surface exists but is NOT writable: $_lf" 2
    fi
  done
  echo "self-test: live-log assertion OK (resolved + parent reachable + writable; NOT opened for write)"

  # ── SHARED TEMP CLEANUP ──────────────────────────────────────────────────
  # ONE EXIT trap for the whole self-test. `trap ... EXIT` REPLACES any prior
  # EXIT trap, so the forced-fallback block below registers its tree here rather
  # than installing a second trap that would silently orphan this one's dir.
  _SELFTEST_TMPDIRS=()
  _selftest_cleanup() {
    local _d
    for _d in ${_SELFTEST_TMPDIRS[@]+"${_SELFTEST_TMPDIRS[@]}"}; do
      [[ -n "$_d" ]] && /bin/rm -rf "$_d"
    done
  }
  trap _selftest_cleanup EXIT

  # ── LIVE-LOG INTEGRITY GUARD (the #6116 regression guard) ────────────────
  # Snapshot every byte the live log holds RIGHT NOW. Re-checked at the end of
  # the run. A concurrent append only ADDS lines, so comparing the first N lines
  # is stable under concurrency — but a truncation, an in-place rewrite, or an
  # inode swap changes it. A whole-file checksum would be FLAKY here for exactly
  # the reason this defect matters: other sessions legitimately append while the
  # self-test runs, and a guard that fails on a legitimate concurrent append
  # would be a second concurrency bug wearing the first one's uniform.
  _guard_tmp="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/append-pipeline-event-selftest-XXXXXX")" \
    || die "self-test: cannot create self-test temp dir" 2
  _SELFTEST_TMPDIRS+=("$_guard_tmp")
  _live_head_lines=0
  if [[ -f "$_live_log" ]]; then
    _live_head_lines=$(/usr/bin/wc -l < "$_live_log" | /usr/bin/tr -d ' ')
    /usr/bin/head -n "$_live_head_lines" "$_live_log" > "$_guard_tmp/live-head-before" \
      || die "self-test: cannot snapshot the live log for the integrity guard" 2
  else
    : > "$_guard_tmp/live-head-before"
  fi

  # ── SELF-TEST WRITE REDIRECT (S-1) ───────────────────────────────────────
  # Every write below lands in a private temp instance seeded from the live
  # files. This is Option D from the #6116 design: it REMOVES the mutation of the
  # live surface rather than guarding it, so there is no lock to honour, no
  # read-modify-write window to lose a row in, and no contract for a future
  # caller to violate. An INTERNAL reassignment, deliberately not a public
  # `--log-file` flag: a public flag is a new supported surface with its own
  # abuse cases, and no caller has asked for one.
  EVALS_RESULTS_PATH="$_guard_tmp/evals"
  /bin/mkdir -p "$EVALS_RESULTS_PATH" || die "self-test: cannot create self-test evals dir" 2
  LOG_FILE="$EVALS_RESULTS_PATH/pipeline-event-log.md"
  WRITE_LOG="$EVALS_RESULTS_PATH/pipeline-event-log-write.log"
  [[ -f "$_live_log" ]] && /bin/cp "$_live_log" "$LOG_FILE"
  [[ -f "$_live_write_log" ]] && /bin/cp "$_live_write_log" "$WRITE_LOG"
  # Still exercises seed_if_absent — now against a fresh instance when the live
  # files are absent, which is the case it exists to cover.
  seed_if_absent
  echo "self-test: live LOG_FILE=$_live_log (read-only this run)"
  echo "self-test: writes REDIRECTED to a private temp copy — the live log is never opened for write (#6116)"
  echo "self-test: enum source=$([[ -n "$_schema_rows" ]] && echo schema-§3-data-driven || echo static-fallback) ($(printf '%s\n' $EVENT_TYPES | grep -c . ) event types)"

  # ── § 3 ↔ static-fallback lockstep, asserted in BOTH directions ──────────
  # Direction 1 (§ 3 -> mirror): a member § 3 admits that the mirror does not.
  # Direction 2 (mirror -> § 3): a member the mirror admits that § 3 does not.
  # Evaluable ONLY when the schema is readable. When it is not, the assertion is
  # reported SKIP and the self-test proceeds: the fallback exists for AVAILABILITY,
  # so failing closed here would defeat the mechanism under test. The SKIP is an
  # EXPLICIT zero-state, never a silent pass.
  _mirror_tokens="$(printf '%s\n' "$_FALLBACK_SUBTYPES_LINES" | enum_tokens)"
  if [[ -n "$_schema_rows" ]]; then
    _schema_tokens="$(printf '%s\n' "$_schema_rows" | /usr/bin/sed 's/|/\t/' | enum_tokens)"
    _lock_missing="$(LC_ALL=C /usr/bin/comm -23 <(printf '%s\n' "$_schema_tokens") <(printf '%s\n' "$_mirror_tokens"))"
    _lock_extra="$(LC_ALL=C /usr/bin/comm -13 <(printf '%s\n' "$_schema_tokens") <(printf '%s\n' "$_mirror_tokens"))"
    if [[ -n "$_lock_missing" || -n "$_lock_extra" ]]; then
      echo "ERROR: self-test: § 3 <-> static-fallback lockstep BROKEN" >&2
      if [[ -n "$_lock_missing" ]]; then
        echo "  in § 3 but MISSING from _FALLBACK_SUBTYPES_LINES (add these):" >&2
        printf '    %s\n' $_lock_missing >&2
      fi
      if [[ -n "$_lock_extra" ]]; then
        echo "  in _FALLBACK_SUBTYPES_LINES but ABSENT from § 3 (remove, or add to § 3):" >&2
        printf '    %s\n' $_lock_extra >&2
      fi
      echo "  § 3 and the mirror are a two-site obligation: both change in ONE commit." >&2
      exit 1
    fi
    echo "self-test: § 3 <-> static-fallback lockstep OK ($(printf '%s\n' "$_schema_tokens" | /usr/bin/grep -c .) enum tokens, both directions)"
  else
    echo "self-test: § 3 <-> static-fallback lockstep SKIP (schema unreadable) — degraded-availability path; equality not evaluable"
  fi

  # ── § 3 column-3 parenthetical seed (the phantom-subtype guard) ───────────
  # A backticked token inside a column-3 parenthetical is prose and must NOT
  # register as a subtype; the same token outside a parenthetical, and the same
  # token after a parenthesis left UNCLOSED, MUST. Every arm parses a PRIVATE
  # SEEDED COPY of the schema under $_guard_tmp — the tracked schema is never
  # edited. The three copies are shaped so that a regression of each of the
  # three properties parse_schema_enum documents fails a named arm here:
  #   - the in-parenthetical seed is NESTED, with the token in the OUTER span
  #     after an inner one, so the un-narrowed loop and a single-pass strip
  #     both register it (the phantom arm);
  #   - it also carries a glue probe, a token interrupted by a one-character
  #     parenthetical, which an empty-string replacement fuses into one token
  #     (the phantom arm);
  #   - the unclosed-parenthesis control places the token after an unbalanced
  #     "(", which a cut from it to the end of the cell drops (that control).
  #
  # Keyed on READABILITY, not on a non-empty parse. A readable schema that
  # parses to nothing means parse_schema_enum itself is broken: the tool has
  # silently fallen back to the static mirror and the lockstep above reported
  # SKIP. That state is an error here, never a skip. An UNREADABLE schema is
  # the legitimate degraded-availability path (the forced-fallback child).
  if [[ -r "$SCHEMA_FILE" ]]; then
    [[ -n "$_schema_rows" ]] \
      || die "self-test: § 3 parse returned nothing against a READABLE schema — parse_schema_enum is broken and the tool silently fell back to the static mirror, so the lockstep above did not run"
    _seed_tok='bogus-citation.md'
    _seed_rows="$(printf '%s\n' "$_schema_rows" | /usr/bin/grep -c .)"
    # _seed_schema <text appended to column 3 of every § 3 data row> <out-file>
    # Same section bound and the same row test as parse_schema_enum, so the seed
    # lands in exactly the cell the parser reads.
    _seed_schema() {
      /usr/bin/awk -F'|' -v OFS='|' -v add="$1" '
        /^## 3\./        { in_s3 = 1; print; next }
        in_s3 && /^## /  { in_s3 = 0 }
        in_s3 && $2 ~ /^ *`[a-z0-9.-]+` *$/ { $4 = $4 add; n++ }
        { print }
        END { if (n == 0) exit 3 }
      ' "$SCHEMA_FILE" > "$2"
    }
    # _seed_parse <seeded copy> — its enum tokens, flattened as the lockstep's are.
    _seed_parse() { parse_schema_enum "$1" | /usr/bin/sed 's/|/\t/' | enum_tokens; }
    # _seed_count <tokens> — how many rows registered $_seed_tok, by EXACT suffix:
    # the token is dotted, so a split or truncated capture does not count.
    _seed_count() {
      /usr/bin/awk -v s="/$_seed_tok" 'length($0) > length(s) && substr($0, length($0) - length(s) + 1) == s { n++ } END { print n + 0 }' <<<"$1"
    }
    _seed_schema "$(printf '(seeded (nested) citation `%s`) `bogus-glue(x)seed` ' "$_seed_tok")" "$_guard_tmp/schema-seed-in-paren.md" \
      || die "self-test: column-3 parenthetical seed — seeding matched no § 3 row (in-parenthetical copy)"
    _seed_schema "$(printf '/ `%s` ' "$_seed_tok")" "$_guard_tmp/schema-seed-outside-paren.md" \
      || die "self-test: column-3 parenthetical seed — seeding matched no § 3 row (outside-parenthetical copy)"
    _seed_schema "$(printf '/ (unclosed `%s` ' "$_seed_tok")" "$_guard_tmp/schema-seed-unclosed-paren.md" \
      || die "self-test: column-3 parenthetical seed — seeding matched no § 3 row (unclosed-parenthesis copy)"
    _seed_out_tokens="$(_seed_parse "$_guard_tmp/schema-seed-outside-paren.md")" \
      || die "self-test: column-3 parenthetical seed — the outside-parenthetical copy could not be parsed"
    _seed_unc_tokens="$(_seed_parse "$_guard_tmp/schema-seed-unclosed-paren.md")" \
      || die "self-test: column-3 parenthetical seed — the unclosed-parenthesis copy could not be parsed"
    _seed_in_tokens="$(_seed_parse "$_guard_tmp/schema-seed-in-paren.md")" \
      || die "self-test: column-3 parenthetical seed — the in-parenthetical copy could not be parsed"
    # Control arms FIRST (must-register). Each proves the seed token is inside the
    # parser's token class, that the parser read the seeded copy and not the live
    # schema, and that the narrowing discriminates on a BALANCED parenthesis and
    # on nothing else. Without them the zero below would also be produced by a
    # seed the parser could never have matched.
    _seed_out_n="$(_seed_count "$_seed_out_tokens")"
    [[ "$_seed_out_n" -eq "$_seed_rows" ]] \
      || die "self-test: column-3 parenthetical seed — control arm: '$_seed_tok' OUTSIDE a parenthetical registered on $_seed_out_n of $_seed_rows § 3 rows (expected all); the arm cannot discriminate, so the phantom check below would be vacuous"
    _seed_unc_n="$(_seed_count "$_seed_unc_tokens")"
    [[ "$_seed_unc_n" -eq "$_seed_rows" ]] \
      || die "self-test: column-3 parenthetical seed — unclosed-parenthesis control: '$_seed_tok' after an UNCLOSED parenthesis registered on $_seed_unc_n of $_seed_rows § 3 rows (expected all); an unbalanced parenthesis must be left in place, because cutting from it to the end of the cell drops every live subtype after it"
    # Subject arm (must-not-register).
    case "$_seed_in_tokens" in
      *"/bogus-"*) die "self-test: column-3 parenthetical seed — a backticked token inside a column-3 parenthetical registered as a subtype (phantom): $(/usr/bin/awk '/\/bogus-/' <<<"$_seed_in_tokens" | /usr/bin/tr '\n' ' ')" ;;
    esac
    # The lockstep on the seeded copy. $_schema_tokens is the unseeded parse the
    # block above just proved equal to the static mirror, in both directions.
    if [[ "$_seed_in_tokens" != "$_schema_tokens" ]]; then
      echo "ERROR: self-test: column-3 parenthetical seed — the seeded copy's enum differs from the unseeded schema's, so the § 3 <-> static-fallback lockstep would not hold on it" >&2
      LC_ALL=C /usr/bin/comm -3 <(printf '%s\n' "$_schema_tokens") <(printf '%s\n' "$_seed_in_tokens") >&2
      exit 1
    fi
    echo "self-test: § 3 column-3 parenthetical seed OK ($_seed_rows rows seeded per copy; in-parenthetical: 0 phantom, enum identical to the unseeded schema; outside-parenthetical control: registered on $_seed_out_n of $_seed_rows rows; unclosed-parenthesis control: registered on $_seed_unc_n of $_seed_rows rows)"
  else
    echo "self-test: § 3 column-3 parenthetical seed SKIP (schema unreadable) — degraded-availability path; nothing to seed"
  fi

  # ── Forced-fallback path: run the FULL self-test out-of-tree ─────────────
  # Copying the script two levels deep in a throwaway tree makes its REPO_ROOT
  # resolve there, so SCHEMA_FILE cannot be found and the static-fallback branch
  # is genuinely TAKEN (not simulated). The child's log is redirected into the
  # same temp tree, so the operator-instance log is never touched — and the
  # redirect additionally exercises seed_if_absent on a fresh instance, which
  # nothing else covers. _APE_SELFTEST_FALLBACK_CHILD bounds recursion at depth 1.
  if [[ -z "${_APE_SELFTEST_FALLBACK_CHILD:-}" ]]; then
    _ft_tmp="$(/usr/bin/mktemp -d)" || die "self-test: cannot create forced-fallback temp tree" 2
    _SELFTEST_TMPDIRS+=("$_ft_tmp")
    /bin/mkdir -p "$_ft_tmp/release/tools" "$_ft_tmp/core/deploy" || die "self-test: cannot populate forced-fallback temp tree" 2
    /bin/cp "${BASH_SOURCE[0]}" "$_ft_tmp/release/tools/append-pipeline-event.sh" \
      || die "self-test: cannot copy script into forced-fallback temp tree" 2
    # The instance-path resolver travels with the script, for the same reason the
    # grammar SSOT does. The child's REPO_ROOT resolves INTO the temp tree, so the
    # fail-closed source at the top of this file would `die` there and take a
    # self-test that passes today down with it. This probe forces the SCHEMA to be
    # unfindable — it is not a probe of a missing resolver.
    /bin/cp "$INSTANCE_LIB" "$_ft_tmp/core/deploy/lib-instance-path.sh" \
      || die "self-test: cannot copy lib-instance-path.sh into forced-fallback temp tree" 2
    # The grammar SSOT travels with the script. This probe forces the SCHEMA to
    # be unfindable (REPO_ROOT resolves into the temp tree) — it is not a probe
    # of a missing grammar library, and the child's join-key guard fails closed
    # without it. Copying it keeps the forced-fallback run exercising the real
    # emit path; the `enum source=static-fallback` liveness assertion below is
    # unaffected, since that branch keys on the schema, not on this library.
    /bin/cp "$VERSION_GRAMMAR_LIB" "$_ft_tmp/release/tools/version-grammar.sh" \
      || die "self-test: cannot copy version-grammar.sh into forced-fallback temp tree" 2
    if ! _ft_out="$(_APE_SELFTEST_FALLBACK_CHILD=1 EVALS_RESULTS_PATH="$_ft_tmp/evals" \
                    "$_ft_tmp/release/tools/append-pipeline-event.sh" --self-test 2>&1)"; then
      echo "ERROR: self-test: forced-fallback run FAILED" >&2
      printf '%s\n' "$_ft_out" >&2
      exit 1
    fi
    # Liveness assertion: the child MUST have taken the fallback branch. Without
    # this, a change to the REPO_ROOT resolution rule would silently turn the
    # whole probe into a no-op that still passes.
    case "$_ft_out" in
      *"enum source=static-fallback"*) : ;;
      *) die "self-test: forced-fallback run did NOT take the fallback branch — probe is a no-op" ;;
    esac
    echo "self-test: forced-fallback path PASS (out-of-tree child; enum source=static-fallback)"
  fi

  # Snapshot
  PRE_LINES=$(/usr/bin/wc -l < "$LOG_FILE" | /usr/bin/tr -d ' ')
  PRE_WRITE_LINES=$(/usr/bin/wc -l < "$WRITE_LOG" | /usr/bin/tr -d ' ')

  # Build & validate a test row
  TS_TEST="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  validate_ts_iso "$TS_TEST" || die "self-test: ts_iso format check failed"
  validate_subtype "decision" "scope-lock" || die "self-test: subtype validation failed"
  validate_subtype "decision" "cascade-sweep-block" || die "self-test: decision cascade-sweep-block subtype check failed"
  validate_subtype "decision" "delegation" || die "self-test: decision delegation subtype check failed"
  validate_subtype "decision" "decision-superseded" || die "self-test: decision decision-superseded subtype check failed"
  validate_subtype "self-repair" "retry" || die "self-test: self-repair subtype check failed"
  validate_subtype "iteration" "dt-eng-pass-2" || die "self-test: iteration prefix check failed"
  validate_subtype "test-run" "suite-pass" || die "self-test: test-run suite-pass subtype check failed"
  validate_subtype "test-run" "suite-fail" || die "self-test: test-run suite-fail subtype check failed"
  validate_subtype "test-run" "suite-skip" || die "self-test: test-run suite-skip subtype check failed"
  is_in_list "test-run" "$EVENT_TYPES" || die "self-test: test-run missing from EVENT_TYPES enum"
  validate_subtype "session-retro" "learning" || die "self-test: session-retro learning subtype check failed"
  validate_subtype "session-retro" "operator-feedback" || die "self-test: session-retro operator-feedback subtype check failed"
  validate_subtype "session-retro" "no-learning" || die "self-test: session-retro no-learning subtype check failed"
  is_in_list "session-retro" "$EVENT_TYPES" || die "self-test: session-retro missing from EVENT_TYPES enum"
  validate_actor "skill:session-retro" || die "self-test: actor 'skill:session-retro' check failed"
  validate_actor "hub" || die "self-test: actor 'hub' check failed"
  validate_actor "spoke:#1" || die "self-test: actor 'spoke:#N' check failed"
  validate_actor "skill:release-planner" || die "self-test: actor 'skill:NAME' check failed"
  validate_actor "operator" || die "self-test: actor 'operator' check failed"
  is_in_list "EXPENSIVE" "$REVERSIBILITY_VALUES" || die "self-test: reversibility enum check failed"
  is_in_list "resolved" "$OUTCOME_VALUES" || die "self-test: outcome enum check failed"

  # ── § 11.8 payload-label registry ────────────────────────────────────────
  # Report the SOURCE before asserting on it. The lockstep assertion below is
  # conditional on a successful schema parse, so an empty parse would silently
  # skip it and read as green — the false-negative this line exists to expose.
  echo "self-test: label source=$([[ -n "$_schema_labels" ]] && echo "schema-§11.8-data-driven" || echo static-fallback) ($(printf '%s\n' "$LABEL_SETS_LINES" | grep -c .) label sets)"
  # A READABLE schema that parses to nothing is the false-green case: the lockstep
  # assertion below would be skipped and the run would still report PASS. An
  # UNREADABLE schema is the legitimate degraded-availability path (the forced-
  # fallback child run exercises exactly that), so it is not an error.
  if [[ -r "$SCHEMA_FILE" && -z "$_schema_labels" ]]; then
    die "self-test: § 11.8 label parse returned nothing against a READABLE schema — the registry silently fell back, so the schema↔fallback lockstep would not have run"
  fi
  # BIDIRECTIONAL schema↔fallback assertion over the WHOLE label registry: a
  # one-sided edit to either surface fails here rather than shipping. This is the
  # check that would have caught the 5-label schema / 6-label tool drift.
  #
  # It asserts the registry as a TOKEN SET, not two hardcoded set names. The prior
  # form named `session-retro` and `release-synthesis` literally; once the registry
  # is keyed by the declared filter, `labels_for release-synthesis` (type-only)
  # returns "" on BOTH sides and that assertion passes VACUOUSLY — the same
  # false-green shape the readable-schema guard above exists to prevent. A
  # both-directions token comparison cannot go vacuous, and it drops the hardcoded
  # names along with the cascade liability they carried. `enum_tokens` is reused
  # verbatim: the label registry has the same `key<TAB>values` shape as the § 3
  # table it already flattens.
  if [[ -n "$_schema_labels" ]]; then
    _lbl_schema_tok="$(printf '%s\n' "$_schema_labels" | /usr/bin/sed 's/|/\t/' | enum_tokens)"
    _lbl_mirror_tok="$(printf '%s\n' "$_FALLBACK_LABEL_SETS" | enum_tokens)"
    _lbl_missing="$(LC_ALL=C /usr/bin/comm -23 <(printf '%s\n' "$_lbl_schema_tok") <(printf '%s\n' "$_lbl_mirror_tok"))"
    _lbl_extra="$(LC_ALL=C /usr/bin/comm -13 <(printf '%s\n' "$_lbl_schema_tok") <(printf '%s\n' "$_lbl_mirror_tok"))"
    if [[ -n "$_lbl_missing" || -n "$_lbl_extra" ]]; then
      echo "ERROR: self-test: § 11.8 <-> _FALLBACK_LABEL_SETS lockstep BROKEN" >&2
      if [[ -n "$_lbl_missing" ]]; then
        echo "  in § 11.8 but MISSING from the mirror:" >&2
        printf '    %s\n' $_lbl_missing >&2
      fi
      if [[ -n "$_lbl_extra" ]]; then
        echo "  in the mirror but ABSENT from § 11.8:" >&2
        printf '    %s\n' $_lbl_extra >&2
      fi
      echo "  § 11.8 and the mirror are a two-site obligation: both change in ONE commit." >&2
      exit 1
    fi
    echo "self-test: § 11.8 <-> mirror lockstep OK ($(printf '%s\n' "$_lbl_schema_tok" | grep -c .) tokens, both directions)"
  fi
  # `reason` must be recognized on a no-learning row — and asserting it through the
  # SUBTYPE form keeps the type-level fallback rung live rather than untested.
  is_in_list "reason" "$(labels_for session-retro no-learning)" \
    || die "self-test: 'reason' missing from the session-retro label set (no-learning rows carry it)"
  # Positive: a well-formed row of each grain validates.
  validate_payload_labels "session-retro" "learning" \
    "session:s1; source:friction; theme:over-building; domain:corpus-edit; learning:scope grew past the ask" \
    || die "self-test: well-formed session-retro payload rejected"
  validate_payload_labels "session-retro" "no-learning" "session:s6; reason:trivial-session" \
    || die "self-test: well-formed no-learning payload rejected"
  validate_payload_labels "release-synthesis" "learnings-triple" \
    "surprise: a; would-change: b; watch-for: c" \
    || die "self-test: well-formed release-synthesis payload rejected"
  # An event type that declares NO label set stays unvalidated (free-form keys).
  validate_payload_labels "decision" "scope-lock" "verdict:approved; ctx:anything-goes" \
    || die "self-test: undeclared-label-set event type must not be validated"
  # Free prose containing a colon is NOT a label (it does not open a segment).
  validate_payload_labels "session-retro" "learning" "theme:over-building; learning:the fix: do less" \
    || die "self-test: a colon inside free prose must not be read as a label"

  # ── (event_type, event_subtype) label scoping — the AC-2/AC-3 fixtures ──────
  # These two subtypes are declared in § 3 and required by the Stage-13 emit
  # table, but carry payload shapes their sibling learnings-triple does not.
  # Under event_type-only scoping they were structurally un-emittable: zero rows
  # across the log's entire history. § 11.8.1 now DECLARES both vocabularies, so
  # these two accepts no longer pass vacuously through the "no declared set"
  # short-circuit — they pass because the set resolves and the payload matches it.
  # Each accept is paired with a reject below; an accept without its paired
  # reject would not demonstrate that the registration binds anything.
  validate_payload_labels "release-synthesis" "qc4-05-result" \
    "invariant:AV-1; verdict:PASS; files:release/tools/append-pipeline-event.sh" \
    || die "self-test: a conforming qc4-05-result payload must emit — label scoping is not subtype-aware"
  validate_payload_labels "release-synthesis" "qc4-06-result" \
    "verdict:ATTAINED; outcome_excerpt:post-deploy main exhibits the AFTER state; evidence_anchor:release-plan-change-description" \
    || die "self-test: a conforming qc4-06-result payload must emit — label scoping is not subtype-aware"
  # The paired SPECIFICITY arms. A vocabulary that cannot reject an off-vocabulary
  # label has not bound the gate — before § 11.8.1 both of these PASSED, because
  # the pair resolved to no declared set and validation short-circuited.
  if ( validate_payload_labels "release-synthesis" "qc4-06-result" \
       "verdict:ATTAINED; mood:excited" ) 2>/dev/null; then
    die "self-test: an off-vocabulary label on qc4-06-result must be rejected — a registration that cannot fail has not bound the gate"
  fi
  if ( validate_payload_labels "release-synthesis" "qc4-05-result" \
       "invariant:AV-1; mood:excited" ) 2>/dev/null; then
    die "self-test: an off-vocabulary label on qc4-05-result must be rejected — a registration that cannot fail has not bound the gate"
  fi
  # Resolution-rung liveness: exact returns a set, type-level falls back, and an
  # undeclared subtype resolves to EMPTY (not validated). Asserting all three
  # rungs is what stops a partial implementation reading as green.
  [[ -n "$(labels_for release-synthesis learnings-triple)" ]] \
    || die "self-test: exact rung dead — release-synthesis/learnings-triple must resolve"
  [[ -n "$(labels_for release-synthesis qc4-06-result)" ]] \
    || die "self-test: qc4-06-result must resolve to its § 11.8.1 declared set"
  # THE CHARSET GUARD. `outcome_excerpt` is snake_case, and the registry parser's
  # token charset must be a superset of the write-side extractor's or it DROPS the
  # label silently — leaving `verdict` alone, after which the conforming fixture
  # above is rejected. The `-n` rung immediately above still passes on `verdict`
  # alone, so it cannot catch that; this assertion is the one that can.
  is_in_list "outcome_excerpt" "$(labels_for release-synthesis qc4-06-result)" \
    || die "self-test: 'outcome_excerpt' missing from the qc4-06-result set — the registry charset silently dropped a snake_case label"
  # EMPTY-RUNG REPLACEMENT. All three release-synthesis subtypes are now declared,
  # so the empty rung lost its only live assertion. Re-point it at a (type, subtype)
  # pair that declares no set; without this the rung silently drops out of coverage.
  [[ -z "$(labels_for decision scope-lock)" ]] \
    || die "self-test: empty rung dead — an undeclared (type, subtype) must resolve to NO set"

  # ── decision/decision-superseded — the supersession vocabulary ─────────────
  # A supersession is a JOIN between two decision IDs, so the row is worthless
  # unless BOTH ends are recognized. Sensitivity: the set resolves and a
  # conforming payload emits.
  [[ -n "$(labels_for decision decision-superseded)" ]] \
    || die "self-test: decision/decision-superseded must resolve to its § 11.8.1 declared set"
  # THE ARM THAT MATTERS. Without it, a future re-narrowing of the registry's
  # label charset drops `by` silently while the -n rung above still passes on
  # `superseded` alone — leaving a vocabulary that can name the retired decision
  # but not the one that retired it, which is the exact defect this subtype
  # exists to close. Same failure shape as the `outcome_excerpt` charset guard.
  is_in_list "by" "$(labels_for decision decision-superseded)" \
    || die "self-test: 'by' missing from the decision-superseded set — a supersession naming only ONE id is the defect this subtype exists to close"
  is_in_list "superseded" "$(labels_for decision decision-superseded)" \
    || die "self-test: 'superseded' missing from the decision-superseded set — the retired-id end of the join is gone"
  validate_payload_labels "decision" "decision-superseded" \
    "superseded:D-7; by:D-37; reason:band-expansion-retired" \
    || die "self-test: a conforming decision-superseded payload must emit"
  # The issue-keyed ID convention must emit too: the vocabulary is a join, not a
  # rename, and live data carries BOTH conventions.
  validate_payload_labels "decision" "decision-superseded" \
    "superseded:D-4767-Scope; by:D-4801-Scope; reason:scope-recut" \
    || die "self-test: an issue-keyed decision id must emit — the vocabulary joins ids, it does not canonicalize them"
  # THE `ms:` ARM. Free-form decision subtypes open their payload with `ms:#N;`
  # per the playbook's § 4a.2 habit. This subtype declares a CLOSED vocabulary,
  # so that habit must be REJECTED here rather than silently tolerated — the two
  # conventions cannot both hold, and the vocabulary is the one with teeth. Pins
  # the decision so a future author cannot re-add `ms:` to the convention text
  # without this arm failing.
  if ( validate_payload_labels "decision" "decision-superseded" \
       "ms:#251; superseded:D-7; by:D-37; reason:x" ) 2>/dev/null; then
    die "self-test: an 'ms:' prefix on decision-superseded must be rejected — the declared vocabulary is closed, and a row written to the free-form habit does not emit"
  fi
  # Specificity: an off-vocabulary label must be REJECTED. A registration that
  # cannot fail has not bound the gate.
  if ( validate_payload_labels "decision" "decision-superseded" \
       "superseded:D-7; mood:relieved" ) 2>/dev/null; then
    die "self-test: an off-vocabulary label on decision-superseded must be rejected — a registration that cannot fail has not bound the gate"
  fi
  # SIBLING NON-REGRESSION. Registering ONE decision subtype must not bind the
  # other 21. `decision` declares no type-level set, so every sibling must still
  # resolve EMPTY and stay free-form; if this ever fails, an exact-pair
  # registration has leaked up to the type rung and silently gated 21 subtypes.
  [[ -z "$(labels_for decision d-class)" ]] \
    || die "self-test: registering decision/decision-superseded must not bind sibling decision subtypes"
  validate_payload_labels "decision" "d-class" "verdict:approved; anything:goes" \
    || die "self-test: sibling decision subtypes must stay free-form after the exact-pair registration"
  [[ "$(labels_for session-retro learning)" == "$(labels_for session-retro)" ]] \
    || die "self-test: type-level fallback rung dead — session-retro/<subtype> must fall back to the type set"

  # Negative tests
  # THE DT-2 GUARD: an unrecognized label must be rejected at emit time.
  if ( validate_payload_labels "session-retro" "learning" \
       "session:s1; theme:over-building; mood:excited; domain:corpus-edit" ) 2>/dev/null; then
    die "self-test: unrecognized payload label 'mood:' must be rejected"
  fi
  # THE PA-5 GUARD: theme: on a no-learning row is forbidden by enforcement.
  if ( validate_payload_labels "session-retro" "no-learning" \
       "session:s6; reason:trivial; theme:over-building" ) 2>/dev/null; then
    die "self-test: 'theme:' on a no-learning row must be rejected"
  fi
  if ( validate_payload_labels "release-synthesis" "learnings-triple" \
       "surprise: a; mood: b" ) 2>/dev/null; then
    die "self-test: unrecognized label on release-synthesis must be rejected"
  fi
  # THE MUTATION PROOF (AC-3). This reject and the two qc4 ACCEPTS above are
  # COMPLEMENTARY, and no single-scope implementation satisfies all three:
  #   · event_type-only scoping (the defect) fails the two accepts;
  #   · union-of-all-subtypes scoping ALSO fails the two accepts on the
  #     CURRENT registry — learnings-triple is release-synthesis's only
  #     DECLARED subtype, so the union is exactly its set; that same identity
  #     is why it passes this reject;
  #   · dropping the release-synthesis gate entirely fails this reject.
  # `verdict:` is the token that discriminates a union with something to widen
  # INTO: it appears in both qc4 accept payloads above, and § 11.8.1 now
  # declares both qc4 label sets, so a union-of-all-subtypes scoping would
  # carry `verdict` and ACCEPT it here, while the `mood:` arm above still
  # rejects. That asymmetry is LIVE, not latent — the two arms are no longer
  # symmetric: `verdict:` is ACCEPTED on the qc4 subtypes (their own declared
  # sets, asserted above) and must still be REJECTED on learnings-triple. This
  # reject is therefore strictly sharper than before: it discriminates union
  # scoping on live evidence rather than latently.
  # Breaking (event_type, event_subtype) resolution therefore fails this test
  # by construction, with no hand-edit required to demonstrate it.
  if ( validate_payload_labels "release-synthesis" "learnings-triple" \
       "surprise: a; verdict: ATTAINED" ) 2>/dev/null; then
    die "self-test: 'verdict:' must still be REJECTED on learnings-triple — the exact rung must bind, not widen"
  fi

  if validate_subtype "decision" "bogus-subtype" 2>/dev/null; then
    die "self-test: subtype rejection check failed (bogus accepted)"
  fi
  if validate_subtype "test-run" "suite-bogus" 2>/dev/null; then
    die "self-test: test-run subtype rejection check failed (suite-bogus accepted)"
  fi
  # Guards the § 3 enum against prose leakage: the session-retro row's col-3
  # parenthetical names the decision-anchored delta path. parse_schema_enum no
  # longer reads parenthetical spans, so a backtick around that name there is
  # inert; this arm holds the row's remaining exposure — the same name
  # backticked OUTSIDE a parenthetical, or the parenthesis left unbalanced.
  if validate_subtype "session-retro" "recommendation-choice-delta" 2>/dev/null; then
    die "self-test: session-retro subtype rejection check failed (prose token leaked into the § 3 enum)"
  fi
  if validate_subtype "bogus-type" "anything" 2>/dev/null; then
    die "self-test: unknown event_type rejection check failed (bogus-type accepted)"
  fi
  if validate_actor "bogus" 2>/dev/null; then
    die "self-test: actor rejection check failed (bogus accepted)"
  fi

  # ─── Release join key (§ 2a) — a DISCRIMINATING control, not a smoke test ──
  # Two sensitivity arms (a value that MUST be rejected) and two specificity
  # arms (a value that MUST be accepted). A guard asserted only on its
  # rejections would still pass while false-rejecting every real slug; the
  # acceptance arms are what make this a control rather than a demonstration.
  [[ "$_APE_HAVE_GRAMMAR" -eq 1 ]] \
    || die "self-test: version-grammar.sh not sourced — the join-key guard would fail closed at emit; every assertion below would be vacuous"
  # Liveness: the guard must delegate to the SSOT, not to a local copy.
  declare -F version_canonical >/dev/null \
    || die "self-test: version_canonical is not in scope — the join-key guard is not sourcing the grammar SSOT"
  # Capture the guard's status without tripping `set -e` on its rejection path
  # (a bare non-zero statement would abort the run silently).
  _vk_rc() { local rc=0; validate_version_key "$1" || rc=$?; printf '%s' "$rc"; }
  # (A) sensitivity — a canonical release version is rejected.
  [[ "$(_vk_rc "v4.07")" -eq 1 ]] \
    || die "self-test: 'v4.07' (a release version) must be rejected as a join key"
  [[ "$(_vk_rc "v1.07.3")" -eq 1 ]] \
    || die "self-test: 'v1.07.3' (a three-component version) must be rejected as a join key"
  # (B) sensitivity — an unresolved substitution token is rejected.
  [[ "$(_vk_rc '{{RELEASE_VERSION}}')" -eq 2 ]] \
    || die "self-test: an unresolved '{{...}}' token must be rejected as a join key"
  # (C) specificity — a real milestone slug is accepted.
  validate_version_key "version-binding-lifecycle" \
    || die "self-test: a milestone slug must be ACCEPTED as the join key"
  # (D) specificity, near-miss — a LEADING-DIGIT slug is accepted. A sloppier
  # predicate (unanchored, or a positive lowercase-kebab grammar) catches this
  # one; the shipped slug set contains it, so a false rejection here is a
  # production outage rather than a test failure.
  validate_version_key "103-skill-suite-conformance-and-usability-ac" \
    || die "self-test: a leading-digit milestone slug must be ACCEPTED as the join key"
  validate_version_key "01-FNH-qa-change-release-hardening" \
    || die "self-test: an uppercase-segment milestone slug must be ACCEPTED as the join key"
  # (E) the reserved release-less sentinel is accepted; a synthesized
  # version-shaped placeholder is not — that distinction is the whole point.
  validate_version_key "$VERSION_KEY_NONE" \
    || die "self-test: the reserved '$VERSION_KEY_NONE' sentinel must be ACCEPTED"
  [[ "$(_vk_rc "v0.0.0")" -eq 1 ]] \
    || die "self-test: 'v0.0.0' (a synthesized version-shaped placeholder) must be rejected"
  # (F) CR/whitespace-carrying value must not slip past the anchored match.
  [[ "$(_vk_rc "$(printf 'v4.07\r')")" -eq 1 ]] \
    || die "self-test: a CR-carrying version value must still be rejected (trim before match)"
  echo "self-test: § 2a release join-key guard OK (2 reject arms + 5 accept arms + CR-trim; grammar SOURCED from version-grammar.sh)"

  # ─── Row-identity rules — the stage-4 delegation subject grain ───────────
  # REJECT list (sensitivity): each shape MUST die. ACCEPT list (specificity):
  # every (stage, subject-grain) pair a decision/delegation row carries in the live
  # log, plus every stage-4 decision sibling subtype the live log carries with a
  # non-milestone subject, plus one other event type at stage 4. Each MUST pass:
  # this gate runs at EVERY emitter, so a false rejection is a lost row mid-release,
  # not a failed test. Both counts are asserted, so an empty or truncated list
  # cannot pass vacuously. Fields are space-separated; the subject is the rest of
  # the line (one live subject is free text). Every call passes actor operator: the
  # arms that read the actor are the scope-lock arm, whose one line here is the
  # operator's Stage-4 plan approval, and the Stage-9 verdict arm, which no line here
  # reaches; their own arms are in the blocks below.
  _ri_n=0
  while IFS=' ' read -r _ri_st _ri_et _ri_es _ri_sj; do
    [[ -n "$_ri_st" ]] || continue
    if ( validate_row_identity "$_ri_st" "$_ri_et" "$_ri_es" "$_ri_sj" operator ) 2>/dev/null; then
      die "self-test: row-identity — stage $_ri_st $_ri_et/$_ri_es with subject '$_ri_sj' must be REJECTED"
    fi
    _ri_n=$((_ri_n + 1))
  done <<'RI_REJECT'
4 decision delegation sub-task:#1
4 decision delegation issue:#1
4 decision delegation #1
4 decision delegation milestone:341
4 decision delegation milestone:#
04 decision delegation sub-task:#1
RI_REJECT
  [[ "$_ri_n" -eq 6 ]] || die "self-test: row-identity reject list ran $_ri_n arms, expected 6"
  # A padded subject is asserted outside the list: a trailing space does not
  # survive a heredoc line reliably, and the arm pins the untrimmed match.
  if ( validate_row_identity 4 decision delegation 'milestone:#341 ' ) 2>/dev/null; then
    die "self-test: row-identity — a padded milestone subject must be REJECTED (matched as written, untrimmed)"
  fi
  _ri_n=0
  while IFS=' ' read -r _ri_st _ri_et _ri_es _ri_sj; do
    [[ -n "$_ri_st" ]] || continue
    ( validate_row_identity "$_ri_st" "$_ri_et" "$_ri_es" "$_ri_sj" operator ) 2>/dev/null \
      || die "self-test: row-identity — stage $_ri_st $_ri_et/$_ri_es with subject '$_ri_sj' is a legitimate emitter shape and must be ACCEPTED"
    _ri_n=$((_ri_n + 1))
  done <<'RI_ACCEPT'
4 decision delegation milestone:#341
5 decision delegation issue:#1
5 decision delegation milestone:#341
5 decision delegation sub-task:#1
6 decision delegation issue:#1
6 decision delegation milestone:#341
6 decision delegation sub-task:#1
6 decision delegation mainline-sync free-text subject
7 decision delegation issue:#1
7 decision delegation milestone:#341
8 decision delegation #1
8 decision delegation issue:#1
8 decision delegation milestone:#341
9 decision delegation #1
9 decision delegation milestone:#341
9 decision delegation release:telemetry-is-computable
9 decision delegation sub-task:#1
12 decision delegation issue:#1
12 decision delegation milestone:#341
12 decision delegation release:telemetry-is-computable
12 decision delegation sub-task:#1
13 decision delegation release:telemetry-is-computable
13 decision delegation sub-task:#1
4 decision d-class sub-task:#1
4 decision action-item-opened issue:#1
4 decision action-item-opened sub-task:#1
4 decision action-item-resolved issue:#1
4 decision action-item-resolved sub-task:#1
4 decision action-item-started sub-task:#1
4 decision empirical-verification-finding issue:#1
4 decision empirical-verification-finding sub-task:#1
4 decision recommendation-choice-delta issue:#1
4 decision scope-lock issue:#1
4 decision approval-deferred issue:#1
4 decision a7-bundle-amend issue:#1
4 decision decision-superseded issue:#1
4 re-review phase-a0-row issue:#1
RI_ACCEPT
  [[ "$_ri_n" -eq 37 ]] || die "self-test: row-identity accept list ran $_ri_n arms, expected 37"
  # End-to-end wiring: the rule must fire on the WRITE PATH, not only in the
  # function. A --dry-run child runs every validator and exits before any append,
  # so a missing call site fails here even though every arm above still passes.
  _ri_e2e() { /bin/bash "${BASH_SOURCE[0]}" --dry-run --version selftest-sentinel-release \
      --stage 4 --event-type decision --event-subtype delegation --actor hub \
      --subject "$1" --reversibility CHEAP --outcome resolved --payload 'ms:#1; chose:spoke' 2>&1; }
  if _ri_out="$(_ri_e2e 'sub-task:#1')"; then
    die "self-test: row-identity — a --dry-run emit of a stage-4 delegation keyed sub-task:#1 exited 0; the rule is not wired into the write path"
  fi
  case "$_ri_out" in
    *"Row identity:"*) : ;;
    *) die "self-test: row-identity — the sub-task:#1 emit failed, but not on the row-identity rule: $_ri_out" ;;
  esac
  _ri_out="$(_ri_e2e 'milestone:#1')" \
    || die "self-test: row-identity — a --dry-run emit of a stage-4 delegation keyed milestone:#1 was rejected: $_ri_out"
  case "$_ri_out" in
    *"[DRY-RUN] would append row:"*) : ;;
    *) die "self-test: row-identity — the milestone:#1 control did not reach the append step: $_ri_out" ;;
  esac
  echo "self-test: row-identity rules OK (6 listed + 1 padded reject arms; 37 accept arms: every live decision/delegation (stage, subject) shape and every live stage-4 decision sibling subtype; write-path wiring: a sub-task-keyed dry-run emit is refused, the milestone-keyed control reaches the append step)"

  # ─── Row-identity rules — the stage-4 card disposition ───────────────────
  # REJECT (sensitivity): no segment, an unknown or wrong-case value, two segments,
  # a second segment whose label differs only in letter case (the plan-survival
  # reader matches the label case-insensitively, so it counts toward the one), a
  # lone segment with a wrong-case label, the token inside another label. ACCEPT
  # (specificity): both values, any position and spacing, and d-class shapes the
  # rule does not govern. The payload is the rest of the line. Both counts are
  # asserted.
  _cd_n=0
  while IFS=' ' read -r _cd_st _cd_et _cd_es _cd_sj _cd_pl; do
    [[ -n "$_cd_st" ]] || continue
    if ( validate_row_identity "$_cd_st" "$_cd_et" "$_cd_es" "$_cd_sj" operator "$_cd_pl" ) 2>/dev/null; then
      die "self-test: card-disposition — stage $_cd_st $_cd_et/$_cd_es on '$_cd_sj' with payload '$_cd_pl' must be REJECTED"
    fi
    _cd_n=$((_cd_n + 1))
  done <<'CD_REJECT'
4 decision d-class issue:#1 ms:#1; d:Plan-Approval
4 decision d-class #1 ms:#1; d:D-1-Scope; chose:narrow
04 decision d-class issue:#1 ms:#1; d:Plan-Approval
4 decision d-class issue:#1 ms:#1; card-disposition:deferred
4 decision d-class issue:#1 ms:#1; card-disposition:Carried
4 decision d-class issue:#1 ms:#1; card-disposition:carried; card-disposition:removed
4 decision d-class issue:#1 ms:#1; card-disposition:carried; Card-Disposition:removed
4 decision d-class issue:#1 ms:#1; Card-Disposition:removed
4 decision d-class issue:#1 ms:#1; note:card-disposition:carried was the proposal
CD_REJECT
  [[ "$_cd_n" -eq 9 ]] || die "self-test: card-disposition reject list ran $_cd_n arms, expected 9"
  _cd_n=0
  while IFS=' ' read -r _cd_st _cd_et _cd_es _cd_sj _cd_pl; do
    [[ -n "$_cd_st" ]] || continue
    ( validate_row_identity "$_cd_st" "$_cd_et" "$_cd_es" "$_cd_sj" operator "$_cd_pl" ) 2>/dev/null \
      || die "self-test: card-disposition — stage $_cd_st $_cd_et/$_cd_es on '$_cd_sj' with payload '$_cd_pl' must be ACCEPTED"
    _cd_n=$((_cd_n + 1))
  done <<'CD_ACCEPT'
4 decision d-class issue:#1 ms:#1; d:Plan-Approval; card-disposition:carried
4 decision d-class issue:#1 ms:#1; d:Plan-Approval; card-disposition:removed
4 decision d-class #1 card-disposition:removed; ms:#1
4 decision d-class issue:#1 ms:#1;   card-disposition:   carried
4 decision d-class milestone:#341 ms:#341; d:D-Scope; chose:split
4 decision d-class sub-task:#1 ms:#341; d:process-decision
5 decision d-class issue:#1 ms:#341; d:D-5-Design
12 decision d-class milestone:#341 ms:#341; d:version-claim; claimed:v9.99
4 decision scope-lock milestone:#341 ms:#341; d:Plan-Approval
4 decision recommendation-choice-delta issue:#1 ms:#1; rec:a; chose:a; delta:aligned; via:hub-d-gate
CD_ACCEPT
  [[ "$_cd_n" -eq 10 ]] || die "self-test: card-disposition accept list ran $_cd_n arms, expected 10"
  # Padded subjects are asserted outside the lists: a trailing space does not survive a
  # heredoc line reliably. The card grain is recognized on the TRIMMED subject, the way
  # the plan-survival reader reads a subject, so padding cannot take a card row out of
  # the rule; the padded spelling is then refused, with or without a valid disposition,
  # because the awk-based readers keep the padding. A padded NON-card subject is not a
  # card on either side and stays ungoverned.
  for _cd_sj in 'issue:#1 ' ' #1' $'issue:#1\t'; do
    if ( validate_row_identity 4 decision d-class "$_cd_sj" operator 'ms:#1; d:Plan-Approval' ) 2>/dev/null; then
      die "self-test: card-disposition — a padded card subject '$_cd_sj' with no disposition must be REJECTED (the card is recognized on the trimmed subject)"
    fi
    if ( validate_row_identity 4 decision d-class "$_cd_sj" operator 'ms:#1; card-disposition:carried' ) 2>/dev/null; then
      die "self-test: card-disposition — a padded card subject '$_cd_sj' must be REJECTED even with a valid disposition (readers disagree on padding)"
    fi
  done
  ( validate_row_identity 4 decision d-class 'sub-task:#1 ' operator 'ms:#1; d:process-decision' ) 2>/dev/null \
    || die "self-test: card-disposition — a padded NON-card subject is not governed by this rule and must be ACCEPTED"
  _cd_e2e() { /bin/bash "${BASH_SOURCE[0]}" --dry-run --version selftest-sentinel-release \
      --stage 4 --event-type decision --event-subtype d-class --actor operator \
      --subject 'issue:#1' --reversibility CHEAP --outcome resolved --payload "$1" 2>&1; }
  if _cd_out="$(_cd_e2e 'ms:#1; d:Plan-Approval')"; then
    die "self-test: card-disposition — a --dry-run emit of a stage-4 d-class row on issue:#1 with no disposition exited 0; the rule is not wired"
  fi
  case "$_cd_out" in
    *"Row identity:"*) : ;;
    *) die "self-test: card-disposition — the no-disposition emit failed, but not on the row-identity rule: $_cd_out" ;;
  esac
  _cd_out="$(_cd_e2e 'ms:#1; d:Plan-Approval; card-disposition:carried')" \
    || die "self-test: card-disposition — the carried control was rejected (is the payload passed to validate_row_identity?): $_cd_out"
  case "$_cd_out" in
    *"[DRY-RUN] would append row:"*) : ;;
    *) die "self-test: card-disposition — the carried control did not reach the append step: $_cd_out" ;;
  esac
  # The padded-subject wiring arm: the shape a padded emit actually takes on the write path.
  if _cd_out="$(/bin/bash "${BASH_SOURCE[0]}" --dry-run --version selftest-sentinel-release \
      --stage 4 --event-type decision --event-subtype d-class --actor operator \
      --subject 'issue:#1 ' --reversibility CHEAP --outcome resolved --payload 'ms:#1; d:Plan-Approval' 2>&1)"; then
    die "self-test: card-disposition — a --dry-run emit of a stage-4 d-class row on a PADDED card subject with no disposition exited 0; the card must be recognized on the trimmed subject"
  fi
  case "$_cd_out" in
    *"Row identity:"*) : ;;
    *) die "self-test: card-disposition — the padded-subject emit failed, but not on the row-identity rule: $_cd_out" ;;
  esac
  echo "self-test: card-disposition rule OK (9 reject / 10 accept arms; 6 padded-card-subject reject arms and 1 padded non-card accept arm; write-path wiring: a no-disposition card row and a padded card row refused, the carried control reaches the append step)"

  # ─── Row-identity rules — the scope-lock identity ────────────────────────
  # REJECT (sensitivity): every off-contract live shape — a lock at a stage before
  # the plan gate or after the Collective Review, and a hub- or spoke-actored lock
  # at stage 4 or 5 — plus a call with no actor. ACCEPT (specificity): the two
  # gates' own shapes, the zero-padded stages the stage check admits, and the
  # scope-change rows a post-lock change is written as, plus other decision
  # subtypes at a rejected stage (the arm is keyed on the pair, never on the stage
  # or actor alone). Both counts are asserted.
  _sl_n=0
  while IFS=' ' read -r _sl_st _sl_ac; do
    [[ -n "$_sl_st" ]] || continue
    if ( validate_row_identity "$_sl_st" decision scope-lock "milestone:#1" "$_sl_ac" ) 2>/dev/null; then
      die "self-test: scope-lock identity — decision/scope-lock at stage $_sl_st by $_sl_ac must be REJECTED"
    fi
    _sl_n=$((_sl_n + 1))
  done <<'SL_REJECT'
2 operator
3 operator
6 operator
7 operator
8 operator
9 operator
12 operator
13 operator
4 hub
5 hub
5 spoke:#1
SL_REJECT
  [[ "$_sl_n" -eq 11 ]] || die "self-test: scope-lock identity reject list ran $_sl_n arms, expected 11"
  if ( validate_row_identity 5 decision scope-lock "milestone:#1" ) 2>/dev/null; then
    die "self-test: scope-lock identity — a call with no actor must be REJECTED (the arm fails closed)"
  fi
  _sl_n=0
  while IFS=' ' read -r _sl_st _sl_et _sl_es _sl_ac; do
    [[ -n "$_sl_st" ]] || continue
    ( validate_row_identity "$_sl_st" "$_sl_et" "$_sl_es" "milestone:#1" "$_sl_ac" ) 2>/dev/null \
      || die "self-test: scope-lock identity — stage $_sl_st $_sl_et/$_sl_es by $_sl_ac must be ACCEPTED"
    _sl_n=$((_sl_n + 1))
  done <<'SL_ACCEPT'
4 decision scope-lock operator
5 decision scope-lock operator
04 decision scope-lock operator
05 decision scope-lock operator
6 scope-change tier-2-scope-change operator
7 scope-change tier-1-adjust hub
9 scope-change tier-3-plan-rejection operator
6 decision d-class operator
7 decision a7-bundle-amend hub
SL_ACCEPT
  [[ "$_sl_n" -eq 9 ]] || die "self-test: scope-lock identity accept list ran $_sl_n arms, expected 9"
  _sl_e2e() { /bin/bash "${BASH_SOURCE[0]}" --dry-run --version selftest-sentinel-release \
      --stage "$1" --event-type decision --event-subtype scope-lock --actor "$2" \
      --subject 'milestone:#1' --reversibility MODERATE --outcome resolved --payload 'ms:#1; verdict:approved' 2>&1; }
  if _sl_out="$(_sl_e2e 6 operator)"; then
    die "self-test: scope-lock identity — a --dry-run emit of a stage-6 scope-lock exited 0; the rule is not wired"
  fi
  case "$_sl_out" in
    *"Row identity:"*) : ;;
    *) die "self-test: scope-lock identity — the stage-6 lock failed, but not on the row-identity rule: $_sl_out" ;;
  esac
  _sl_out="$(_sl_e2e 5 operator)" \
    || die "self-test: scope-lock identity — the stage-5 operator lock was rejected (is the actor passed to validate_row_identity?): $_sl_out"
  case "$_sl_out" in
    *"[DRY-RUN] would append row:"*) : ;;
    *) die "self-test: scope-lock identity — the stage-5 operator lock did not reach the append step: $_sl_out" ;;
  esac
  echo "self-test: scope-lock identity rule OK (11 listed + 1 no-actor reject arms / 9 accept arms; write-path wiring: a stage-6 lock refused, the stage-5 operator lock reaches the append step)"

  # ─── Row-identity rules — the Stage-9 verdict identity ───────────────────
  # REJECT (sensitivity): every live off-identity shape of the two Stage-9 verdict
  # subtypes, spoke- and skill-actored rows at stage 9, a zero-padded stage, and a call
  # with no actor. ACCEPT (specificity): the legitimate shape of each subtype, and other
  # subtypes and classes at the rejected shapes — the arm is keyed on the (type,
  # subtype) pair, never on the stage or actor alone. Both counts are asserted.
  _go_n=0
  while IFS=' ' read -r _go_es _go_st _go_ac; do
    [[ -n "$_go_es" ]] || continue
    if ( validate_row_identity "$_go_st" gate-outcome "$_go_es" "milestone:#1" "$_go_ac" ) 2>/dev/null; then
      die "self-test: Stage-9 verdict identity — gate-outcome/$_go_es at stage $_go_st by $_go_ac must be REJECTED"
    fi
    _go_n=$((_go_n + 1))
  done <<'GO_REJECT'
plan-review-go 4 operator
plan-review-go 5 operator
plan-review-go 5 hub
plan-review-go 7 hub
plan-review-go 8 hub
plan-review-go 9 hub
plan-review-go 12 operator
plan-review-go 12 hub
plan-review-go 13 operator
plan-review-go 13 hub
plan-review-go 9 spoke:#1
plan-review-go 9 skill:release-hub
plan-review-go 09 operator
plan-review-no-go 8 hub
plan-review-no-go 9 hub
plan-review-no-go 12 operator
GO_REJECT
  [[ "$_go_n" -eq 16 ]] || die "self-test: Stage-9 verdict identity reject list ran $_go_n arms, expected 16"
  for _go_es in plan-review-go plan-review-no-go; do
    if ( validate_row_identity 9 gate-outcome "$_go_es" "milestone:#1" ) 2>/dev/null; then
      die "self-test: Stage-9 verdict identity — a gate-outcome/$_go_es call with no actor must be REJECTED (the arm fails closed)"
    fi
  done
  _go_n=0
  while IFS=' ' read -r _go_st _go_et _go_es _go_ac; do
    [[ -n "$_go_st" ]] || continue
    ( validate_row_identity "$_go_st" "$_go_et" "$_go_es" "milestone:#1" "$_go_ac" ) 2>/dev/null \
      || die "self-test: Stage-9 verdict identity — stage $_go_st $_go_et/$_go_es by $_go_ac must be ACCEPTED"
    _go_n=$((_go_n + 1))
  done <<'GO_ACCEPT'
9 gate-outcome plan-review-go operator
9 gate-outcome plan-review-no-go operator
9 gate-outcome plan-review-readiness-scan hub
9 gate-outcome goal-conformance hub
7 gate-outcome dt-pass hub
7 gate-outcome dt-conditional-pass spoke:#1
7 gate-outcome dt-return hub
8 gate-outcome qa-acceptance hub
8 gate-outcome qa-rejection spoke:#1
6 gate-outcome g1-g2 hub
12 gate-outcome g3-release-readiness operator
4 decision scope-lock operator
5 decision scope-lock operator
12 decision d-class operator
13 decision action-item-resolved operator
GO_ACCEPT
  [[ "$_go_n" -eq 15 ]] || die "self-test: Stage-9 verdict identity accept list ran $_go_n arms, expected 15"
  # Write-path wiring: the rule fires on the write path, not only in the function.
  _go_e2e() { /bin/bash "${BASH_SOURCE[0]}" --dry-run --version selftest-sentinel-release \
      --stage "$2" --event-type gate-outcome --event-subtype "$1" --actor "$3" \
      --subject 'milestone:#1' --reversibility MODERATE --outcome resolved --payload 'ms:#1; verdict:self-test' 2>&1; }
  for _go_case in 'plan-review-go 7 hub' 'plan-review-no-go 8 hub'; do
    read -r _go_es _go_st _go_ac <<<"$_go_case"
    if _go_out="$(_go_e2e "$_go_es" "$_go_st" "$_go_ac")"; then
      die "self-test: Stage-9 verdict identity — a stage-$_go_st $_go_ac $_go_es dry-run exited 0; the rule is not wired"
    fi
    case "$_go_out" in
      *"Row identity:"*) : ;;
      *) die "self-test: Stage-9 verdict identity — the stage-$_go_st $_go_ac $_go_es emit failed on another rule: $_go_out" ;;
    esac
  done
  for _go_es in plan-review-go plan-review-no-go; do
    _go_out="$(_go_e2e "$_go_es" 9 operator)" \
      || die "self-test: Stage-9 verdict identity — the stage-9 operator $_go_es was rejected (is the actor passed to validate_row_identity?): $_go_out"
    case "$_go_out" in
      *"[DRY-RUN] would append row:"*) : ;;
      *) die "self-test: Stage-9 verdict identity — the stage-9 operator $_go_es did not reach the append step: $_go_out" ;;
    esac
  done
  echo "self-test: Stage-9 verdict identity rule OK (16 listed + 2 no-actor reject arms / 15 accept arms; write-path wiring: a stage-7 hub GO and a stage-8 hub NO-GO refused, the stage-9 operator GO and NO-GO reach the append step)"

  # ─── Payload row-integrity: positive (multi-value) ───
  _pi_ok() { case "$1" in *$'\n'*|*$'\r'*) return 1;; esac
             case "$1 |" in *" | "*) return 1;; esac
             case "${1//\\|/}" in *"|"*) return 1;; esac; return 0; }
  _pi_ok 'triggers:[T1\|T2\|T3]; files_swept:4; verdict:UPDATE' \
    || die "self-test: escaped multi-value payload rejected (§ 4.3a positive case)"
  _pi_ok 'projects_to:calibration-data.md; verdict:Approved' \
    || die "self-test: pipe-free payload rejected"
  # Pins the delegation convention's RUNTIME form (single-valued, per § 3). The
  # source issue proposed documenting it as `chose:{spoke|hub-direct}` — a form
  # the bare-pipe guard below rejects. Emitting the documented example must work.
  _pi_ok 'chose:spoke; why:x; quota:PROCEED' \
    || die "self-test: delegation payload convention rejected"
  # ─── Payload row-integrity: negative (malformed) ───
  if _pi_ok 'triggers:[T1 | T2]';  then die "self-test: space-delimited pipe accepted (delimiter)"; fi
  if _pi_ok 'triggers:[T1] |';     then die "self-test: trailing ' |' accepted (row-junction split)"; fi
  if _pi_ok 'triggers:[T1|T2]';    then die "self-test: bare pipe accepted (reserved)"; fi
  if _pi_ok "$(printf 'a\nb')";    then die "self-test: newline payload accepted"; fi
  # ─── Arity invariant (the predicate's reason for existing) ───
  # Asserts the INVARIANT, not merely the predicate: a future edit that drifts
  # the predicate away from the delimiter contract fails here rather than
  # shipping green.
  _arity() { printf '%s\n' "| t | v | 5 | decision | scope-lock | hub | #1 | CHEAP | resolved | $1 |" \
             | /usr/bin/awk -F ' \\| ' '{print NF}'; }
  [[ "$(_arity 'triggers:[T1\|T2\|T3]')" -eq 10 ]] || die "self-test: escaped payload broke row arity"
  [[ "$(_arity 'triggers:[T1 | T2]')"    -eq 11 ]] || die "self-test: arity oracle miscalibrated"

  # Append a sentinel row to the PRIVATE TEMP COPY. The key is SLUG-shaped: the
  # fixture must not model the version-shaped form § 2a forbids, or the tool's
  # own test data teaches the defect the tool now rejects.
  #
  # NO REVERT (S-2). There is nothing to revert: LOG_FILE and WRITE_LOG were
  # redirected to a private temp instance above, and the temp dir is discarded by
  # the EXIT trap. The delta predicate below survives unchanged (S-3) and is now
  # STRONGER than it was: against a private copy the delta is deterministic,
  # whereas against the shared live log a concurrent append made `+1` a race the
  # old code resolved by DESTROYING the other writer's row.
  TEST_ROW="| ${TS_TEST} | selftest-sentinel-release | 5 | decision | scope-lock | hub | sub-task:#1 | CHEAP | resolved | selftest-row;temp-copy-only |"
  TEST_WRITE_LINE="${TS_TEST}	selftest-sha	hub	decision:scope-lock"

  printf '%s\n' "$TEST_ROW" >> "$LOG_FILE"
  printf '%s\n' "$TEST_WRITE_LINE" >> "$WRITE_LOG"

  POST_LINES=$(/usr/bin/wc -l < "$LOG_FILE" | /usr/bin/tr -d ' ')
  if [[ "$POST_LINES" -ne $((PRE_LINES + 1)) ]]; then
    die "self-test: append produced unexpected line count delta on the temp copy (expected +1, got $((POST_LINES - PRE_LINES)))"
  fi
  POST_WRITE_LINES=$(/usr/bin/wc -l < "$WRITE_LOG" | /usr/bin/tr -d ' ')
  if [[ "$POST_WRITE_LINES" -ne $((PRE_WRITE_LINES + 1)) ]]; then
    die "self-test: write-log append produced unexpected line count delta on the temp copy (expected +1, got $((POST_WRITE_LINES - PRE_WRITE_LINES)))"
  fi

  # ── LIVE-LOG INTEGRITY GUARD, re-checked (the #6116 regression guard) ─────
  # Every byte the live log held at entry must still be there, in order. This
  # arm is what fails if anyone ever re-introduces a revert-by-truncation: the
  # old code shortened this file, and `cmp` sees that. Concurrent appends are
  # invisible to it by construction (they land past line N), so the guard cannot
  # go flaky — it can only catch destruction.
  if [[ -f "$_live_log" ]]; then
    _live_now_lines=$(/usr/bin/wc -l < "$_live_log" | /usr/bin/tr -d ' ')
    if [[ "$_live_now_lines" -lt "$_live_head_lines" ]]; then
      die "self-test: THE LIVE LOG SHRANK during the self-test ($_live_head_lines -> $_live_now_lines lines) — rows were destroyed (#6116)"
    fi
    /usr/bin/head -n "$_live_head_lines" "$_live_log" \
      | /usr/bin/cmp -s - "$_guard_tmp/live-head-before" \
      || die "self-test: the live log's committed rows CHANGED during the self-test — an in-place rewrite or truncation occurred (#6116)"
    echo "self-test: live-log integrity guard OK ($_live_head_lines committed rows byte-identical; $((_live_now_lines - _live_head_lines)) concurrent append(s) observed and preserved)"
  else
    echo "self-test: live-log integrity guard N/A (no live log on this instance) — EXPLICIT zero-state, not a silent pass"
  fi

  echo "self-test: PASS"
  echo "  schema enums validated (event_type, event_subtype, actor, reversibility, outcome)"
  echo "  § 11.8 payload labels validated (schema<->fallback lockstep; unrecognized label rejected)"
  echo "  no-learning rows reject 'theme:' by enforcement; undeclared-label-set types stay free-form"
  echo "  § 2a release join key enforced: version-grammar values + unresolved tokens rejected, slugs accepted"
  echo "  row-identity rules enforced: a stage-4 decision/delegation row must carry a milestone:#N subject; a stage-4 decision/d-class row on a card must carry exactly one card-disposition:carried or card-disposition:removed segment"
  echo "  row-identity rules enforced: a decision/scope-lock row must carry stage 4 or 5 and actor operator"
  echo "  row-identity rules enforced: a gate-outcome/plan-review-go or plan-review-no-go row must carry stage 9 and actor operator"
  echo "  positive + negative tests passed"
  echo "  append cycle confirmed on a private temp copy (log + write-log); live log never opened for write"
  exit 0
fi

# ─── Required-field validation ───────────────────────────────────────────────

[[ -z "$VERSION" ]] && die "Required: --version"

# ─── Release join-key admissibility (§ 2a) ───────────────────────────────────
# Placed on the same rung as the missing-field checks: an inadmissible key is a
# malformed call, not a content problem. The log is append-only and Vital
# retention (§ 4.1, § 7) — a bad row can never be deleted, only redacted — so
# this is a write-side gate by design, the same rationale § 11.8 states for the
# payload-label gate.
if [[ "$_APE_HAVE_GRAMMAR" -ne 1 ]]; then
  die "cannot validate --version: the canonical version grammar is missing at $VERSION_GRAMMAR_LIB. The release join key cannot be certified, and this gate fails closed rather than admitting an unvalidated key to an append-only log. Restore release/tools/version-grammar.sh." 2
fi
# `|| _vk_rc=$?` is load-bearing: under `set -e` a bare non-zero call would abort
# the run with a naked exit status and NONE of the messages below — a silent
# rejection, which is the exact failure shape this guard exists to remove.
_vk_rc=0
validate_version_key "$VERSION" || _vk_rc=$?
case "$_vk_rc" in
  1) die "--version '$VERSION' is a release VERSION, not a release join key. The key is the milestone SLUG (pipeline-event-log-schema.md § 2a; orchestration-playbook.md § 4a.2) — the shipped version binds only at the Stage-12 ref-CAS (ADR-092) and is neither unique across releases nor stable within one. Pass the milestone slug, or '$VERSION_KEY_NONE' for an emission with no release context." ;;
  2) die "--version '$VERSION' contains an unresolved substitution token; the caller did not expand it. Pass the resolved milestone slug (pipeline-event-log-schema.md § 2a)." ;;
esac

[[ -z "$STAGE" ]] && die "Required: --stage"
[[ -z "$EVENT_TYPE" ]] && die "Required: --event-type"
[[ -z "$EVENT_SUBTYPE" ]] && die "Required: --event-subtype"
[[ -z "$ACTOR" ]] && die "Required: --actor"
[[ -z "$SUBJECT" ]] && die "Required: --subject"
[[ -z "$REVERSIBILITY" ]] && die "Required: --reversibility"
[[ -z "$OUTCOME" ]] && die "Required: --outcome"
# payload may be empty

# ─── Enum validation ─────────────────────────────────────────────────────────

[[ "$STAGE" =~ ^[0-9]+$ ]] || die "stage must be int: got '$STAGE'"
[[ "$STAGE" -ge 1 && "$STAGE" -le 13 ]] || die "stage must be 1..13: got $STAGE"

is_in_list "$EVENT_TYPE" "$EVENT_TYPES" || die "Invalid event_type: '$EVENT_TYPE' (allowed: $EVENT_TYPES)"
validate_subtype "$EVENT_TYPE" "$EVENT_SUBTYPE" || die "Invalid event_subtype '$EVENT_SUBTYPE' for event_type '$EVENT_TYPE' — see pipeline-event-log-schema.md § 3"
validate_actor "$ACTOR" || die "Invalid actor: '$ACTOR' (allowed: hub, operator, spoke:#N, skill:NAME)"
is_in_list "$REVERSIBILITY" "$REVERSIBILITY_VALUES" || die "Invalid reversibility: '$REVERSIBILITY' (allowed: $REVERSIBILITY_VALUES)"
is_in_list "$OUTCOME" "$OUTCOME_VALUES" || die "Invalid outcome: '$OUTCOME' (allowed: $OUTCOME_VALUES)"

# ─── Row-identity rules (schema § 3; the stages' § 11 emission contracts) ────
# Same rung as enum validation: a triple whose identity fields break a rule is a
# malformed call. The log is append-only (§ 4.1), so this write-side gate is the
# only place a bad row can be kept out.
validate_row_identity "$STAGE" "$EVENT_TYPE" "$EVENT_SUBTYPE" "$SUBJECT" "$ACTOR" "$PAYLOAD"

# Payload length cap (§ 4.3)
if [[ ${#PAYLOAD} -gt 300 ]]; then
  die "Payload exceeds 300 char limit (got ${#PAYLOAD}); use a pointer to existing surface instead"
fi

# ─── Payload row-integrity guard (§ 4.3a) ────────────────────────────────────
# Admissibility is defined by the ROW-INTEGRITY INVARIANT, not a character
# blacklist: the assembled row must be exactly one physical line splitting into
# exactly 10 fields under the canonical delimiter " | ". The payload MAY carry
# the escaped multi-value separator '\|'. It may NOT introduce anything that
# changes the assembled row's field arity or line count.
case "$PAYLOAD" in
  *$'\n'*|*$'\r'*)
    die "Payload contains a newline or CR — a row must be exactly one physical line" ;;
esac
# Test the payload IN ITS ROW CONTEXT: the row appends a trailing ' |', so a
# payload ending in ' |' forms the delimiter at the junction and splits the row.
case "${PAYLOAD} |" in
  *" | "*)
    die "Payload contains the column delimiter ' | ' (or ends with ' |') — reserved as the column separator; use '\\|' for a multi-value separator (see pipeline-event-log-schema.md § 4.3a)" ;;
esac
# Bare '|' stays reserved. Strip escaped separators, then reject any survivor.
_p_unescaped="${PAYLOAD//\\|/}"
case "$_p_unescaped" in
  *"|"*)
    die "Payload contains an unescaped '|' — the bare pipe stays reserved; write the multi-value separator as '\\|' (see pipeline-event-log-schema.md § 4.3a)" ;;
esac

# ─── Payload label validation (§ 11.8) ───────────────────────────────────────
# Only for event types that DECLARE a recognized-label set. A label token is one
# that OPENS a payload segment (string start, or immediately after a ';') — the
# same grammar the read side terminates fields on. A colon inside free prose is
# not a label and is left alone.
validate_payload_labels "$EVENT_TYPE" "$EVENT_SUBTYPE" "$PAYLOAD"

# ─── Build row ───────────────────────────────────────────────────────────────

TS_ISO="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
ROW="| ${TS_ISO} | ${VERSION} | ${STAGE} | ${EVENT_TYPE} | ${EVENT_SUBTYPE} | ${ACTOR} | ${SUBJECT} | ${REVERSIBILITY} | ${OUTCOME} | ${PAYLOAD} |"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "[DRY-RUN] would append row:"
  echo "$ROW"
  echo "[DRY-RUN] would append write-log entry"
  exit 0
fi

# ─── Append + log ────────────────────────────────────────────────────────────

# Seed the log + write-log if this is the first emit on a fresh operator instance.
seed_if_absent

# Compute row SHA1 for write-log entry
ROW_SHA1="$(printf '%s' "$ROW" | /usr/bin/shasum | /usr/bin/awk '{print $1}')"

# Atomic single-row append (POSIX guarantees single-writer safety for rows < PIPE_BUF)
printf '%s\n' "$ROW" >> "$LOG_FILE"
printf '%s\t%s\t%s\t%s:%s\n' "$TS_ISO" "$ROW_SHA1" "$ACTOR" "$EVENT_TYPE" "$EVENT_SUBTYPE" >> "$WRITE_LOG"

echo "appended: pipeline-event-log.md ($EVENT_TYPE/$EVENT_SUBTYPE; subject=$SUBJECT)"
