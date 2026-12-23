#!/usr/bin/env bash
# selftest-runner: macos
#   Read by release/tools/check-selftest-coverage.py.
#
#   THE ORIGINAL REASON FOR THIS PIN IS DISCHARGED. The strip was non-portable: on
#   the Linux runner it yielded an EMPTY body, so the DRIFT legs (B, I) compared
#   nothing against nothing and returned 0 where 1 was expected — a FAIL-OPEN in a
#   live Stage-13 gate. That is repaired: the transform is now the shared awk state
#   machine in lib/frontmatter-strip.sh, which carries no host-divergent construct,
#   and Case S below binds it to committed bytes so an empty strip can no longer
#   agree with a non-empty expectation on any host.
#
#   THE PIN NEVERTHELESS STAYS, for a different and narrower reason: moving this
#   suite to the ubuntu partition is a change to WHERE IT HAS NEVER RUN, and the
#   falsification that would license it — does this suite degrade under the ubuntu
#   job's depth-1 checkout? — was NOT EXECUTED. Two in-repo sources disagree: the
#   smoke workflow's fetch-depth justification asserts this suite exits 0 while
#   degrading its git arms to N/A, while every canonical-mode case here (G/H/I,
#   N1/N2, K) exports REPO_ROOT into a bare-origin sandbox it builds in $tmp and so
#   reads no ambient ref at all. A static sweep of the suite found zero ambient
#   history reads, which favours the second reading — but a static sweep is not the
#   falsification, and removing a runner pin on unexecuted evidence would trade one
#   fail-open for another.
#
#   TO LIFT IT: run this suite under a depth-1 single-branch checkout with
#   origin/main absent. If every arm executes and passes, delete this block; the
#   tool then joins the ubuntu partition automatically (the partition is DERIVED
#   from this declaration — no manifest or workflow edit participates).
# check-release-body-drift.sh — Release body-source-of-record drift check.
# Per release/references/standards/release-notes-standard.md § 5.1 / § 5.6.
#
# Asserts the §5.1 invariant for ONE release version: the published GitHub
# Release body equals the frontmatter-stripped in-repo source-of-record note —
#
#     body of the Release tagged <version>  ==  strip_frontmatter(<note>)
#
# This is the SINGLE source of the body-equality logic. Both callers — the
# deploy.sh standing audit Check and automated-closeout.sh's post-emit
# verification phase — invoke this script rather than re-deriving the compare,
# so the §5.1 transform-equality lives in exactly one place (DRY; mirrors the
# State-1 byte-exact compare already at automated-closeout.sh phase_publish).
#
# DETECTIVE-ONLY. The check FLAGS drift; it NEVER re-emits or edits the Release
# (auto-remediation would raise an autonomy-tier decision — out of scope per the
# accepted Stage-5 design). Remediation is the operator's: re-emit via
# `gh release edit` per §5.6, or release-executor Mode F.
#
# CAPABILITY-GUARDED. The compare needs TWO capabilities: a network read (one
# GitHub REST read of the Release by its tag, for the published body) and a git
# read (`git show origin/main:<note>` for the canonical note). When EITHER gives no
# usable answer — gh absent, not signed in, out of quota, unreachable, refused, or
# answered with something no body can be read from, OR git unusable / origin/main
# unresolvable / a corrupt object — the check resolves to N/A (exit 2) — NEVER FAIL
# — mirroring deploy.sh Check 32/39's gh-guard SKIP semantics so a disconnected
# `deploy.sh --check` run never red-fails on this check. The N/A reason names the
# actual failing subsystem (gh vs git, and for gh the cause) on stderr
# UNCONDITIONALLY (survives --quiet), so a caller capturing 2>&1 never mis-reports
# a git failure as "gh offline".
#
# ONE CLASSIFIED READ. The published body, its absence and every failure come from
# the same `gh api -i` response, classified by lib/host-refusal-class.sh. A failed
# read is therefore never read as an empty body (exit 1) or as a missing Release
# (exit 3). There is no separate sign-in probe: `gh auth status` is itself a REST
# request, so an exhausted quota would be reported as a sign-in problem.
#
# ABSENCE NEEDS AN ANSWER THAT COULD HAVE SHOWN PRESENCE. GitHub answers 404 both
# for a tag with no published Release and for a repository it will not show, and the
# two responses are identical. On a 404 the check reads the newest entry of the same
# repository's Release list. A readable list shows that the repository is visible, so
# the 404 is about the tag and the Release is missing (exit 3), unless that entry is
# the tag itself; anything else means absence was not established (exit 2), a 2xx that
# holds no such list included. A draft Release has no published body, and
# GitHub's by-tag read returns published Releases only, so a draft reads as missing.
#
# The published-body compare normalizes a single trailing newline on both sides
# (GitHub strips a trailing newline from the Release body on round-trip); the
# in-repo note compare is otherwise byte-exact, the same posture as the shipped
# State-1 compare in automated-closeout.sh.
#
# Usage:
#   ./check-release-body-drift.sh <version>            # human result line + exit code
#   ./check-release-body-drift.sh <version> --quiet    # exit code only (no stdout)
#   ./check-release-body-drift.sh --self-test          # validate logic against a gh stub
#   ./check-release-body-drift.sh --help               # this help text
#
# Inputs:
#   <version>   release version key (e.g. v2.37) — resolves the note by NAME
#               (<version>_RELEASE_NOTES.md) anywhere under release/releases/notes/
#               (flat path first, then any subfolder) + the Release of that tag.
#   REPO        optional owner/repo override (else gh reads it from the git remote
#               of the directory it is run in, with no request).
#   GH          optional gh path override (else resolved off the pinned PATH).
#
# Exit-code contract (consumed by all callers):
#   0  — MATCH    : published body == frontmatter-stripped note (no drift).
#   1  — DRIFT    : published body != stripped note (the v2.26-class defect: an
#                   ad-hoc / stale Release body diverged from the in-repo note);
#                   a diff-summary is printed to stderr.
#   2  — N/A      : could not check (never FAIL, never a finding). A CAPABILITY
#                   needed to compare is absent or gave no usable answer. gh side:
#                   gh absent or not signed in; HOME unset; the REST quota exhausted; no
#                   response; any refusal or server error; a 404 that does not
#                   establish absence; an answer no body can be read from; the
#                   classifier library absent or unable to run. git side: git
#                   unusable / origin/main unresolvable / a corrupt object. The
#                   one-line N/A message names the failing subsystem on stderr
#                   unconditionally (see CAPABILITY-GUARDED).
#   3  — MISSING  : the note is absent at the canonical location (origin/main), OR
#                   GitHub answered that the tag has no published Release. The
#                   exit-3 message distinguishes "not on origin/main but present in
#                   the working tree (Stage 13 chore PR has not landed)" from "not
#                   found anywhere".
#
# NOTE RESOLUTION IS LAYOUT-INDEPENDENT. The note is resolved by FILENAME
# (<version>_RELEASE_NOTES.md) anywhere under release/releases/notes/ — the flat
# path first, then RECURSIVELY through any subfolder. The recursion is RETAINED
# and load-bearing for two independent reasons. (1) notes/_unversioned/ is a live,
# permitted subfolder holding every version-less release's note. (2) This resolver
# reads a git REF (default origin/main), so it must resolve correctly at PRE-#3698
# refs too, where 110 of 195 notes sat in major-version buckets (notes/v1|v2|v3/…
# plus _unversioned/) per plans/README.md (#230, v3.54). A flat-path-only resolve
# reported a FABRICATED ABSENCE (exit 3, "note not found") for all 110 of those —
# the check was structurally unable to read the majority of the corpus, and every
# consumer read that as a missing artifact rather than as a resolution failure.
# #3698 migrated the 100 v1|v2|v3 notes flat; the _unversioned/ 10 did not move,
# and older refs are unchanged. This mirrors, in shape, how lint_release_corpus.py
# solved the same problem for its §3.2 note lint (`NOTES_DIR.rglob(
# "*_RELEASE_NOTES.md")`): discovery keys on the _RELEASE_NOTES.md suffix — the
# corpus's own type discriminator — and NO bucket literal ("v1"/"v2"/"v3"/
# "_unversioned") appears in the pattern, so it holds under any layout and needs no
# edit as the corpus folds further. Resolution is deterministic: the flat path wins,
# else the lexicographically-first recursive hit (the corpus holds 170 note files
# under 170 DISTINCT basenames, so the tie-break is currently unreachable; an
# ambiguity is announced on stderr rather than silently resolved).
#
# Canonical source of the note: origin/main. The compare reads the canonical note
# from origin/main (not the working tree) via
#   git -C "$REPO_ROOT" show "origin/main:release/releases/notes/<v>_RELEASE_NOTES.md"
# reusing the shipped origin/main note-read idiom in automated-closeout.sh. Basis:
# the operator-set acceptance criterion requires the compare read the canonical
# note from origin/main; release-notes-standard.md §5.1 establishes the in-repo
# source-of-record note as what the Release page is the rendered copy of.
# origin/main FRESHNESS is the CALLER's contract (accepted residual, and SHARPER
# now that both callers gate on this script's verdict): origin/main is a local
# cache, only as fresh as the last fetch. automated-closeout.sh's live post-emit
# consumer proves the note present on origin/main in an earlier phase on the
# idempotent-re-run path (so an absent note cannot fire there), but a present-but-
# content-stale origin/main can still yield a false DRIFT — and a false DRIFT is no
# longer a harmless warning: the standing deploy.sh Check now FAILS on it and the
# close phase BLOCKS on it. deploy.sh Check 47 still performs no fetch, by design.
# A self-fetch here would violate the detective-only posture (this script reads and
# reports; it does not mutate refs), so freshness remains the caller's
# responsibility: fetch origin immediately before an enforcing check run.
#
# Cutover: this script is version-agnostic and always reports the same verdict for
# the same inputs — the CALLER owns cutover scoping. Both callers now share one
# cutoff variable (RELEASE_BODY_DRIFT_CHECK_CUTOFF) with a committed default, so
# the standing check and the close-path phase cannot disagree about which releases
# the verdict is allowed to gate. This script's posture is unchanged by that: it
# still FLAGS and never re-emits, and it never decides whether a flag blocks.

