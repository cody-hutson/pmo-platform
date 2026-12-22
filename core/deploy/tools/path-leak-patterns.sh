#!/usr/bin/env bash
# path-leak-patterns.sh — shared path-leak detection primitive (#529).
#
# Consumed by (the BEHAVIORAL consumers — each one evaluates the predicate; the first
# three source this file, the rest run its --scan-file arm):
#   - core/deploy/deploy.sh Check 43 (path-portability) — the tracked-file surface.
#   - core/hooks/block-gh-path-leak.sh (#1137) — the gh issue/PR-ops surface.
#   - core/hooks/block-scope-segregation.sh (ADR-091) — the tracker-filing surface.
#   - the release-hub pre-spawn brief scan — via --scan-file, over one rendered brief.
#   - the intake-desk Mode C self-scan — via --scan-file, over one rendered body file.
#   - core/skills/finops-usage-extractor/scripts/rank-command-templates.sh — via
#     --scan-file, over each file it renders.
#
# Seam contract (per the Stage-5 + adversarial review): the regex CONSTANTS and the
# path_leak_line_is_exempt() PREDICATE are SHARED across every consumer surface. Each
# consumer supplies its OWN corpus (which lines to scan) and its OWN file-/surface-
# allowlist.
#
# Three leak classes (the path-portability family; host-axis sibling = the
# host-binding-leak class, knowledge-architecture.md §4.1):
#   MACHINE      — an absolute machine path carrying a username segment, in its slash
#                  form (/Users/<u>, /home/<u>) or in the hyphen-encoded form a harness
#                  uses when it names a directory after a path (-Users-<u>-…, -home-<u>-…,
#                  optionally behind a listed root prefix) — a non-portable local path.
#   RAWROOT      — a raw workspace root ($HOME/Claude, ${HOME}/Claude, ~/Claude) used
#                  OUTSIDE the sanctioned ${VAR:-$HOME/Claude...} default-expansion.
#   INSTANCE_REL — a BARE relative operator-instance path (pmo-instance/...,
#                  personal/analysis/..., personal/harness/...) with no
#                  $HOME/~//Users prefix. This is the originating-leak class that the
#                  MACHINE/RAWROOT patterns miss; promoted into the shared primitive
#                  per the operator's scope-lock so EVERY consuming surface catches it.
#
#                  BOTH-FORMS WINDOW: CLOSED. The operator-instance home relocated
#                  from the personal namespace to the workspace-root leaf
#                  `pmo-instance`. Both leaves were recognized simultaneously for the
#                  length of the corpus rewrite, and the legacy member is removed here
#                  PENDING the operator's attestation that the instance has migrated.
#                  That attestation is NOT yet given: it is an explicit sign-off at the
#                  Stage 12 Execute gate, still ahead of this release. No gate inside
#                  the release can see an operator's filesystem, which is exactly why
#                  the precondition converts to a sign-off there rather than to a check
#                  here. If it cannot be given, THIS REMOVAL is the thing to drop.
#
#                  WHAT THAT COSTS, STATED PLAINLY. A member removal NARROWS what this
#                  predicate flags. A bare legacy-form path is no longer detected as
#                  operator-local by any consuming surface, so an instance that has
#                  NOT migrated is no longer protected on that form. Re-opening the
#                  window is a one-member addition and is safe at any time; that is the
#                  correct response if an un-migrated instance is discovered.
#
#                  The two `personal/` SIBLING leaves are unaffected and stay — see the
#                  alternation block below for why they are a separate question.
#
# Run directly with --self-test to verify the patterns + predicate.

# Absolute machine path with a username segment. NO username is exempt: a home path is
# flagged whatever account name it carries, on BOTH the /Users/ and /home/ forms and on
# their hyphen-encoded spellings — within the segment shape the MACHINE pattern matches:
# a lowercase initial followed by one or more characters drawn ONLY from [a-z0-9._-]. A
# capitalised or non-alpha initial, a single-character segment, and any segment whose
# run is interrupted by a character outside that class — an internal capital, for
# instance — are NOT matched. That boundary is a property of the pattern, not of the
# exemption. The hyphen-encoded spelling is matched only where the encoded home begins
# the line, follows a character that is not a letter, digit, underscore or hyphen, or
# follows the double hyphen that joins a nested encoded path, optionally behind one
# listed root prefix: -var-, -usr-, -mnt-<drive>-, -<drive>- or -System-Volumes-Data-
# (the /var/home, /usr/home, WSL, Git Bash and macOS data-volume layouts). Three
# boundaries are deliberate and asserted in the self-test. A home under any other parent
# encodes with a letter or digit glued directly before the encoded home and is NOT
# matched, because that shape cannot be told from a kebab slug; a home on an external
# volume is the known case. A single-dash flag-like token after a space IS matched, with
# or without a listed root prefix, and takes the marker. And the encoding erases segment
# boundaries, so a single-character username followed by a further segment is matched in
# this spelling, though not in the slash form. A username can never distinguish a
# fixture from a real path, because the two are the same string — so a line that
# legitimately must carry a flagged form (a worked example of the leak itself, a test
# payload) declares the per-line 'path-leak: allow' marker.
PATH_LEAK_RE_MACHINE='((/Users/|/home/)[a-z][a-z0-9._-]+|(^|[^A-Za-z0-9_-]|[A-Za-z0-9]-)-((var|usr|mnt-[a-z]|[a-z]|System-Volumes-Data)-)?(Users|home)-[a-z][a-z0-9._-]+)'

# Raw workspace-root form ($HOME/Claude, ~/Claude). DEFINED for reference but NOT in
# the active scan (see path_leak_scan_line) — $HOME/Claude is the portable canonical
# default (resolves per-user), not a machine-specific leak.
PATH_LEAK_RE_RAWROOT='(\$HOME|\$\{HOME\}|~)/Claude'

# Bare relative operator-instance path (no leading $HOME / ~ / /). Word-boundary
# anchored: it requires the literal 'pmo-instance' (etc.), so 'personal opinion' /
# 'personalization' never match. The near-miss guard is the pre/post character class,
# NOT a trailing-slash anchor — every member is a bare stem and stays symmetric with
# its siblings.
#
# The pre-class excludes '/', so a member never double-matches inside a longer path
# and a ROOTED spelling ('${WORKSPACE_ROOT}/pmo-instance') never matches at all. That
# is the rewrite rule for every site the relocation touched: PRESERVE THE ROOTED SHAPE
# and the line is exempt by construction, needing no per-line marker.
#
# The two `personal/` SIBLING leaves are retained on purpose and are NOT part of the
# window that just closed. Their registered tokens moved elsewhere under earlier
# decisions, so they are vestigial in the tracked corpus — but they still protect an
# instance predating those moves, and each costs exactly one alternation member.
# Removing them is an unrelated cleanup with its own precondition.
#
# Adding a member can only WIDEN what flags; removing one NARROWS it. Widening is
# safe at any time; narrowing strands whatever the removed member protected.
PATH_LEAK_RE_INSTANCE_REL='(^|[^A-Za-z0-9._/-])(pmo-instance|personal/analysis|personal/harness)(/|[^A-Za-z]|$)'

# path_leak_line_is_exempt <line> → 0 (exempt) / 1 (a real leak).
# Shared exemptions: an explicit 'path-leak: allow' marker; the sanctioned
# ${VAR:-$HOME/Claude...} default-expansion; a ${PARAM} reference. A USERNAME is
# NEVER an exemption — the marker is the sole content-level fixture escape (#5075).
# Per-surface corpus/file allowlists are the consumer's job (NOT here).
path_leak_line_is_exempt() {
  local line="$1"
  case "$line" in
    *'path-leak: allow'*)                  return 0 ;;  # explicit per-line marker
    *'${'*':-'*'$HOME/Claude'*'}'*)        return 0 ;;  # sanctioned default-expansion
    *'${'*':-'*'${HOME}/Claude'*'}'*)      return 0 ;;
  esac
  return 1
}