set -euo pipefail

# ─── Output helpers ──────────────────────────────────────────────────────────

QUIET=0
warn() { [[ "$QUIET" -eq 1 ]] || printf '%s\n' "$*" >&2; }
say()  { [[ "$QUIET" -eq 1 ]] || printf '%s\n' "$*"; }
die()  { printf 'check-release-body-drift: %s\n' "$*" >&2; exit 3; }
# na(): exit 2 (N/A — capability absent). Writes to stderr UNCONDITIONALLY (like
# die, NOT say) so the reason survives --quiet and reaches a caller's 2>&1 capture —
# the mechanism that lets a consumer report the real failing subsystem (gh vs git)
# instead of a hard-coded "gh offline".
na()   { printf 'check-release-body-drift: %s\n' "$*" >&2; exit 2; }

usage() {
  # Title line through the exit-code contract, found by text: a line-number range
  # goes stale each time the header grows, and stopped short of the contract.
  /usr/bin/sed -n '/^# check-release-body-drift\.sh — /,/^# NOTE RESOLUTION IS /p' "$0" \
    | /usr/bin/sed -e '$d' -e 's/^# \{0,1\}//'
  exit 0
}

# ─── Resolve gh off the pinned PATH (mirror compute-release-velocity.sh) ─────
# Empty when not installed — the caller resolves to N/A (exit 2), never FAIL.

find_gh() {
  local c
  for c in /opt/homebrew/bin/gh /usr/local/bin/gh /usr/bin/gh "$HOME/.local/bin/gh"; do
    [[ -x "$c" ]] && { printf '%s' "$c"; return 0; }
  done
  command -v gh 2>/dev/null || true
}

# ─── Transform: strip the YAML frontmatter (the §5.1 deterministic transform) ─
# NOT implemented here. `strip_frontmatter()` is sourced from the shared library
# below, which is also sourced by automated-closeout.sh (the publisher) and
# reemit-release-bodies.sh (the re-emitter). There is now ONE shell
# implementation of the §5.1 transform, not three.
#
# The library carries the frozen S1–S5 semantics and the rationale for the awk
# form; the committed fixture at core/deploy/tools/fixtures/frontmatter-strip/
# is the contract all three implementations (this family plus the two Python
# mirrors) are checked against. That fixture replaces what used to be a prose
# "SIBLING COPIES … must move together" note here — a note whose own list was
# incomplete, and which could not fail when the copies drifted anyway.
#
# Sourced BASH_SOURCE-relative, never REPO_ROOT-relative: the canonical-mode
# self-test cases export a sandbox REPO_ROOT across `exec "$0"` (see the process
# model note on the REPO_ROOT assignment below), so a REPO_ROOT-relative source
# would break cases G/H/I/L.
#
# A missing library is exit 2. Each is tested for BEFORE it is sourced: under
# `set -e`, bash 3.2 ends the run with exit 1 when a sourced file is missing, even
# with a `||` after it, and every caller reads exit 1 as DRIFT.
_CRBD_LIB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/lib" 2>/dev/null && pwd -P)" \
  || na "N/A — release/tools/lib not found beside this script; could not check (never FAIL)"
[[ -r "${_CRBD_LIB_DIR}/frontmatter-strip.sh" ]] \
  || na "N/A — library lib/frontmatter-strip.sh is missing or unreadable; could not check (never FAIL)"
# shellcheck source=lib/frontmatter-strip.sh
. "${_CRBD_LIB_DIR}/frontmatter-strip.sh"
# The refusal-reason classifier for the published-body read (one GitHub REST read).
[[ -r "${_CRBD_LIB_DIR}/host-refusal-class.sh" ]] \
  || na "N/A — library lib/host-refusal-class.sh is missing or unreadable, so no GitHub answer can be classified; could not check (never FAIL)"
# shellcheck source=lib/host-refusal-class.sh
. "${_CRBD_LIB_DIR}/host-refusal-class.sh"

# ─── Normalize a single trailing newline (GitHub round-trip tolerance) ───────
# printf '%s' drops a trailing newline; we compare the trimmed forms so a lone
# trailing-newline delta does not warn spuriously (accepted-residual AR-1).

trim_trailing_newline() {
  printf '%s' "$1"
}

# ─── Repo + note resolution ──────────────────────────────────────────────────
# REPO_ROOT — the ${REPO_ROOT:-…} form is a TEST-ONLY seam AND load-bearing for the
# self-test's process model: --self-test re-execs this script (exec "$0"), and the
# canonical-mode cases export REPO_ROOT to point at a bare-origin sandbox. An
# UNCONDITIONAL assignment here would clobber that exported value on re-exec,
# defeating the sandbox (and the case-H falsification). No production caller sets
# REPO_ROOT, so this resolves to the repo toplevel in normal use.
REPO_ROOT="${REPO_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || printf '.')}"
NOTES_DIR="${REPO_ROOT}/release/releases/notes"
NOTES_REL="release/releases/notes"   # repo-root-relative form, for `git show <ref>:<path>`
CANONICAL_REF="origin/main"          # the committed canonical note lives here (AC)

# ─── Note resolution: flat path first, then ANY subfolder ────────────────────
# The SINGLE source of note-path resolution, one resolver per surface (filesystem
# / git ref). Both key on the exact BASENAME "<version>_RELEASE_NOTES.md" and
# recurse — no bucket literal appears in either, so both hold under any layout
# (see NOTE RESOLUTION IS LAYOUT-INDEPENDENT in the header).
#
# Both print the resolved path on stdout and return 0; they print nothing and
# return 1 when the note exists nowhere — the caller turns THAT into exit 3, so a
# foldered note can no longer masquerade as an absent one.

# Escape the dots in a version key so it cannot regex-match a neighbour
# ("v2.10" must not match "v2X10"). find(1) -name is glob, where "." is already
# literal, so only the grep(1) arm needs this.
_re_escape_version() { printf '%s' "${1//./\\.}"; }

# _warn_ambiguous <version> <chosen> <count> — an ambiguity is ANNOUNCED, never
# silently resolved. Unreachable on today's corpus (170 files / 170 basenames);
# present so a future duplicate surfaces instead of hiding behind the tie-break.
_warn_ambiguous() {
  [[ "$3" -gt 1 ]] || return 0
  printf 'check-release-body-drift: %s — %s note files match this version; using %s (resolution is lexicographic; the corpus should hold one note per version)\n' \
    "$1" "$3" "$2" >&2
}

# resolve_note_worktree <dir> <version> — filesystem surface. Serves fixture mode
# (NOTES_DIR_OVERRIDE) and the N2 "present in the working tree" probe; the latter
# MUST recurse too, or a foldered working-tree-only note reports N1 ("not found
# anywhere") when N2 ("chore PR has not landed") is the true diagnosis.
resolve_note_worktree() {
  local dir="$1" version="$2" flat hits count
  flat="${dir}/${version}_RELEASE_NOTES.md"
  if [[ -f "$flat" ]]; then printf '%s' "$flat"; return 0; fi
  [[ -d "$dir" ]] || return 1
  # rc-guarded: find exits non-zero on an unreadable subtree; `|| true` keeps that
  # from aborting the script under `set -euo pipefail`.
  hits="$(/usr/bin/find "$dir" -type f -name "${version}_RELEASE_NOTES.md" 2>/dev/null | LC_ALL=C sort || true)"
  [[ -n "$hits" ]] || return 1
  count="$(printf '%s\n' "$hits" | /usr/bin/wc -l | /usr/bin/tr -d ' ')"
  _warn_ambiguous "$version" "$(printf '%s' "$hits" | /usr/bin/head -1)" "$count"
  printf '%s' "$hits" | /usr/bin/head -1
}