# path_leak_scan_line <line> → 0 if the line carries a NON-EXEMPT leak, else 1.
# The single entry point every consumer reaches, directly or through --scan-file (so the
# match-then-exempt orchestration lives in one place, per the adversarial CD-2 simplification).
#
# ACTIVE classes: MACHINE + INSTANCE_REL — the machine-specific leak classes.
# RAWROOT ($HOME/Claude, ~/Claude) is intentionally EXCLUDED from the active scan:
# verified at Engineering (DevTest over the live script surface), $HOME/Claude is the
# PORTABLE canonical default — it resolves per-user, and appears legitimately in
# default-definitions (DEFAULT_WORKSPACE_ROOT="${HOME}/Claude"), --help text, and
# comments. Flagging it produces false positives, not leaks. The constant stays
# defined for a surface that explicitly opts to flag raw-root usage.
path_leak_scan_line() {
  local line="$1"
  if grep -qE "${PATH_LEAK_RE_MACHINE}|${PATH_LEAK_RE_INSTANCE_REL}" <<<"$line"; then
    path_leak_line_is_exempt "$line" && return 1
    return 0
  fi
  return 1
}

# path_leak_scan_file <path> → 0 clean · 1 at least one non-exempt leak · 2 unreadable.
# Whole-file arm over path_leak_scan_line, for a caller holding a rendered artifact
# rather than a stream of lines — the release-hub pre-spawn brief scan is the first.
# Every hit is printed (<path>:<line>: <first 100 chars>), not just the first: a caller
# repairing a rendered brief should not have to re-scan once per leak.
#
# Three exit values, not two, and the third is the load-bearing one. A scanner that
# reports CLEAN on a file it could not read is the broken-probe shape this platform
# rejects — failure-to-run and pass must never return the same code. Unreadable is
# therefore exit 2, distinct from both clean (0) and dirty (1).
path_leak_scan_file() {
  local f="${1:-}" n=0 hits=0 line
  if [ -z "$f" ] || [ ! -f "$f" ] || [ ! -r "$f" ]; then
    printf 'path-leak-patterns.sh: cannot read file for scan: %s\n' "${f:-<no path given>}" >&2
    return 2
  fi
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n+1))
    if path_leak_scan_line "$line"; then
      printf '%s:%s: %s\n' "$f" "$n" "$(printf '%s' "$line" | sed 's/^[[:space:]]*//' | cut -c1-100)"
      hits=$((hits+1))
    fi
  done < "$f"
  [ "$hits" -eq 0 ] && return 0
  return 1
}