# resolve_note_ref <ref> <version> — git-ref surface (canonical mode). Prints the
# repo-root-relative path AT <ref>. REQUIRES a resolvable <ref>: call only AFTER
# the git-guard, or an unresolvable ref would read as an absent note (the exact
# N3-masquerades-as-N2 confusion the guard exists to prevent).
resolve_note_ref() {
  local ref="$1" version="$2" flat hits count vesc
  flat="${NOTES_REL}/${version}_RELEASE_NOTES.md"
  # Brace the ref:path form — an unbraced "$ref:$path" is eaten as a colon
  # modifier by some shells; the rest of this script braces it for the same reason.
  if git -C "$REPO_ROOT" cat-file -e "${ref}:${flat}" 2>/dev/null; then
    printf '%s' "$flat"; return 0
  fi
  vesc="$(_re_escape_version "$version")"
  # `ls-tree -r` walks the notes subtree at the REF (not the working tree). The
  # trailing `|| true` covers grep's rc=1 on no-match, which pipefail would
  # otherwise propagate out of the $() and abort the script.
  hits="$(git -C "$REPO_ROOT" ls-tree -r --name-only "$ref" -- "$NOTES_REL" 2>/dev/null \
          | /usr/bin/grep -E "/${vesc}_RELEASE_NOTES\.md$" | LC_ALL=C sort || true)"
  [[ -n "$hits" ]] || return 1
  count="$(printf '%s\n' "$hits" | /usr/bin/wc -l | /usr/bin/tr -d ' ')"
  _warn_ambiguous "$version" "$(printf '%s' "$hits" | /usr/bin/head -1)" "$count"
  printf '%s' "$hits" | /usr/bin/head -1
}

# ─── Self-test (network-free; stubs gh on PATH) ──────────────────────────────

self_test() {
  local tmp failures=0
  tmp="$(/usr/bin/mktemp -d)"
  trap '/bin/rm -rf "$tmp"' EXIT

  # Fixture note (frontmatter + body) under a synthetic version.
  local note="$tmp/notes/v0.00_RELEASE_NOTES.md"
  /bin/mkdir -p "$tmp/notes"
  /bin/cat > "$note" <<'NOTE'
---
version: v0.00
status: test
---
# v0.00 — Self-test release

## 1. Summary
A synthetic note body used by the drift-check self-test.

## 6a. What changed
- **Thing.** It changed. ([example](https://example.com))
NOTE

  local body_expected
  body_expected="$(strip_frontmatter "$note")"

  # Stub gh: answers `gh api -i` in gh's own byte layout (status line LF, headers
  # CRLF, blank line CRLF, body) and exit codes. $STUB_READ picks the answer to the
  # by-tag read; the default is a Release whose body is $STUB_BODY_FILE.
  # $STUB_GH_OFFLINE and $STUB_RELEASE_MISSING are the older names of two answers.
  # The `auth` / `repo` / `release` arms model the calls this tool made before the
  # single REST read, so the failed-read cases below still judge a return to them.
  local stubdir="$tmp/bin"
  /bin/mkdir -p "$stubdir"
  /bin/cat > "$stubdir/gh" <<'STUB'
#!/usr/bin/env bash
[[ -z "${STUB_LOG:-}" ]] || printf '%s\n' "$*" >> "$STUB_LOG"
answer="${STUB_READ:-body}"
[[ "${STUB_GH_OFFLINE:-0}" != "1" ]] || answer="offline"
[[ "${STUB_RELEASE_MISSING:-0}" != "1" ]] || answer="missing"
# gh colours the JSON when either variable forces it, and coloured JSON is not JSON.
tint=""
[[ -z "${GH_FORCE_TTY:-}" && "${CLICOLOR_FORCE:-0}" == "0" ]] || tint=$'\033[1;37m'

respond() {  # respond <status> <extra-header|-> <json>; gh exits 1 on an HTTP error
  printf 'HTTP/2.0 %s \nContent-Type: application/json; charset=utf-8\r\n' "$1"
  [[ "$2" == "-" ]] || printf '%s\r\n' "$2"
  printf '\r\n%s%s' "$tint" "$3"
  [[ "$1" != 2* ]] || exit 0
  printf 'gh: (HTTP %s)\n' "$1" >&2; exit 1
}
noresponse() { printf '%s\n' "$2" >&2; exit "$1"; }

case "$1 ${2:-}" in
  "auth status") [[ "${STUB_GH_OFFLINE:-0}" != "1" ]] || exit 1; exit 0 ;;
  "repo view")   printf 'acme/widget\n'; exit 0 ;;
  "release view")
    case "$answer" in
      body)           [[ " $* " != *" --json "* ]] || /bin/cat "$STUB_BODY_FILE"; exit 0 ;;
      null)           exit 0 ;;
      notjson|nobody) [[ " $* " != *" --json "* ]] || exit 1; exit 0 ;;
      *)              exit 1 ;;
    esac ;;
  "api -i") ;;
  *) exit 97 ;;
esac

if [[ "${3:-}" == *"/releases?per_page=1" ]]; then   # the repository's Release list
  case "$answer" in
    hidden)       respond 404 - '{"message":"Not Found"}' ;;
    missingquota) respond 403 'X-Ratelimit-Remaining: 0' '{"message":"API rate limit exceeded"}' ;;
    missingproxy) respond 200 - '<html>proxy page</html>' ;;
    missinglag)   respond 200 - '[{"tag_name":"v0.00","draft":false}]' ;;
    missingdraft) respond 200 - '[{"tag_name":"v0.00","draft":true}]' ;;
    missingnear)  respond 200 - '[{"tag_name":"v0.001","draft":false}]' ;;
    missingobj)   respond 200 - '{}' ;;
    missingnull)  respond 200 - '[{"tag_name":null,"draft":false}]' ;;
    *)            respond 200 - '[{"tag_name":"v9.99","draft":false}]' ;;
  esac
fi
case "$answer" in
  body|cutoff)
    release="$(/usr/bin/python3 -c 'import json, sys, urllib.parse as u
print(json.dumps({"tag_name": u.unquote(sys.argv[2].rsplit("/", 1)[-1]), "body": open(sys.argv[1], encoding="utf-8", newline="").read()}))' "$STUB_BODY_FILE" "${3:-}")"
    [[ "$answer" != "cutoff" ]] || { ( respond 200 - "$release" ); noresponse 1 'unexpected EOF'; }
    respond 200 - "$release" ;;
  null)                        respond 200 - '{"tag_name":"v0.00","body":null}' ;;
  othertag)                    respond 200 - '{"tag_name":"v9.99","body":"Another Release"}' ;;
  notag)                       respond 200 - '{"code":511,"body":"Please sign in"}' ;;
  notjson)                     respond 200 - '<html>proxy page</html>' ;;
  nobody)                      respond 200 - '{"tag_name":"v0.00"}' ;;
  hidden|missing*)             respond 404 - '{"message":"Not Found"}' ;;
  primary)     respond 403 'X-Ratelimit-Remaining: 0' '{"message":"API rate limit exceeded"}' ;;
  secondary)   respond 403 'Retry-After: 60' '{"message":"You have exceeded a secondary rate limit"}' ;;
  unspecified) respond 429 - '{"message":"Too many requests"}' ;;
  badtoken)    respond 401 - '{"message":"Bad credentials"}' ;;
  forbidden)   respond 403 - '{"message":"Resource not accessible"}' ;;
  servererror) respond 502 - '<html>Bad Gateway</html>' ;;
  offline)     noresponse 1 'Get "https://api.github.com/": dial tcp: connection refused' ;;
  signedout)   noresponse 4 'To get started with GitHub CLI, please run:  gh auth login' ;;
  noremote)    noresponse 1 'unable to expand placeholder in path: no git remotes found' ;;
  killed)      /bin/ls "$TMPDIR" > "$STUB_LOG"; kill -TERM "$PPID"; exit 1 ;;
esac
exit 97
STUB
  /bin/chmod +x "$stubdir/gh"

  run_case() {
    # run_case <label> <expected-exit> <env-assignments...>
    local label="$1" expect="$2"; shift 2
    local rc=0
    ( export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" \
             NOTES_DIR_OVERRIDE="$tmp/notes" "$@"
      exec "$0" v0.00 --quiet ) || rc=$?
    if [[ "$rc" -eq "$expect" ]]; then
      printf '  PASS  %-28s exit %s\n' "$label" "$rc" >&2
    else
      printf '  FAIL  %-28s exit %s (expected %s)\n' "$label" "$rc" "$expect" >&2
      failures=$((failures + 1))
    fi
  }

  # Case A — published body == stripped note → MATCH (exit 0)
  printf '%s' "$body_expected" > "$tmp/match.txt"
  run_case "A match (body==note)" 0 "STUB_BODY_FILE=$tmp/match.txt"

  # Case A2 — body == note but with a trailing newline → still MATCH (exit 0)
  printf '%s\n' "$body_expected" > "$tmp/match_nl.txt"
  run_case "A2 match (trailing \\n)" 0 "STUB_BODY_FILE=$tmp/match_nl.txt"

  # Case B — body has one altered line vs the note → DRIFT (exit 1)
  printf '%s' "$body_expected" | /usr/bin/sed 's/It changed\./It DID NOT change./' > "$tmp/drift.txt"
  run_case "B drift (altered line)" 1 "STUB_BODY_FILE=$tmp/drift.txt"

  # Case C — body is the note WITH frontmatter (transform not applied) → DRIFT (exit 1)
  /bin/cat "$note" > "$tmp/leak.txt"
  run_case "C drift (frontmatter leak)" 1 "STUB_BODY_FILE=$tmp/leak.txt"

  # Case D — gh gets no response → N/A (exit 2), never FAIL
  printf '%s' "$body_expected" > "$tmp/na.txt"
  run_case "D N/A (gh offline)" 2 "STUB_BODY_FILE=$tmp/na.txt" "STUB_GH_OFFLINE=1"

  # Case E — published Release missing → MISSING (exit 3)
  run_case "E missing (no Release)" 3 "STUB_BODY_FILE=$tmp/na.txt" "STUB_RELEASE_MISSING=1"
  # A draft in the Release list is not a published Release: still MISSING.
  run_case "E2 missing (a draft)" 3 "STUB_BODY_FILE=$tmp/na.txt" "STUB_READ=missingdraft"
  # Nor is a Release whose tag only starts with this one: v0.001 is not v0.00.
  run_case "E3 missing (a longer tag)" 3 "STUB_BODY_FILE=$tmp/na.txt" "STUB_READ=missingnear"

  # Case F — note file absent → MISSING (exit 3)
  ( export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" \
           NOTES_DIR_OVERRIDE="$tmp/empty" STUB_BODY_FILE="$tmp/na.txt"
    /bin/mkdir -p "$tmp/empty"
    exec "$0" v0.00 --quiet ) && { printf '  FAIL  %-28s exit 0 (expected 3)\n' "F missing (no note)" >&2; failures=$((failures+1)); } || {
      rc=$?; if [[ "$rc" -eq 3 ]]; then printf '  PASS  %-28s exit 3\n' "F missing (no note)" >&2; else printf '  FAIL  %-28s exit %s (expected 3)\n' "F missing (no note)" "$rc" >&2; failures=$((failures+1)); fi; }

  # Case S-EMPTY — BOTH sides empty → a DETECTED condition (exit 1), never MATCH.
  # A note carrying no `---` fence strips to empty by S4 (fail-CLOSED) and the stub
  # publishes an empty body, so the equality test compares "" against "" and — before
  # the vacuity guard — returned 0. This case is the guard's only reachable driver:
  # every other case in this suite supplies a well-formed note, so none of them can
  # produce an empty canonical side, which is exactly how the fail-open survived the
  # transform repair that was named after it.
  /bin/mkdir -p "$tmp/vacuous"
  /usr/bin/printf '%s\n' '# A note that never opens a frontmatter fence' > "$tmp/vacuous/v0.00_RELEASE_NOTES.md"
  : > "$tmp/empty_body.txt"
  # ANTI-VACUITY FLOOR: the fixture must genuinely strip to EMPTY. If it does not,
  # the case never reaches the guard and its exit-1 result would be ordinary drift
  # wearing the right number — a case green for the wrong reason.
  if [[ -n "$(strip_frontmatter "$tmp/vacuous/v0.00_RELEASE_NOTES.md")" ]]; then
    printf '  FAIL  %-28s fixture does not strip to empty, so the case cannot reach the vacuity guard\n' "S-EMPTY floor" >&2
    failures=$((failures + 1))
  fi
  run_case "S double-empty (vacuous)" 1 "STUB_BODY_FILE=$tmp/empty_body.txt" "NOTES_DIR_OVERRIDE=$tmp/vacuous"
  # SPECIFICITY: the SAME empty published body against the WELL-FORMED note must
  # still be ordinary drift, not the vacuity branch — proving the guard is scoped to
  # the DOUBLE empty and has not swallowed the single-empty drift path.
  run_case "S2 single-empty (drift)" 1 "STUB_BODY_FILE=$tmp/empty_body.txt"
  # A null body is a readable, empty one: still ordinary drift, never "could not check".
  run_case "S3 null body (drift)" 1 "STUB_BODY_FILE=$tmp/match.txt" "STUB_READ=null"
  # The exit code cannot tell an empty body from the word "None": both differ from the
  # note. Against a note that strips to empty, only an empty body is the double empty.
  local _s_rc=0 _s_out=""
  _s_out="$( export GH="$stubdir/gh" REPO="acme/widget" NOTES_DIR_OVERRIDE="$tmp/vacuous" STUB_READ="null"
             exec "$0" v0.00 2>&1 )" || _s_rc=$?
  if [[ "$_s_rc" -eq 1 && "$_s_out" == *"VACUOUS COMPARE"* ]]; then
    printf '  PASS  %-28s exit 1, both sides empty\n' "S4 null body is empty" >&2
  else
    printf '  FAIL  %-28s exit %s, want 1 naming VACUOUS COMPARE: %s\n' "S4 null body is empty" "$_s_rc" "$_s_out" >&2
    failures=$((failures + 1))
  fi

  # ─── Case R — THE READ ─────────────────────────────────────────────────────
  # A failed or unreadable published-body read is exit 2 and names its cause on one
  # line, in none of the words of exit 1 or exit 3. The cause is asserted, not only
  # the exit: otherwise one wrong branch that always exits 2 would pass every case.
  # The staged body MATCHES the note, so a failure taken for an answer shows as
  # exit 0 or 1, never as a pass.
  local engine="$0"
  read_fails() {
    # read_fails <label> <cause-text> <env-assignments...>
    local label="$1" cause="$2" out="" rc=0; shift 2
    out="$( export GH="$stubdir/gh" REPO="acme/widget" NOTES_DIR_OVERRIDE="$tmp/notes" \
                   STUB_BODY_FILE="$tmp/match.txt" "$@"
            exec "$engine" v0.00 --quiet 2>&1 )" || rc=$?
    if [[ "$rc" -eq 2 && "$out" == *"$cause"* && "$out" != *$'\n'* \
          && "$out" != *"no published GitHub Release"* && "$out" != *"DRIFT"* ]]; then
      printf '  PASS  %-28s exit 2, names: %s\n' "$label" "$cause" >&2
    else
      printf '  FAIL  %-28s exit %s, want 2 naming "%s": %s\n' "$label" "$rc" "$cause" "$out" >&2
      failures=$((failures + 1))
    fi
  }
  read_fails "R1 quota, primary"       "refused-quota primary, HTTP 403"     "STUB_READ=primary"
  read_fails "R2 quota, secondary"     "refused-quota secondary, HTTP 403"   "STUB_READ=secondary"
  read_fails "R3 quota, unspecified"   "refused-quota unspecified, HTTP 429" "STUB_READ=unspecified"
  read_fails "R4 server error"         "failed-other, HTTP 502"              "STUB_READ=servererror"
  read_fails "R5 rejected token"       "failed-other, HTTP 401"              "STUB_READ=badtoken"
  read_fails "R6 forbidden, no quota"  "failed-other, HTTP 403"              "STUB_READ=forbidden"
  read_fails "R7 no response"          "failed-transport"                    "STUB_READ=offline"
  read_fails "R8 not signed in"        "not signed in"                       "STUB_READ=signedout"
  read_fails "R9 no repository"        "could not tell which repository"     "STUB_READ=noremote"
  read_fails "R10 body not JSON"       "no readable Release body"            "STUB_READ=notjson"
  read_fails "R11 no body field"       "no readable Release body"            "STUB_READ=nobody"
  # A 404 establishes absence only when the same repository answers with a Release
  # list that leaves the tag out (Cases E and E2 are the arms where it does).
  read_fails "R12 404, repo hidden"    "Release list could not be read"      "STUB_READ=hidden"
  read_fails "R13 404, then quota"     "refused-quota primary"               "STUB_READ=missingquota"
  read_fails "R20 404, list is a page" "not with a Release list"             "STUB_READ=missingproxy"
  read_fails "R21 404, list shows tag" "not with a Release list"             "STUB_READ=missinglag"
  read_fails "R28 404, an object"      "not with a Release list"             "STUB_READ=missingobj"
  read_fails "R29 404, a null tag"     "not with a Release list"             "STUB_READ=missingnull"
  # An answer with a body is the asked-for Release only when it names the asked-for tag,
  # and a 200 that gh itself reports as failed was cut off, however whole it looks.
  read_fails "R30 another Release"     "no readable Release body"            "STUB_READ=othertag"
  read_fails "R31 not a Release"       "no readable Release body"            "STUB_READ=notag"
  read_fails "R32 answer cut off"      "failed-other, HTTP 200"              "STUB_READ=cutoff"
  read_fails "R14 no temp directory"   "no temporary directory"              "TMPDIR=$tmp/absent"
  read_fails "R27 python3 cannot run"  "python3 could not run"               "PYTHONHOME=$tmp/absent"

  # The classifier library absent, then present but unable to run: a copy of this
  # script beside its own lib/, so nothing in the tree is touched.
  /bin/mkdir -p "$tmp/copy/lib"
  engine="$tmp/copy/check-release-body-drift.sh"
  /bin/cp "$0" "$engine"
  /bin/cp "${_CRBD_LIB_DIR}/frontmatter-strip.sh" "$tmp/copy/lib/"
  read_fails "R15 classifier absent"   "host-refusal-class.sh is missing" "STUB_READ=body"
  printf 'host_refusal_class() { return 2; }\n' > "$tmp/copy/lib/host-refusal-class.sh"
  read_fails "R16 classifier not run"  "host-refusal-class.sh could not run" "STUB_READ=body"
  /bin/rm -f "$tmp/copy/lib/frontmatter-strip.sh"
  read_fails "R22 strip library absent" "frontmatter-strip.sh is missing" "STUB_READ=body"
  /bin/rm -rf "$tmp/copy/lib"
  read_fails "R23 no lib directory"    "release/tools/lib not found" "STUB_READ=body"
  engine="$0"

  # Case R17 — ONE request on the healthy path, to the REST endpoint, with the
  # repository left to gh when REPO is unset and the tag percent-encoded.
  /usr/bin/sed 's/v0\.00/v0.0+1/g' "$note" > "$tmp/notes/v0.0+1_RELEASE_NOTES.md"
  strip_frontmatter "$tmp/notes/v0.0+1_RELEASE_NOTES.md" > "$tmp/plus_body.txt"
  local _r_rc=0 _r_log="" _r_want='api -i repos/{owner}/{repo}/releases/tags/v0.0%2B1'
  ( unset REPO
    export GH="$stubdir/gh" NOTES_DIR_OVERRIDE="$tmp/notes" STUB_BODY_FILE="$tmp/plus_body.txt" STUB_LOG="$tmp/calls.txt"
    exec "$0" "v0.0+1" --quiet ) || _r_rc=$?
  _r_log="$(/bin/cat "$tmp/calls.txt" 2>/dev/null || true)"
  if [[ "$_r_rc" -eq 0 && "$_r_log" == "$_r_want" ]]; then
    printf '  PASS  %-28s exit 0, one gh call\n' "R17 one REST request" >&2
  else
    printf '  FAIL  %-28s exit %s, gh calls: %s\n' "R17 one REST request" "$_r_rc" "${_r_log//$'\n'/ ; }" >&2
    failures=$((failures + 1))
  fi

  # Case R24 — a caller that forces colour and a terminal still gets a healthy read.
  run_case "R24 forced colour and TTY" 0 "STUB_BODY_FILE=$tmp/match.txt" "CLICOLOR_FORCE=1" "GH_FORCE_TTY=1"

  # Case R25 — HOME unset is "could not check", never DRIFT. GH is unset too, because
  # only the search for gh reads HOME.
  _r_rc=0
  _r_log="$( unset HOME GH; export REPO="acme/widget" NOTES_DIR_OVERRIDE="$tmp/notes"
             exec "$0" v0.00 --quiet 2>&1 )" || _r_rc=$?
  if [[ "$_r_rc" -eq 2 && "$_r_log" == *"HOME is not set"* ]]; then
    printf '  PASS  %-28s exit 2, names: HOME\n' "R25 HOME unset" >&2
  else
    printf '  FAIL  %-28s exit %s, want 2 naming HOME: %s\n' "R25 HOME unset" "$_r_rc" "$_r_log" >&2
    failures=$((failures + 1))
  fi

  # Case R26 — both reads go to the repository REPO names. A 404 makes it two reads.
  _r_rc=0
  _r_want=$'api -i repos/acme/widget/releases/tags/v0.00\napi -i repos/acme/widget/releases?per_page=1'
  ( export GH="$stubdir/gh" REPO="acme/widget" NOTES_DIR_OVERRIDE="$tmp/notes" \
           STUB_READ="missing" STUB_LOG="$tmp/repo_calls.txt"
    exec "$0" v0.00 --quiet ) 2>/dev/null || _r_rc=$?
  _r_log="$(/bin/cat "$tmp/repo_calls.txt" 2>/dev/null || true)"
  if [[ "$_r_rc" -eq 3 && "$_r_log" == "$_r_want" ]]; then
    printf '  PASS  %-28s both reads name it\n' "R26 REPO is the one read" >&2
  else
    printf '  FAIL  %-28s exit %s, gh calls: %s\n' "R26 REPO is the one read" "$_r_rc" "${_r_log//$'\n'/ ; }" >&2
    failures=$((failures + 1))
  fi

  # Case R18 — the temporary directory exists during the read and is gone after a
  # TERM that lands mid-read.
  /bin/mkdir -p "$tmp/tmpdir"; _r_rc=0
  ( export GH="$stubdir/gh" REPO="acme/widget" NOTES_DIR_OVERRIDE="$tmp/notes" \
           STUB_READ="killed" STUB_LOG="$tmp/during.txt" TMPDIR="$tmp/tmpdir"
    exec "$0" v0.00 --quiet ) 2>/dev/null || _r_rc=$?
  if [[ "$_r_rc" -gt 128 && "$(/bin/cat "$tmp/during.txt" 2>/dev/null || true)" == crbd.* \
        && -z "$(/bin/ls "$tmp/tmpdir")" ]]; then
    printf '  PASS  %-28s exit %s, nothing left behind\n' "R18 cleanup on TERM" "$_r_rc" >&2
  else
    printf '  FAIL  %-28s exit %s, left behind: %s\n' "R18 cleanup on TERM" "$_r_rc" "$(/bin/ls "$tmp/tmpdir")" >&2
    failures=$((failures + 1))
  fi

  # Case R19 — --help prints the exit-code contract, all four members.
  local _r_help=""
  _r_help="$("$0" --help)" || true
  if [[ "$_r_help" == *"0  — MATCH"* && "$_r_help" == *"1  — DRIFT"* && "$_r_help" == *"2  — N/A"* \
        && "$_r_help" == *"3  — MISSING"* && "$_r_help" != *"NOTE RESOLUTION IS"* ]]; then
    printf '  PASS  %-28s all four exits\n' "R19 --help contract" >&2
  else
    printf '  FAIL  %-28s the exit-code contract is not all printed\n' "R19 --help contract" >&2
    failures=$((failures + 1))
  fi

  # Case J — FOLDERED note in fixture mode. The note lives ONLY in a subfolder of
  # the search root — the live shape of notes/_unversioned/, and of the
  # notes/v1|v2|v3/… layout at any pre-#3698 ref.
  #   • FIXED  (recursive resolve): note found → body compares → MATCH (0). PASS.
  #   • BROKEN (flat-path only):    note "not found" → MISSING (3). FAIL.
  # A falsification case for the bucket fallback: it FAILS against the pre-fix
  # flat-only code and PASSES against this one.
  #
  # Deliberately keyed to v0.01, NOT the v0.00 every other case uses, and run in its
  # own subshell rather than through run_case (which pins v0.00 and pre-sets
  # NOTES_DIR_OVERRIDE). Both choices make the case NON-VACUOUS: v0.01 exists at the
  # foldered fixture and NOWHERE else, so if the search root failed to take effect
  # the tool would find no note and exit 3 — the case cannot pass by accidentally
  # resolving the flat v0.00 fixture.
  /bin/mkdir -p "$tmp/foldered/v0"
  /usr/bin/sed 's/v0\.00/v0.01/g' "$note" > "$tmp/foldered/v0/v0.01_RELEASE_NOTES.md"
  strip_frontmatter "$tmp/foldered/v0/v0.01_RELEASE_NOTES.md" > "$tmp/foldered_body.txt"
  ( export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" \
           NOTES_DIR_OVERRIDE="$tmp/foldered" STUB_BODY_FILE="$tmp/foldered_body.txt"
    exec "$0" v0.01 --quiet ) && rc=0 || rc=$?
  if [[ "$rc" -eq 0 ]]; then
    printf '  PASS  %-28s exit 0\n' "J foldered (fixture bucket)" >&2
  else
    printf '  FAIL  %-28s exit %s (expected 0)\n' "J foldered (fixture bucket)" "$rc" >&2
    failures=$((failures + 1))
  fi

  # ── Canonical-mode cases (G/H/I + N1/N2 + git-guard) — the compare reads the note
  #    from origin/main, NOT the working tree. Hermetic via a bare-origin sandbox
  #    (the automated-closeout.sh Test 4g precedent). Cases A–F above stay fixture-
  #    mode (NOTES_DIR_OVERRIDE set) and byte-unchanged. git is REQUIRED here — the
  #    block self-skips when git is absent (mirrors Test 4g). ──
  local GIT=/usr/bin/git
  if [[ -x "$GIT" ]]; then
    local sbx="$tmp/sandbox" origin work cnote
    origin="$sbx/origin.git"; work="$sbx/work"
    /bin/mkdir -p "$work"
    $GIT init --bare -q "$origin" 2>/dev/null
    $GIT init -q -b main "$work" 2>/dev/null || { $GIT init -q "$work"; ( cd "$work" && $GIT checkout -q -b main 2>/dev/null ); }
    /bin/mkdir -p "$work/release/releases/notes"
    cnote="$work/release/releases/notes/v0.00_RELEASE_NOTES.md"
    /bin/cp "$note" "$cnote"                    # committed body == $body_expected == $tmp/match.txt
    ( cd "$work" \
      && $GIT -c user.email=t@t -c user.name=t add -A >/dev/null 2>&1 \
      && $GIT -c user.email=t@t -c user.name=t commit -qm baseline >/dev/null 2>&1 \
      && $GIT remote add origin "$origin" >/dev/null 2>&1 \
      && $GIT push -q origin main >/dev/null 2>&1 \
      && $GIT fetch -q origin >/dev/null 2>&1 \
      && $GIT branch -q --set-upstream-to=origin/main main >/dev/null 2>&1 ) || true

    run_canon() {
      # run_canon <label> <expected-exit> <env...> — canonical mode (NO NOTES_DIR_OVERRIDE).
      local label="$1" expect="$2"; shift 2
      local rc=0
      ( unset NOTES_DIR_OVERRIDE
        export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" "$@"
        exec "$0" v0.00 --quiet ) || rc=$?
      if [[ "$rc" -eq "$expect" ]]; then
        printf '  PASS  %-28s exit %s\n' "$label" "$rc" >&2
      else
        printf '  FAIL  %-28s exit %s (expected %s)\n' "$label" "$rc" "$expect" >&2
        failures=$((failures + 1))
      fi
    }

    # Case G — canonical MATCH: published == origin/main note, working tree clean.
    #   Doubles as a REPO_ROOT-seam integrity check: had the exported REPO_ROOT NOT
    #   survived the re-exec, the tool would read the REAL repo (no v0.00 note) and
    #   return 3, not 0 — so G passing proves the seam holds across `exec "$0"`.
    run_canon "G canon match (origin/main)" 0 "REPO_ROOT=$work" "STUB_BODY_FILE=$tmp/match.txt"

    # Case H — THE FALSIFICATION CASE. Edit the WORKING-TREE note so it diverges from
    # origin/main; keep the published body == the committed (origin/main) body.
    #   • FIXED  (reads origin/main): committed == published → MATCH (0). PASS.
    #   • BROKEN (reads the working tree): edited != published → DRIFT (1). FAIL.
    # The ONLY case that distinguishes the fix from the pre-fix working-tree read —
    # it FAILS against the pre-fix code and PASSES against this one.
    /usr/bin/sed -i.bak 's/It changed\./It WAS EDITED IN THE WORKING TREE./' "$cnote" 2>/dev/null; /bin/rm -f "$cnote.bak"
    run_canon "H reads origin/main not WT" 0 "REPO_ROOT=$work" "STUB_BODY_FILE=$tmp/match.txt"
    ( cd "$work" && $GIT checkout -q -- . 2>/dev/null )   # restore the working tree

    # Case I — canonical DRIFT: published != origin/main note (working tree clean).
    run_canon "I canon drift (vs origin/main)" 1 "REPO_ROOT=$work" "STUB_BODY_FILE=$tmp/drift.txt"

    # Case L — THE CANONICAL FOLDERED CASE. Direct analogue of the live defect: the
    # note is committed to origin/main ONLY inside a bucket (notes/v0/v0.02_…),
    # never at the flat path. That was the shape of all 110 foldered corpus notes
    # before #3698; it is still the shape of the 10 notes/_unversioned/ notes, and
    # of every v1|v2|v3 note at a pre-#3698 ref — which this resolver must keep
    # reading, since it resolves at a git REF.
    #   • FIXED  (recursive ls-tree resolve): committed note found → MATCH (0). PASS.
    #   • BROKEN (flat-path only): cat-file -e misses → "note not found on
    #     origin/main or in the working tree" → MISSING (3). FAIL.
    # Keyed to v0.02, present at NO other fixture, so the case cannot pass by
    # accidentally resolving a flat note — it is non-vacuous by construction.
    local fnote fbody
    /bin/mkdir -p "$work/release/releases/notes/v0"
    fnote="$work/release/releases/notes/v0/v0.02_RELEASE_NOTES.md"
    /usr/bin/sed 's/v0\.00/v0.02/g' "$note" > "$fnote"
    fbody="$tmp/foldered_canon_body.txt"
    strip_frontmatter "$fnote" > "$fbody"
    ( cd "$work" \
      && $GIT -c user.email=t@t -c user.name=t add -A >/dev/null 2>&1 \
      && $GIT -c user.email=t@t -c user.name=t commit -qm "foldered note" >/dev/null 2>&1 \
      && $GIT push -q origin main >/dev/null 2>&1 \
      && $GIT fetch -q origin >/dev/null 2>&1 ) || true
    local _l_rc=0
    ( unset NOTES_DIR_OVERRIDE
      export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" \
             REPO_ROOT="$work" STUB_BODY_FILE="$fbody"
      exec "$0" v0.02 --quiet ) || _l_rc=$?
    if [[ "$_l_rc" -eq 0 ]]; then
      printf '  PASS  %-28s exit 0\n' "L canon foldered bucket" >&2
    else
      printf '  FAIL  %-28s exit %s (expected 0)\n' "L canon foldered bucket" "$_l_rc" >&2
      failures=$((failures + 1))
    fi

    # ── N1/N2: note absent from origin/main. Second sandbox — origin/main holds a
    #    placeholder but NO v0.00 note. ──
    local work2="$sbx/work2" origin2="$sbx/origin2.git" n2note
    /bin/mkdir -p "$work2"
    $GIT init --bare -q "$origin2" 2>/dev/null
    $GIT init -q -b main "$work2" 2>/dev/null || { $GIT init -q "$work2"; ( cd "$work2" && $GIT checkout -q -b main 2>/dev/null ); }
    /bin/mkdir -p "$work2/release/releases/notes"
    /usr/bin/printf 'placeholder\n' > "$work2/README.md"
    ( cd "$work2" \
      && $GIT -c user.email=t@t -c user.name=t add -A >/dev/null 2>&1 \
      && $GIT -c user.email=t@t -c user.name=t commit -qm base >/dev/null 2>&1 \
      && $GIT remote add origin "$origin2" >/dev/null 2>&1 \
      && $GIT push -q origin main >/dev/null 2>&1 \
      && $GIT fetch -q origin >/dev/null 2>&1 \
      && $GIT branch -q --set-upstream-to=origin/main main >/dev/null 2>&1 ) || true

    # Case N1 — note absent from origin/main AND the working tree → MISSING (exit 3).
    run_canon "N1 missing (origin+WT)" 3 "REPO_ROOT=$work2" "STUB_BODY_FILE=$tmp/match.txt"

    # Case N2 — note present in the WORKING TREE but not on origin/main (chore PR not
    # landed) → MISSING (exit 3), with a message that distinguishes it from N1.
    n2note="$work2/release/releases/notes/v0.00_RELEASE_NOTES.md"
    /bin/cp "$note" "$n2note"                   # uncommitted — in WT, absent on origin/main
    run_canon "N2 missing (WT-only note)" 3 "REPO_ROOT=$work2" "STUB_BODY_FILE=$tmp/match.txt"
    local _n2_out
    _n2_out="$( ( unset NOTES_DIR_OVERRIDE; export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" REPO_ROOT="$work2" STUB_BODY_FILE="$tmp/match.txt"; exec "$0" v0.00 --quiet ) 2>&1 || true )"
    if printf '%s' "$_n2_out" | /usr/bin/grep -q "present in the working tree"; then
      printf '  PASS  %-28s N2 message distinguishes N1\n' "N2 message" >&2
    else
      printf '  FAIL  %-28s N2 lacks WT hint: %s\n' "N2 message" "$_n2_out" >&2; failures=$((failures + 1))
    fi

    # Case G2 — origin/main lists the note but its content cannot be read (a partial
    # clone, a damaged object). That is "could not check", never a compare against
    # nothing. A copy of the sandbox, so no other case sees the missing object.
    local broken="$sbx/broken" _g_blob="" _g_rc=0 _g_out=""
    /bin/cp -R "$work" "$broken"
    _g_blob="$($GIT -C "$broken" rev-parse origin/main:release/releases/notes/v0.00_RELEASE_NOTES.md 2>/dev/null)" || true
    /bin/rm -f "$broken/.git/objects/${_g_blob:0:2}/${_g_blob:2}"
    _g_out="$( unset NOTES_DIR_OVERRIDE
               export GH="$stubdir/gh" REPO="acme/widget" REPO_ROOT="$broken" STUB_BODY_FILE="$tmp/match.txt"
               exec "$0" v0.00 --quiet 2>&1 )" || _g_rc=$?
    if [[ "$_g_rc" -eq 2 && "$_g_out" == *"canonical note unreadable"* ]]; then
      printf '  PASS  %-28s exit 2, names: the note\n' "G2 note object unreadable" >&2
    else
      printf '  FAIL  %-28s exit %s, want 2 naming the note: %s\n' "G2 note object unreadable" "$_g_rc" "$_g_out" >&2
      failures=$((failures + 1))
    fi

    # Case K — git-guard: REPO_ROOT at a repo with NO origin/main ref (remote-less)
    # → N/A (exit 2), and the reason names git/origin-main, NOT "gh offline". Proves
    # a git capability absence is not mis-reported as a gh failure — and that no
    # DRIFT_CANONICAL_REF knob is needed to exercise the guard (a remote-less repo is
    # the fixture). The stub's gh would answer the read (it stages a matching body).
    local norepo="$sbx/norepo"
    /bin/mkdir -p "$norepo"; $GIT init -q "$norepo" 2>/dev/null
    run_canon "K git-guard (no origin/main)" 2 "REPO_ROOT=$norepo" "STUB_BODY_FILE=$tmp/match.txt"
    local _k_out
    _k_out="$( ( unset NOTES_DIR_OVERRIDE; export PATH="$stubdir:$PATH" GH="$stubdir/gh" REPO="acme/widget" REPO_ROOT="$norepo" STUB_BODY_FILE="$tmp/match.txt"; exec "$0" v0.00 --quiet ) 2>&1 || true )"
    if printf '%s' "$_k_out" | /usr/bin/grep -qi "origin/main" && ! printf '%s' "$_k_out" | /usr/bin/grep -qiE "gh offline|gh unauth"; then
      printf '  PASS  %-28s git N/A names git, not gh\n' "K diagnosis" >&2
    else
      printf '  FAIL  %-28s git-guard mis-diagnoses: %s\n' "K diagnosis" "$_k_out" >&2; failures=$((failures + 1))
    fi
  else
    printf '  SKIP  %-28s (git not available)\n' "G-K canonical-mode cases" >&2
  fi

  # ─── Case S — §5.1 CONFORMANCE FIXTURE ─────────────────────────────────────
  # This is the arm that makes the portability claim falsifiable ON THE RUNNER.
  # Cases A–N compare a body against a stub; they pass whenever the two sides
  # agree, INCLUDING when both are empty — which is exactly how the GNU-side
  # fail-open hid here for multiple releases. Case S compares the transform's
  # output against BYTES COMMITTED IN THE REPO, so an empty strip cannot agree
  # with a non-empty expectation no matter which host runs it.
  #
  # Resolved relative to the sourced library, never REPO_ROOT: the canonical-mode
  # cases above export REPO_ROOT into a sandbox that has no fixture in it.
  _fx="${_CRBD_LIB_DIR}/../../../core/deploy/tools/fixtures/frontmatter-strip"
  if [[ ! -d "$_fx/cases" ]]; then
    printf '  FAIL  %-28s conformance fixture absent at %s\n' "S fixture" "$_fx/cases" >&2
    failures=$((failures + 1))
  else
    _fx_n=0; _fx_bad=0
    for _fx_case in "$_fx"/cases/*; do
      [[ -e "$_fx_case" ]] || continue
      _fx_n=$((_fx_n + 1))
      _fx_name="$(/usr/bin/basename "$_fx_case")"
      if ! /usr/bin/diff -q <(strip_frontmatter "$_fx_case") "$_fx/expected/$_fx_name" >/dev/null 2>&1; then
        printf '  FAIL  %-28s case %s diverges from its committed expectation\n' "S fixture" "$_fx_name" >&2
        _fx_bad=$((_fx_bad + 1))
      fi
    done
    failures=$((failures + _fx_bad))
    # Vacuity floor — an empty or truncated fixture dir iterates zero times and
    # would otherwise report clean.
    if [[ "$_fx_n" -lt 7 ]]; then
      printf '  FAIL  %-28s iterated only %s case(s); a short iteration passes vacuously\n' "S fixture" "$_fx_n" >&2
      failures=$((failures + 1))
    elif [[ "$_fx_bad" -eq 0 ]]; then
      printf '  PASS  %-28s %s/%s cases byte-identical (S1-S5)\n' "S fixture" "$_fx_n" "$_fx_n" >&2
    fi
  fi

  if [[ "$failures" -eq 0 ]]; then
    printf 'check-release-body-drift self-test: ALL PASS\n' >&2
    exit 0
  fi
  printf 'check-release-body-drift self-test: %s FAILURE(S)\n' "$failures" >&2
  exit 1
}

# ─── Arg parse ───────────────────────────────────────────────────────────────

VERSION=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --self-test) self_test ;;
    --quiet) QUIET=1; shift ;;
    --help|-h) usage ;;
    -*) die "unknown flag: $1 (try --help)" ;;
    *) VERSION="$1"; shift ;;
  esac
done

[[ -n "$VERSION" ]] || die "required: <version> (e.g. v2.37)"

# NOTES_DIR_OVERRIDE is a fixture-mode test seam (self-test points it at a fixture
# dir; setting it bypasses the origin/main canonical read). NO production caller
# sets it. NOTE_PATH is the working-tree path (fixture read + the N2 "present in
# working tree" probe); NOTE_REL is the repo-root-relative path for `git show`.
#
# These are the FLAT-path defaults, kept so the exit-3 diagnostics name a canonical
# location even when nothing resolved. The live paths are resolved below via
# resolve_note_worktree / resolve_note_ref, which fall back through the subfolder
# buckets; the override dir flows into the resolver as its search root, so the
# self-test seam keeps working unchanged.
NOTE_SEARCH_DIR="${NOTES_DIR_OVERRIDE:-$NOTES_DIR}"
NOTE_PATH="${NOTE_SEARCH_DIR}/${VERSION}_RELEASE_NOTES.md"
NOTE_REL="${NOTES_REL}/${VERSION}_RELEASE_NOTES.md"

# ─── Resolve gh; N/A (exit 2) when absent ────────────────────────────────────

# Tested first: under `set -u` an unset HOME ends find_gh with exit 1, which is DRIFT.
[[ -n "${HOME:-}" ]] \
  || na "N/A: ${VERSION} — HOME is not set, so gh cannot find its stored sign-in; body-drift check skipped (never FAIL)"
GH="${GH:-$(find_gh)}"
if [[ -z "$GH" || ! -x "$GH" ]]; then
  na "N/A: ${VERSION} — gh not on PATH; body-drift check skipped (never FAIL; mirrors Check 32/39 gh-guard)"
fi

# ─── Resolve the canonical note body (fixture mode | origin/main) ────────────
# Ordering is load-bearing: fixture-mode → git-guard → note-existence → content.

if [[ -n "${NOTES_DIR_OVERRIDE:-}" ]]; then
  # ── Fixture mode (TEST ONLY): filesystem read. Flat-first, so a flat fixture
  #    resolves byte-identically to pre-change; foldered fixtures now resolve too. ──
  _fx_note=""
  _fx_note="$(resolve_note_worktree "$NOTE_SEARCH_DIR" "$VERSION")" || _fx_note=""
  if [[ -z "$_fx_note" ]]; then
    die "${VERSION} — in-repo note not found at ${NOTE_PATH} or any subfolder of ${NOTE_SEARCH_DIR} (Stage 13 chore PR may not have landed)"
  fi
  NOTE_PATH="$_fx_note"
  CANONICAL_BODY="$(strip_frontmatter "$NOTE_PATH")"
else
  # ── Canonical mode: read the committed note from origin/main (AC; §5.1). ──
  # git-guard (mirrors the gh-guard): git unusable / the ref unresolvable is a
  # CAPABILITY absence, not an artifact absence ⇒ N/A (exit 2), never FAIL. This
  # probe is REQUIRED because `git show`/`cat-file -e` return 128 for BOTH an
  # absent ref AND an absent path — without a separate rev-parse the "no remote"
  # case (N3) would masquerade as a missing note (N2).
  if ! command -v git >/dev/null 2>&1 \
     || ! git -C "$REPO_ROOT" rev-parse --verify --quiet "$CANONICAL_REF" >/dev/null 2>&1; then
    na "${VERSION} — ${CANONICAL_REF} unresolvable (no git / no remote-tracking ref); canonical note unreadable at tool layer — N/A (never FAIL; a git capability absence, NOT gh)"
  fi

  # MISSING (exit 3): note absent AT origin/main — anywhere under the notes dir,
  # flat or foldered. The ref resolved just above, so an empty resolve here is a
  # genuinely-absent note (not an absent ref, and no longer a foldered one).
  # Distinguish N2 (present in the working tree — chore PR not landed) from N1;
  # the N2 probe recurses too, so a foldered WT-only note is diagnosed as N2.
  _resolved_rel=""
  _resolved_rel="$(resolve_note_ref "$CANONICAL_REF" "$VERSION")" || _resolved_rel=""
  if [[ -z "$_resolved_rel" ]]; then
    _wt_note=""
    _wt_note="$(resolve_note_worktree "$NOTE_SEARCH_DIR" "$VERSION")" || _wt_note=""
    if [[ -n "$_wt_note" ]]; then
      die "${VERSION} — note not on ${CANONICAL_REF} under ${NOTES_REL}/ (present in the working tree at ${_wt_note}; the Stage 13 chore PR has not landed). Canonical source is ${CANONICAL_REF}."
    fi
    die "${VERSION} — note not found on ${CANONICAL_REF} or in the working tree, under ${NOTES_REL}/ or any of its subfolders"
  fi
  NOTE_REL="$_resolved_rel"

  # Content read — rc-GUARDED. An unguarded `git show` in $() aborts the whole
  # script under `set -euo pipefail` (rc=128 propagates through the pipe via
  # pipefail), which would fall through to every consumer's `*`→finding branch.
  # After a confirmed existence, a non-zero here means a corrupt object / partial
  # clone ⇒ N/A (never a false OK).
  _cbody_rc=0
  CANONICAL_BODY="$(git -C "$REPO_ROOT" show "${CANONICAL_REF}:${NOTE_REL}" 2>/dev/null | strip_frontmatter)" || _cbody_rc=$?
  if [[ "$_cbody_rc" -ne 0 ]]; then
    na "${VERSION} — reading ${CANONICAL_REF}:${NOTE_REL} failed (rc=${_cbody_rc}; corrupt object / partial clone); canonical note unreadable at tool layer — N/A (never FAIL; a git capability absence, NOT gh)"
  fi
fi

# ─── Read the published Release: one REST read, classified ───────────────────
# Every step here is guarded: under `set -e` an unguarded failure exits 1, and
# exit 1 means DRIFT.

# rest_get <api-path> — ONE `gh api -i` read. Returns 0 only when GitHub answered,
# with the response in $REST_TMP/out. Otherwise returns 1 with the HTTP status in
# REST_STATUS (- when there was none) and the cause, named, in REST_WHY.
rest_get() {
  local rc=0 line="" class="" sub="" reason=""
  # A caller's forced colour or forced terminal would put escape codes in the JSON.
  GH_FORCE_TTY="" CLICOLOR_FORCE=0 "$GH" api -i "$1" >"$REST_TMP/out" 2>"$REST_TMP/err" || rc=$?
  line="$(host_refusal_class rest "$REST_TMP/out" "$REST_TMP/err" "$rc" 2>/dev/null)" || line=""
  IFS=$'\t' read -r class sub REST_STATUS reason <<<"$line" || true
  case "$class" in
    answered) return 0 ;;
    refused-quota)
      REST_WHY="GitHub REST quota refused the read (${class} ${sub}, HTTP ${REST_STATUS}): ${reason}" ;;
    failed-transport)
      if [[ "$(/bin/cat "$REST_TMP/err")" == *"unable to expand placeholder"* ]]; then
        REST_WHY="gh could not tell which repository to read; set REPO=<owner>/<repo>"
      else
        REST_WHY="gh got no response from the GitHub REST API (${class}): ${reason}"
      fi ;;
    failed-other)
      if [[ "$REST_STATUS" == "-" && "$rc" -eq 4 ]]; then
        REST_WHY="gh is not signed in (${class}, gh exit 4); run gh auth login"
      else
        REST_WHY="GitHub REST read failed (${class}, HTTP ${REST_STATUS}): ${reason}"
      fi ;;
    *)
      REST_STATUS="-"
      REST_WHY="the refusal classifier lib/host-refusal-class.sh could not run (gh exit ${rc})" ;;
  esac
  return 1
}

REST_STATUS="-"; REST_WHY=""
REST_TMP="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/crbd.XXXXXX" 2>/dev/null)" \
  || na "N/A: ${VERSION} — no temporary directory could be made for the GitHub read; could not check (never FAIL)"
trap '/bin/rm -rf "$REST_TMP"' EXIT

# With REPO unset, gh fills {owner}/{repo} from the git remote itself, with no
# request. The tag is percent-encoded, so no character in it can end the path early.
if [[ -n "${REPO:-}" ]]; then _rest_repo="repos/${REPO}"; else _rest_repo='repos/{owner}/{repo}'; fi
_rest_tag="$(/usr/bin/python3 -c 'import sys, urllib.parse as u; print(u.quote(sys.argv[1], safe=""))' "$VERSION" 2>/dev/null)" \
  || na "N/A: ${VERSION} — /usr/bin/python3 could not run; could not check (never FAIL)"

if ! rest_get "${_rest_repo}/releases/tags/${_rest_tag}"; then
  if [[ "$REST_STATUS" != "404" ]]; then
    na "N/A: ${VERSION} — published body unreadable: ${REST_WHY}; could not check (never FAIL)"
  fi
  # A 404 alone does not say WHAT is absent (see ABSENCE in the header).
  if rest_get "${_rest_repo}/releases?per_page=1"; then
    # Only a JSON list is an answer; a proxy page or a cut-off body shows nothing.
    if host_response_body "$REST_TMP/out" | /usr/bin/python3 -c '
import json, sys
seen = json.loads(sys.stdin.buffer.read().decode("utf-8"))
shown = [r for r in seen if r["tag_name"] == sys.argv[1] and not r["draft"]]
named = isinstance(seen, list) and all(isinstance(r["tag_name"], str) for r in seen)
sys.exit(0 if named and not shown else 1)
' "$VERSION" 2>/dev/null; then
      die "${VERSION} — no published GitHub Release for this tag (Surface 1 not emitted; re-emit via Mode F or §5.6)"
    fi
    REST_WHY="GitHub answered, but not with a Release list that leaves this tag out"
  fi
  na "N/A: ${VERSION} — GitHub answered 404 for the tag, and the repository's Release list could not be read to confirm it: ${REST_WHY}; could not check (never FAIL)"
fi

# ─── Compute equality: published body vs frontmatter-stripped note ───────────
# A null body is an empty body. An answer that does not name this tag and hold a text
# or null body is not this Release's body → N/A, never a compare against it.

PUBLISHED_BODY="$(host_response_body "$REST_TMP/out" | /usr/bin/python3 -c '
import json, sys
seen = json.loads(sys.stdin.buffer.read().decode("utf-8"))
if seen["tag_name"] != sys.argv[1]: sys.exit(1)   # another Release, or not a Release
body = seen["body"]
sys.stdout.buffer.write(("" if body is None else body).encode("utf-8"))
' "$VERSION" 2>/dev/null)" \
  || na "N/A: ${VERSION} — published body unreadable: GitHub answered (HTTP ${REST_STATUS}) but the response holds no readable Release body; could not check (never FAIL)"
# CANONICAL_BODY was resolved above (origin/main in canonical mode, fixture file in
# fixture mode) — do not re-read the working tree here.

# ─── VACUOUS COMPARE (exit 1): BOTH sides empty ──────────────────────────────
# Ordered ABOVE the equality test deliberately: after it, the double-empty case
# has already been consumed by the `==` branch and is unrecoverable.
#
# Two empty strings compare equal, so the branch below would report OK — "no
# drift" established by comparing nothing against nothing. That is not weak
# evidence for the §5.1 invariant, it is the ABSENCE of evidence, and it is the
# precise fail-open this tool's own runner-pin header is named after: on the
# runner where the retired strip degraded, this compare returned 0 for every
# release with no diagnostic. The transform was repaired; this compare was not,
# so the tool the repair is named after remained the one caller that could still
# pass on nothing. Its two siblings (the publisher's EMPTY-BODY GUARD and the
# re-emitter's ABORT) already refuse the empty case before acting.
#
# ONLY the double empty is unfalsifiable. A non-empty published body against an
# empty canonical one — or the converse — is ordinary drift, and the branch below
# already reports it correctly with a diff; this guard must not swallow those.
#
# The canonical side can never be LEGITIMATELY empty: §5.1's transform is
# fail-CLOSED (S4 — fewer than two `^---$` fences yields empty), so an empty
# canonical body means the note is not a §5.1 note, never that its body is
# genuinely blank. That is a real finding an operator must act on, which is why it
# takes the FINDING exit rather than an N/A: exit 2 means a required CAPABILITY was
# absent and both were present here, and exit 3 routes to "Check 32 owns existence"
# in the standing audit, which would misattribute a malformed note to a missing
# artifact. Exit 1 keeps the enum's contract — a genuine §5.1 finding, gated by
# $RELEASE_BODY_DRIFT_MODE and counted — while the message states the real cause.
if [[ -z "$(trim_trailing_newline "$CANONICAL_BODY")" && -z "$(trim_trailing_newline "$PUBLISHED_BODY")" ]]; then
  warn "DRIFT: ${VERSION} — VACUOUS COMPARE: the published Release body AND the frontmatter-stripped in-repo note are BOTH EMPTY. Equality here proves nothing about the §5.1 invariant (release-notes-standard.md § 5.1)."
  warn "       The canonical side cannot be legitimately empty: the § 5.1 strip is fail-CLOSED (S4) and yields empty only when the note carries fewer than two '^---\$' fences."
  warn "       Repair the note's fences, then re-emit per §5.6 (gh release edit) or release-executor Mode F. This check does not re-emit."
  exit 1
fi

if [[ "$(trim_trailing_newline "$PUBLISHED_BODY")" == "$(trim_trailing_newline "$CANONICAL_BODY")" ]]; then
  say "OK: ${VERSION} — published Release body matches the frontmatter-stripped in-repo note (§5.1 invariant holds)"
  exit 0
fi

# ─── DRIFT (exit 1): bodies differ — flag, never re-emit ─────────────────────

warn "DRIFT: ${VERSION} — published Release body != frontmatter-stripped in-repo note (release-notes-standard.md §5.1)."
warn "       Detective-only: re-emit per §5.6 (gh release edit) or release-executor Mode F. This check does not re-emit."
if command -v diff >/dev/null 2>&1; then
  warn "       --- in-repo note (stripped) vs published Release body (first 20 diff lines) ---"
  diff <(printf '%s\n' "$CANONICAL_BODY") <(printf '%s\n' "$PUBLISHED_BODY") 2>/dev/null \
    | /usr/bin/head -20 | /usr/bin/sed 's/^/       /' >&2 || true
fi
exit 1