# --- self-test (run directly; not executed when sourced) ---
_path_leak_self_test() {
  local fails=0 n=0
  # expect_leak <desc> <line>
  expect_leak() { n=$((n+1)); if path_leak_scan_line "$2"; then echo "  ✓ FLAG: $1"; else echo "  ✗ MISS (should flag): $1 — [$2]"; fails=$((fails+1)); fi; }
  expect_clean() { n=$((n+1)); if path_leak_scan_line "$2"; then echo "  ✗ FALSE-POSITIVE (should pass): $1 — [$2]"; fails=$((fails+1)); else echo "  ✓ PASS: $1"; fi; }

  echo "MACHINE:"
  expect_leak  "real /Users/<op> path"            'see /Users/operator/Claude/x.md'
  expect_leak  "real /home/<op> path"             'cd /home/operator/work'
  # The two arms below are a FALSIFICATION PAIR, not two unrelated assertions: the three
  # input strings are byte-identical across both arms, and the ONLY difference is the
  # marker. That is what proves the verdict turns on the marker rather than on the
  # username. Arm 1 — a genuine home path under a FORMER fixture username is caught
  # (the #5075 defect: these three passed silently while the username list existed).
  expect_leak  "former-fixture user /Users/testuser" 'export H=/Users/testuser/Claude'
  expect_leak  "former-fixture user /Users/foo"      'p=/Users/foo/bar'
  expect_leak  "former-fixture user /home/user"      'd=/home/user/x'
  # Arm 2 — the SAME three inputs stay exempt when the line carries the marker.
  expect_clean "same input + marker: /Users/testuser" 'export H=/Users/testuser/Claude  # path-leak: allow'
  expect_clean "same input + marker: /Users/foo"      'p=/Users/foo/bar  # path-leak: allow'
  expect_clean "same input + marker: /home/user"      'd=/home/user/x  # path-leak: allow'
  echo "MACHINE (hyphen-encoded spelling):"
  expect_leak  "hyphen -Users-<op> (harness scratch repro)"  'see ${SCRATCH_BASE}/../-Users-operator-Claude/abc/scratchpad'
  expect_leak  "hyphen -Users-<op> at line start"            '-Users-operator-Claude-pmo-platform'
  expect_leak  "hyphen -home-<op> at line start"             '-home-operator-work-repo'
  expect_leak  "hyphen form after a slash"                   'ls ~/.claude/projects/-Users-operator-Claude-x/'
  expect_leak  "nested join (encoded tmp path)"              '-private-tmp-claude-501--Users-operator-Claude-x'
  expect_leak  "nested join, Linux"                          '-tmp-x--home-operator-repo'
  expect_leak  "bare home-dir launch at end of line"         'cwd=-Users-operator'
  expect_leak  "hyphen form as a JSON value"                 '{"project_dir":"-Users-operator-Claude-x"}'
  expect_clean "same repro + marker"                         'see ${SCRATCH_BASE}/../-Users-operator-Claude/abc/scratchpad  # path-leak: allow'
  # Root-prefixed homes: a home whose parent is a listed root.
  expect_leak  "WSL home (-mnt-<drive>- root)"               'ls -mnt-c-Users-operator-Claude-x'
  expect_leak  "Git Bash home (-<drive>- root)"              'see -c-Users-operator-Claude-x/'
  expect_leak  "/var/home layout"                            '-var-home-operator-repo'
  expect_leak  "/usr/home layout"                            '-usr-home-operator-repo'
  expect_leak  "macOS data-volume firmlink"                  '-System-Volumes-Data-Users-operator-Claude-x'
  expect_leak  "nested join behind a WSL root"               '-private-tmp-claude-501--mnt-c-Users-operator-x'
  # Boundary assertions: measured, deliberate, flipped only on purpose.
  expect_leak  "flag-like token after a space (accepted over-match, R1)"          'run x -home-dir'
  expect_clean "same flag line + marker (R1 rescue)"                              'run x -home-dir  # path-leak: allow'
  expect_leak  "flag-like token behind a drive root (accepted over-match, R1)"    'run x -c-home-dir'
  expect_leak  "double-dash kebab (accepted over-match)"                          'foo--home-bar'
  expect_leak  "single-char name runs on (hyphen spelling only)"                  '-Users-j-x'
  expect_clean "letter glued before -Users- (accepted miss, R5)"                  'x-Users-operator-y'
  expect_clean "external-volume home (accepted miss: arbitrary parent)"           '-Volumes-Backup-Users-operator-Claude-x'
  # Must-not-fire near-misses.
  expect_clean "kebab -home- slug (this release)"            'path-leak-scan-reads-every-home-path-spelling'
  expect_clean "kebab -home- slug (sibling release)"         'branch in-repo-home-is-guarded'
  expect_clean "kebab var-home slug"                         'set-var-home-dir'
  expect_clean "kebab mnt-c-Users slug"                      'via-mnt-c-Users-guide'
  expect_clean "kebab usr-home slug"                         'the-usr-home-page'
  expect_clean "long flag --home-dir"                        'useradd --home-dir /srv/x'
  expect_clean "bare --home flag"                            'pip install --home x'
  expect_clean "TitleCase slug with -Users-"                 'see Managing-Users-and-groups'
  expect_clean "lowercase users prose"                       'a multi-users-guide page'
  expect_clean "capitalised segment after -Users-"           '-Users-Shared-cache'
  echo "RAWROOT (portable — NOT flagged; \$HOME/Claude is the canonical per-user default):"
  expect_clean "raw \$HOME/Claude (portable default)" 'p="$HOME/Claude/notes.md"'
  expect_clean "raw ~/Claude (portable)"              'see ~/Claude/notes'
  expect_clean "default-definition assignment"        'readonly DEFAULT_WORKSPACE_ROOT="${HOME}/Claude"'
  expect_clean "sanctioned \${VAR:-\$HOME/Claude}"    'f="${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/personal/pmo-instance/x"'
  echo "INSTANCE_REL:"
  # WINDOW CLOSED — the legacy leaf is NO LONGER a member, and that is asserted here
  # rather than left to be inferred from the member's absence. An assertion is what
  # makes the narrowing visible in a diff and reversible on purpose: if this arm ever
  # needs to flip back to expect_leak, re-adding the member is the whole change.
  expect_clean "bare personal/pmo-instance/ (window CLOSED — no longer flagged)" \
                                                  'lives at personal/pmo-instance/roadmaps/skill-suite.md'
  expect_leak  "bare personal/analysis/"          'output to personal/analysis/run.md'
  expect_clean "personal opinion (near-miss)"     'in my personal opinion this is fine'
  expect_clean "personalization (near-miss)"      'see personalization settings'
  expect_clean "rooted /…/personal/pmo-instance"  'f="${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/personal/pmo-instance"'
  # The workspace-root leaf, asserted with the SAME shape the legacy leaf used to be,
  # so the surviving member is exercised exactly as its predecessor was. The near-miss
  # arms are the ones that earn their keep: the member is a bare stem, so anything that
  # merely CONTAINS the letters must stay clean.
  expect_leak  "bare pmo-instance/ (new home)"    'lives at pmo-instance/roadmaps/skill-suite.md'
  expect_leak  "bare pmo-instance, end of line"   'the instance home is pmo-instance'
  expect_clean "rooted /…/pmo-instance (new)"     'f="${CLAUDE_WORKSPACE_ROOT:-$HOME/Claude}/pmo-instance"'
  expect_clean "rooted \${WORKSPACE_ROOT}/pmo-instance" 'd="${WORKSPACE_ROOT}/pmo-instance/hub-state"'
  expect_clean "hyphen-run near-miss"             'the my-pmo-instance directory is unrelated'
  expect_clean "word-continuation near-miss"      'see pmo-instances plural form'
  expect_clean "dotted near-miss"                 'the file is called x.pmo-instance.json'
  echo "MARKER:"
  expect_clean "path-leak: allow marker"          'see /Users/operator/x  # path-leak: allow'

  # expect_scan <desc> <expected-rc> <file>
  expect_scan() {
    n=$((n+1)); local rc=0
    path_leak_scan_file "$3" >/dev/null 2>&1 || rc=$?
    if [ "$rc" = "$2" ]; then echo "  ✓ rc=$rc: $1"
    else echo "  ✗ rc=$rc (expected $2): $1"; fails=$((fails+1)); fi
  }
  echo "SCAN-FILE (whole-file arm; three distinct exit values):"
  local _sf; _sf="$(mktemp -d)"
  printf 'see core/hooks/block-gh-path-leak.sh\np="$HOME/Claude/pmo-platform"\n' > "${_sf}/clean.txt"
  printf 'context\nref /Users/operator/Claude/notes.md\n'                        > "${_sf}/dirty.txt"
  expect_scan "clean file -> 0"                 0 "${_sf}/clean.txt"
  expect_scan "dirty file -> 1"                 1 "${_sf}/dirty.txt"
  expect_scan "missing file -> 2 (never 0)"     2 "${_sf}/does-not-exist.txt"
  rm -rf "$_sf"

  echo ""
  if [ "$fails" -eq 0 ]; then echo "SELF-TEST PASS ($n cases)"; return 0; else echo "SELF-TEST FAIL ($fails/$n)"; return 1; fi
}

if [ "${BASH_SOURCE[0]}" = "${0}" ]; then
  case "${1:-}" in
    --self-test)  _path_leak_self_test ;;
    --scan-file)  path_leak_scan_file "${2:-}" ;;
    "")           echo "path-leak-patterns.sh — source me, or run --self-test / --scan-file <path>"; exit 0 ;;
    # An UNKNOWN flag exits 2, never 0. A caller invoking --scan-file against a copy
    # predating that arm would otherwise get exit 0 — indistinguishable from a clean
    # scan (verified: the pre-change default arm returned 0 on a genuinely dirty file).
    # This closes the hazard for every copy at or after this version; it CANNOT repair
    # a copy that predates it, so a caller must also assert the arm exists before
    # trusting a verdict from a copy it did not ship with.
    *)            echo "path-leak-patterns.sh: unknown flag '$1' — expected --self-test or --scan-file <path>." >&2
                  echo "  A copy that does not recognize a flag is OLDER than its caller expects; treat its result as UNKNOWN, never as clean." >&2
                  exit 2 ;;
  esac
fi
