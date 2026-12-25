#!/usr/bin/env bash
set -euo pipefail
# test_verify_release_plan.sh — tests for the plan-driven verification executor
# (verify-release-plan.sh, sub-task #3175).
#
# Groups:
#   (G1) FAMILY DISPATCH — the canonical fixture exercises all five check
#        families; assert each family's expected verdict (per-issue PASS/FAIL,
#        deferred SKIP, runtime-suite SKIP, integration/CIAC PASS). Proves the
#        thin-dispatcher registry routes every family AND that the honesty
#        contract holds (a threshold-missing per-issue check FAILs — no
#        fabricated PASS; a declared-deferred method SKIPs).
#   (G2) TABLE-SHAPE TOLERANCE (m-5) — the executor parses BOTH the enriched
#        per-issue-subsection form (grouping from the enclosing #N header, no
#        Issue column) AND the canonical Issue-column table. Assert per-issue
#        grouping is well-formed under both.
#   (G3) EXIT-CODE + SCHEMA — a fixture carrying a FAIL exits 3; --version prints
#        the SCHEMA_VERSION; a clean all-PASS/SKIP synthetic exits 0.
#  (G10) #6383 — the header-trap regression arm the landed positional fix
#        shipped without; the runtime-suite verdict floor (PASS unreachable,
#        prose route retired, executable rows no longer stolen); the roll-up
#        denominator; and FCM intent read as a DECLARATION rather than
#        inferred from annotation prose or a filename segment. Six mutation
#        arms, one per property limb.
#   (G4) CIAC EXECUTION — the integration handler runs CIAC-1's grep method
#        (quote-aware; a pattern with a `|` alternation and spaces stays one arg)
#        and grades it on the co-occurrence threshold.
#   (G5) DEPLOY-CHECK DELEGATION — the sync and regression families delegate to
#        deploy.sh --check, here a fast stub: a non-zero exit renders FAIL and an
#        overall exit 3 rather than an internal error, and the check runs once per
#        invocation however many sync and regression rows share it.
#   (G6) FCM DELIVERY — declared File-Change-Matrix ADDs vs the merged diff.
#        Eleven fixture arms covering the verdict lattice, ONE non-synthetic
#        historical replay against the release that motivated the family, and
#        EIGHT mutation arms. Group id is G6 because G5 is already taken by the
#        deploy-check delegation group below.
#
#        THE MUTATION ARMS ARE THE POINT. A fixture arm proves the code returns
#        the expected verdict; it does not prove the verdict is OBSERVED by
#        anything. Every mutation below deletes one observing step and asserts
#        that at least one arm changes its answer. An arm that survives every
#        mutation of the thing it claims to check is not a control — it is a
#        control-shaped assertion, and this release exists because ten of those
#        were found in one milestone.
#
#        #6257 — THE POST-MERGE RANGE (A6257-1..A6257-4, M6257-1..M6257-4, at
#        the end of G6-M). With no --merge-base, a head that contains the plan's
#        own merge is graded against that merge, so a plan grades the same
#        before and after its release merges; every FAIL row names the range it
#        compared; and a file that is in the tree but outside the range reads
#        its own string, apart from a file absent from the tree. One replay of
#        a real release, one hermetic repository built in a temp directory, and
#        four mutations, each proved to take.
#   (G9) MARKDOWN PIPE ESCAPE — field parity across both split sites, plus the
#        boundary question of WHERE the escape may be resolved. A `\|` inside a
#        table cell is markdown (the cell is split on pipes, so an author who
#        needs a literal one has no alternative) and is healed; a `\|` inside a
#        scaffold BULLET is matcher syntax (a bullet is never split) and is
#        passed through byte-intact. A row that still misses its header's field
#        count after healing carries an unescaped bare pipe and is a named ERROR
#        rather than a verdict read at shifted column indices. Carries a control
#        twin, a bullet-passthrough guard, and a non-synthetic corpus replay.
#   (G8) MATCHER COUNT-MODE FIDELITY — count mode versus match mode read from the
#        command's own flags, a strict-integer guard, and an UNCONDITIONAL
#        exit-status guard. The last of these closes a false PASS: a matcher
#        exiting 2 produced empty output, a fabricated count of 0, and an
#        "expect zero" criterion rendering PASS — inside the tool that grades the
#        release's own verification plan.
#   (G9-M / G8-M) Mutation arms for both groups. Each proves its mutation TOOK
#        (the mutant bytes differ), proves the mutant RAN (it emitted records),
#        and then names the specific answer the assertion must move to. A
#        negation alone is not enough: "no longer PASS" is satisfied by a mutant
#        that never ran, which is a green arm testing nothing.
#
#   NOTE — DUPLICATE GROUP ID, RESOLVED. Two branches allocated "G7" (and "G7-M")
#        independently from the same base, so the merge briefly documented and ran
#        TWO distinct G7 groups. The merge left both standing because renumbering
#        exceeds a merge's remit; it was resolved immediately afterwards, at
#        operator direction, on the same precedence rule the ADR number space
#        uses — the incumbent keeps the id and the newcomer yields. The
#        provenance-survival group had already merged to the mainline, so THIS
#        branch's markdown-pipe-escape group moved: G7* -> G9* (G7-1..G7-10,
#        G7-R, G7-M1..G7-M3 and the `G7M2_PARITY` shell identifier all shifted
#        with it). G8 is this branch's too but was uncontended, so it did not
#        move — which is why the group headings above read G9, G8, G9-M/G8-M
#        rather than in numeric order. The ids are cosmetic echo labels that feed
#        no pass/fail tally, and a repo-wide sweep at the time of the move found
#        ZERO references to the compound ids outside this file.
#   (G7) PROVENANCE SURVIVAL — the `domain_practice` label across the Commit-0
#        transcription boundary. The P1–P12 ladder, plus five mutation arms.
#
#        P5a IS THE LOAD-BEARING CASE and the reason the family has an absolute
#        limb at all. On the v4.37 shape BOTH surfaces are empty, so the delta
#        limb has nothing to compare. It once PASSed there, and a delta-only
#        mechanism reported CLEAN on the one release that failed; it now reads
#        ERROR prov-comment-no-elements. P5a asserts that ERROR, the presence
#        FAIL and the exit 3 together: the absolute limb names the missing label,
#        which the delta limb cannot.
#
#        V7898-AC1..AC4 — the two element sets are compared, or the record says
#        they were not. The planted loss is named under the system awk and under
#        an awk that refuses a newline in a -v value; a comparison that fails, that
#        writes nothing, that saw one side only, or that exits non-zero after
#        writing is ERROR prov-delta-comparison-failed. Six seeded failures, each
#        naming the reading it moves to.
#
#        Every grammar arm is paired: P6 (five real non-conformant values, all
#        FAIL) is meaningless without P7 (Forms A/B/X, all PASS), because a
#        predicate that rejects everything satisfies P6 alone. Same for P9 and
#        its truncated-token control.
#  (G11) RECORD FORMAT + HEADER DIALECTS — the 0x1F parser-to-dispatcher
#        delimiter (an empty AC or Expected field no longer shifts the record
#        one position left), the widened method-column dialects, and the named
#        ERRORs for an unindexable table and an empty Method cell. Seven
#        mutation arms (G11-M).
#  (G12) FD-0 (V7531-AC1 / V7531-AC2) — a method cell cannot read the record
#        stream the executor iterates: a stdin reader is a named refusal, every
#        indexed row emits, a stdin-reading child cannot drain the loop, and a
#        loop that reads short is a named ERROR with a DEGRADED roll-up and an
#        internal exit. A reachability arm measures, on the bash running this
#        suite, that an exec'd child in the loop form sees no copy of the stream.
#        Five mutation arms, one non-synthetic replay graded per criterion.
#  (G13) NON-RETROACTIVITY (V6236-AC4) — a row this executor declines by design
#        stays outside the exit-failing set. A plan whose every row declines (a
#        refused tool, an identifier in the command position, no runnable
#        command, a declared deferral in either spelling) exits 0, and no declined
#        row reads FAIL or ERROR — asserted per row, never as "= SKIP", so a later
#        verdict that stays non-failing keeps it green. One fixture row per
#        historical SKIP shape, a non-synthetic replay graded per row, and three
#        seeded failures, each proved to apply at exactly the sites it names: SKIP
#        added to the exit predicate, the verb check disabled, and UNRUNNABLE added
#        to the exit predicate.
#  (G14) PREDICATE CLASS IS A READER ANNOTATION (V6180-AC5) — the executor routes
#        a row from its method cell alone. No surface of it claims a class hint,
#        the per-issue parser resolves no class value (the CIAC Predicate field
#        and the header word stay), and every row grades identically with and
#        without a Predicate class column: a row is routed away from the executor
#        only by the declared-deferred form in its method cell. One seeded failure
#        re-introduces a class read, proved to apply at exactly one site, and must
#        move a row.
#  (G15) A RUNNABLE PROBE IS EXECUTED, NEVER ROUTED BY PROSE (V6893-AC2/AC3/AC4,
#        V6837-AC2, V7531-AC3) — a row whose designated command is a probe this
#        executor runs is graded by that probe ahead of every keyword arm, whatever
#        its prose says; a phrase inside a span led by an allowlisted verb is that
#        command's pattern, never a declaration; a quoted operator character is
#        literal. Rows with no runnable probe keep the keyword fallback,
#        could-not-read stays ERROR beside a declared SKIP, and --help describes the
#        dispatch and claims no class hint. Five seeded failures, each proved to
#        apply at exactly its sites. G10's R-M2 is split in two for the same change.
#  (G16) A METHOD NAMING SEVERAL COMMANDS IS GRADED ON ITS DESIGNATED COMMAND
#        (V6837-AC4, V7531-CIAC6) — the designated command (the first allowlisted
#        verb that carries an argument) runs against the comparator stated after
#        it, and every other command the method names is reported as "did not run
#        (<reason>)"; a row with a command that did not run never reads PASS: a FAIL
#        or ERROR from the designated command stands, and a designated PASS takes
#        the can't-run slot the executor binds, whose value the arms derive rather
#        than pin. A bare verb is prose, the shared comparator vocabulary
#        reads markdown emphasis around N and nothing wider, and an operand-less
#        further command never runs, so no later row is lost. G12-5 reads the
#        stdin-verb fixture's bare cat under the same bare-verb rule. Five seeded
#        failures and seams, each proved to apply at exactly its sites.
#  (G17) A METHOD THIS EXECUTOR CANNOT RUN IS UNRUNNABLE, AND A SCOPE ASSERTION RUNS
#        NATIVELY (V6848-AC1..AC4) — UNRUNNABLE is a fifth verdict, never PASS and
#        outside the exit predicate; a tool is named only from an invocation-shaped
#        span, so a mention never reads UNRUNNABLE; a runnable probe beside a tool
#        reads the can't-run slot and names both; a `git diff` scope assertion is
#        graded natively against the release diff a test seam supplies, and every
#        vacuous or mis-bound input reads UNRUNNABLE. RUNNABLE_VERBS is unchanged,
#        armed red. One non-synthetic replay over a real commit's diff, and eight
#        seeded failures, each proved to apply at exactly its sites.
#  (G18) THE DEPLOY-CHECK ORACLE IS REACHED BY DECLARATION, NEVER BY PROSE
#        (V6893-AC2/AC3/AC4, #6893's round 2; V6848-AC2 for the handlers' refusal) —
#        a row takes deploy.sh --check's exit status only when its designated command
#        IS that check, written as a backticked span. A prose word, a --check-<mode>
#        run, a pipeline led by the invocation, another file named deploy.sh, or the
#        check beside another command routes no row there; an integration keyword
#        still comes first, and a runnable probe outranks the route. A declared row
#        that also names another command reads the can't-run slot when the check
#        passes and FAIL when it fails, and a designated command carrying shell syntax
#        is UNRUNNABLE, naming the operator. Two temp stub roots (a check that exits 0
#        and one that exits 1), and five seeded failures, each proved to apply at
#        exactly its sites.
#  (G19) NOT THIS RUNNER'S JOB IS A NAMED SKIP; COULD-NOT-EVALUATE STAYS ERROR; THE
#        ROLL-UP STATES ITS POPULATION (V6854-AC1..AC4) — a row no family claims is
#        inspected by the per-issue handler, so a method with no command reads the
#        no-command SKIP and prose that merely opens with a verb never runs; ERROR is
#        kept for a row the executor tried to evaluate and could not, read through one
#        per-verb reader table (exit 1, operand, count, and whether exit 0 with no
#        comparator is the claim, for a search only with its quiet flag); and the roll-up states the records its counters
#        span, sets not-graded apart from could-not-evaluate, and shows every counted
#        record in a table, a record with no issue value under (plan). A word spelled
#        like a test primary is one only where a primary can stand, so a binary test
#        names its operand (V6854-AC3 k). Eleven seeded failures, each proved to apply
#        at exactly its sites.
#  (G20) A DOCUMENTED-DECISION METHOD ON A PER-ISSUE ROW GRADES A NAMED SKIP
#        (V6685-AC1..AC4) — a named read of a named surface, with no command this
#        executor runs, is the declared-deferred SKIP when the method cell declares
#        it (step 0) and the per-issue no-command SKIP when it does not (the
#        classifier's residual); the cross-issue form keeps the integration family's
#        documented-decision SKIP, unchanged. A genuinely malformed per-issue method is
#        never a named SKIP on either route, and the padding the card names (a
#        backticked test primary with no operand) is refused, never a PASS. The card's
#        own v4.46 rows replay, read by issue and id together. Five seeded failures,
#        each proved to apply at exactly its sites, and a route precondition that
#        observes the residual-route control on its route before the mutation that
#        depends on it is graded.
#  (G21) THE CIAC AUTHORING LINT, AND WHAT A HANDLER READS FROM A SPAN IT CANNOT SPLIT
#        OR THAT NO BACKTICK CLOSES (V6236-AC1) — --ciac-lint reads each cross-issue
#        criterion as grading will and runs nothing: a control twin lints clean or
#        declared with an evidence surface, a flag-set fixture carries one defect per
#        entry, a regression fixture holds the shapes a shape-only lint read clean
#        while the grader misgrades them, and a real plan replays. A designated command
#        carrying an unterminated quote reads ERROR naming the quote, where a genuine
#        operator stays UNRUNNABLE, and a command inside a span no backtick closes runs
#        on no route, while a deferral written there is read, never hidden; the lint
#        reads all three the way the handlers do. Eight seeded failures, each proved
#        to apply at exactly its sites.
#  (G22) A LIMB THE VERIFIER DOES NOT GRADE NEVER LEAVES A ROW AT PLAIN PASS
#        (V6837-AC4r, V6848-AC2u) — a declared reader-graded limb (the bracket
#        marker in the spellings an author types, or the bare upper-case word) and a
#        later span shaped as a command the tool catalog does not know are each named
#        "did not run" on every route, so a row naming one never reads plain PASS; the
#        grep and awk kin are catalogued. The designated command is graded on the
#        comparator written after it on the one-command path too, and beside reader
#        limbs only, a comparator written in a reader limb is ERROR. The lint flags a
#        reader limb, and a second command however it is shaped. The originating
#        shape's declared and undeclared twins, the malformed markers, and the prose
#        shapes that must stay prose are pinned, with the declared deploy route in a
#        temp stub root. Fourteen seeded failures, each proved to apply at exactly
#        its sites. G16's M1 reads its false second command only, since the
#        one-command window is a second defence for its null, which G22 pins.
#  (G23) A CROSS-ISSUE CRITERION IS READ FROM ITS ONE METHOD MARKER, WHOLE, OR REPORTED
#        (V7646-AC1..AC5, V7646-S1) — the clause opens at the marker and not at the first
#        "method" word, runs over the lines that follow it, and is an ERROR naming why when
#        it cannot be read whole; a command the entry names after its clause is named as
#        one that did not run; every id the section declares has a record under its own
#        name, a table row included, and prose has none; and a table row is graded from
#        its whole method cell. The lint reads the same fixture the same way, a control
#        twin reads as it always did, and five recorded plans replay. Thirty-five seeded
#        failures, each proved to apply at exactly its sites.
#  (G24) A COUNT IS COMPARED WITH SOMETHING THE ROW STATES, OR IT IS NOT GRADED
#        (V7899-AC1..AC4) — a count whose method states no comparator is graded on the
#        value its Expected cell opens with, read in a closed grammar; with none there, or
#        one the grammar does not read, the row is an ERROR that gives the count and never
#        a verdict on the exit status. The method's comparator wins, and a readable
#        Expected value that disagrees with it is a conflict. A quiet search, a file test
#        and a listing of named files keep their exit status. In a method of several
#        commands the cell speaks for the first one, and a cross-issue criterion has no
#        such cell. Twenty-seven seeded failures, each proved to apply at exactly its sites.
#
# Offline + deterministic: fixtures are committed under tests/fixtures/ and all
# methods are fast local greps against the repo tree (no deploy.sh --check here —
# that delegation is validated once against the real release plan). No network.
#
# Run:  bash release/tools/tests/test_verify_release_plan.sh
# Exit: 0 = all assertions pass, 1 = one or more failed.

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
TOOLS_DIR="$(cd "$HERE/.." && pwd -P)"
REPO_ROOT="$(cd "$TOOLS_DIR/../.." && pwd -P)"
VERIFY="$TOOLS_DIR/verify-release-plan.sh"
FIX_CANON="release/tools/tests/fixtures/verify-plan-3175-canonical.md"
FIX_ISSUECOL="release/tools/tests/fixtures/verify-plan-3175-issuecol.md"

PASS=0
FAIL=0
FAILURES=()
ok()  { PASS=$((PASS+1)); printf '  ok   — %s\n' "$1"; }
bad() { FAIL=$((FAIL+1)); FAILURES+=("$1"); printf '  FAIL — %s\n' "$1"; }

# verdict_of <json> <id> — pull the verdict for a given check id out of the
# --format=json output using a portable grep/sed (no jq dependency). Isolates the
# JSON object containing this id, then reads its verdict field.
# Each stage reads a here-string rather than a pipe. `head -1` closes its input
# on the first line, and under `pipefail` every producer still upstream inherits
# the broken pipe — an intervening `sed` does not make that safe, it just puts
# one more process in the blast radius. A here-string has no writer to signal,
# so `head` is retained unchanged and only the writers are removed. All callers
# take these through command substitution, which strips the trailing newline, so
# the empty case is byte-identical to the previous form.
verdict_of() {
  local json="$1" id="$2" obj verdicts
  obj="$(grep -oE "\{[^{}]*\"id\":\"$id\"[^{}]*\}" <<<"$json" || true)"
  verdicts="$(sed -n 's/.*"verdict":"\([A-Z]*\)".*/\1/p' <<<"$obj")"
  head -1 <<<"$verdicts"
}

family_of() {
  local json="$1" id="$2" obj families
  obj="$(grep -oE "\{[^{}]*\"id\":\"$id\"[^{}]*\}" <<<"$json" || true)"
  families="$(sed -n 's/.*"family":"\([a-z-]*\)".*/\1/p' <<<"$obj")"
  head -1 <<<"$families"
}

cd "$REPO_ROOT"

echo "verify-release-plan.sh test suite (#3175)"
echo "VERIFY=$VERIFY"
echo

# ---------------------------------------------------------------------------
# G1 — family dispatch + honesty contract (canonical fixture, JSON).
# ---------------------------------------------------------------------------
echo "G1 — family dispatch + honesty contract"
set +e
CANON_JSON="$("$VERIFY" --format=json "$FIX_CANON" 2>/dev/null)"
CANON_RC=$?
set -e

[ "$(verdict_of "$CANON_JSON" "AC-1")" = "PASS" ] && ok "per-issue grep-count PASS (AC-1)" || bad "per-issue AC-1 expected PASS, got '$(verdict_of "$CANON_JSON" AC-1)'"
[ "$(verdict_of "$CANON_JSON" "AC-2")" = "PASS" ] && ok "per-issue test -f PASS (AC-2)" || bad "per-issue AC-2 expected PASS, got '$(verdict_of "$CANON_JSON" AC-2)'"
[ "$(verdict_of "$CANON_JSON" "AC-3")" = "FAIL" ] && ok "per-issue threshold-miss FAILs (no fabricated PASS) (AC-3)" || bad "per-issue AC-3 expected FAIL, got '$(verdict_of "$CANON_JSON" AC-3)'"

# #902 AC-1 (deferred) — the JSON carries two AC-1 ids (one per issue); assert
# the deferred family is present and SKIPs.
DEFERRED_FAMILY_PRESENT="$(printf '%s\n' "$CANON_JSON" | grep -c '"family":"deferred"')"
[ "$DEFERRED_FAMILY_PRESENT" -ge 1 ] && ok "declared-deferred routes to deferred family (SKIP)" || bad "no deferred family found in canonical output"
# sigpipe-idiom: allow — `grep -o` (matches, not lines) with an intervening `sed -n`; `-m1` would cap grep's LINE count, not the extracted verdict list. Writer already converted to a here-string.
DEFERRED_VERDICT="$(grep -oE '\{[^{}]*"family":"deferred"[^{}]*\}' <<<"$CANON_JSON" | sed -n 's/.*"verdict":"\([A-Z]*\)".*/\1/p' | head -1)"
[ "$DEFERRED_VERDICT" = "SKIP" ] && ok "deferred verdict is SKIP (honest no-op)" || bad "deferred verdict expected SKIP, got '$DEFERRED_VERDICT'"

# sigpipe-idiom: allow — same `grep -o` + intervening `sed -n` shape as the deferred probe above.
RUNTIME_VERDICT="$(grep -oE '\{[^{}]*"family":"runtime-suite"[^{}]*\}' <<<"$CANON_JSON" | sed -n 's/.*"verdict":"\([A-Z]*\)".*/\1/p' | head -1)"
[ "$RUNTIME_VERDICT" = "SKIP" ] && ok "runtime-suite no-match → suite-skip SKIP" || bad "runtime-suite verdict expected SKIP, got '$RUNTIME_VERDICT'"

# ---------------------------------------------------------------------------
# G4 — CIAC execution (integration family runs the grep method w/ threshold).
# ---------------------------------------------------------------------------
echo "G4 — CIAC integration execution"
[ "$(family_of "$CANON_JSON" "CIAC-1")" = "integration" ] && ok "CIAC-1 classified integration" || bad "CIAC-1 family expected integration, got '$(family_of "$CANON_JSON" CIAC-1)'"
[ "$(verdict_of "$CANON_JSON" "CIAC-1")" = "PASS" ] && ok "CIAC-1 co-occurrence method executes → PASS (quote-aware | alternation)" || bad "CIAC-1 expected PASS, got '$(verdict_of "$CANON_JSON" CIAC-1)'"

# ---------------------------------------------------------------------------
# G2 — table-shape tolerance (m-5): both fixtures group per-issue correctly.
# ---------------------------------------------------------------------------
echo "G2 — table-shape tolerance (m-5)"
# Enriched form (canonical fixture): issue grouping from the #N subsection header.
grep -q '"issue":"#901"' <<<"$CANON_JSON" && ok "enriched form: #901 grouping from subsection header" || bad "enriched form: #901 not grouped"
grep -q '"issue":"#902"' <<<"$CANON_JSON" && ok "enriched form: #902 grouping from subsection header" || bad "enriched form: #902 not grouped"
# Issue-column form.
set +e
ISSUECOL_JSON="$("$VERIFY" --format=json "$FIX_ISSUECOL" 2>/dev/null)"
set -e
grep -q '"issue":"#801"' <<<"$ISSUECOL_JSON" && ok "issue-column form: #801 grouped from Issue column" || bad "issue-column form: #801 not grouped"
grep -q '"issue":"#802"' <<<"$ISSUECOL_JSON" && ok "issue-column form: #802 grouped from Issue column" || bad "issue-column form: #802 not grouped"

# ---------------------------------------------------------------------------
# G3 — exit-code + schema-version + clean-plan exit 0.
# ---------------------------------------------------------------------------
echo "G3 — exit code + schema version"
[ "$CANON_RC" -eq 3 ] && ok "fixture carrying a FAIL exits 3" || bad "canonical fixture expected exit 3, got $CANON_RC"

# The expectation is DERIVED from the tool's own SCHEMA_VERSION — never pinned to a
# literal. A hardcoded `schema v2` is a PRESENCE predicate against a CURRENCY fact: it
# holds for exactly one release and then asserts the wrong thing forever. That is the
# defect family this release exists to close, and this line is how it red-lined its own
# CI at the 2 -> 3 bump — the constant moved in one file and its assertion did not move
# in the other. Deriving binds the pair mechanically instead of by memory.
#
# THE NON-EMPTY ARM BELOW IS LOAD-BEARING, so do not "simplify" it away. If the
# extractor ever stops matching — the constant reformatted, renamed, or moved — then
# EXPECT_SCHEMA goes empty, `schema v` matches ANY version, and the assertion passes
# vacuously in a way no reader can distinguish from a real pass. Deriving trades a
# STALE assertion for a SILENT one unless the derivation is itself asserted.
EXPECT_SCHEMA="$(sed -n 's/^readonly SCHEMA_VERSION="\([0-9][0-9]*\)".*/\1/p' "$VERIFY")"
if [ -n "$EXPECT_SCHEMA" ]; then
  ok "schema expectation DERIVED from the tool's own constant (SCHEMA_VERSION=$EXPECT_SCHEMA)"
else
  bad "could not derive SCHEMA_VERSION from $VERIFY — without this arm the check below would pass vacuously"
  EXPECT_SCHEMA='<UNDERIVABLE>'   # cannot match: fail LOUDLY below rather than vacuously
fi
VER_OUT="$("$VERIFY" --version)"
grep -q "schema v${EXPECT_SCHEMA}" <<<"$VER_OUT" && ok "--version prints SCHEMA_VERSION (schema v${EXPECT_SCHEMA})" || bad "--version missing schema version: '$VER_OUT' (expected 'schema v${EXPECT_SCHEMA}')"

# Clean all-PASS/SKIP synthetic → exit 0.
CLEAN_FIX="$(mktemp -t verify-plan-3175-clean.XXXXXX.md)"
cat > "$CLEAN_FIX" <<'EOF'
# vTEST clean plan

## Verification Plan

**#701 — clean**

| AC | Predicate class | Verification method | Expected result |
|---|---|---|---|
| AC-1 | file-path+state | `test -f release/tools/verify-release-plan.sh` | exists |
| AC-2 | behavioral/domain, DEFERRED | [DEFERRED — later] run against a future plan | deferred |
EOF
set +e
"$VERIFY" --format=json "$CLEAN_FIX" >/dev/null 2>&1
CLEAN_RC=$?
set -e
rm -f "$CLEAN_FIX"
[ "$CLEAN_RC" -eq 0 ] && ok "clean all-PASS/SKIP plan exits 0" || bad "clean plan expected exit 0, got $CLEAN_RC"

# ---------------------------------------------------------------------------
# G5 — deploy-check delegation (sync + regression families) via a fast stub.
# Regression guard: a non-zero deploy --check exit must render a FAIL verdict and
# an overall exit 3 — NOT abort the executor with an internal error (the errexit-
# through-command-substitution bug the C4 self-verification caught). Also proves
# the deploy check is memoized (one run shared by the sync + regression rows).
# ---------------------------------------------------------------------------
echo "G5 — deploy-check delegation + memoization (stub)"
STUB_DIR="$(mktemp -d -t verify-plan-3175-stub.XXXXXX)"
mkdir -p "$STUB_DIR/core/deploy" "$STUB_DIR/release/tools" "$STUB_DIR/plan"
cp "$VERIFY" "$STUB_DIR/release/tools/"
cat > "$STUB_DIR/plan/p.md" <<'EOF'
# stub plan
## Verification Plan
**#601 — deploy families**
| AC | Predicate class | Verification method | Expected result |
|---|---|---|---|
| AC-1 | regression | run `deploy.sh --check` byte-diff regression against unchanged files | unchanged |
| AC-2 | sync | source-to-deployed via `deploy.sh --check` | in-sync |
EOF
# Drift case: stub deploy exits 1.
printf '#!/usr/bin/env bash\nexit 1\n' > "$STUB_DIR/core/deploy/deploy.sh"; chmod +x "$STUB_DIR/core/deploy/deploy.sh"
set +e
DRIFT_JSON="$("$STUB_DIR/release/tools/verify-release-plan.sh" --format=json --root "$STUB_DIR" "$STUB_DIR/plan/p.md" 2>/dev/null)"
DRIFT_RC=$?
set -e
[ "$DRIFT_RC" -eq 3 ] && ok "deploy --check drift → overall exit 3 (not internal error)" || bad "deploy drift expected exit 3, got $DRIFT_RC"
DRIFT_REGRESSION_OBJ="$(grep -oE '\{[^{}]*regression[^{}]*\}' <<<"$DRIFT_JSON" || true)"
grep -q '"family":"regression".*"verdict":"FAIL"\|"verdict":"FAIL".*"family":"regression"' <<<"$DRIFT_JSON" && ok "regression family renders FAIL on drift" || { grep -q '"verdict":"FAIL"' <<<"$DRIFT_REGRESSION_OBJ" && ok "regression family renders FAIL on drift" || bad "regression family did not FAIL on drift"; }
# Clean case: stub deploy exits 0.
printf '#!/usr/bin/env bash\nexit 0\n' > "$STUB_DIR/core/deploy/deploy.sh"
set +e
CLEANDEP_JSON="$("$STUB_DIR/release/tools/verify-release-plan.sh" --format=json --root "$STUB_DIR" "$STUB_DIR/plan/p.md" 2>/dev/null)"
CLEANDEP_RC=$?
set -e
[ "$CLEANDEP_RC" -eq 0 ] && ok "deploy --check clean → overall exit 0" || bad "deploy clean expected exit 0, got $CLEANDEP_RC"
CLEANDEP_SYNC_OBJ="$(grep -oE '\{[^{}]*sync[^{}]*\}' <<<"$CLEANDEP_JSON" || true)"
grep -q '"verdict":"PASS"' <<<"$CLEANDEP_SYNC_OBJ" && ok "sync family renders PASS when clean" || bad "sync family did not PASS when clean"
rm -rf "$STUB_DIR"

# ---------------------------------------------------------------------------
# CIAC method parsing: span selection, comparators, and the SKIP/ERROR split
#
# WHY. This roll-up read 0 PASS / 3 SKIP / 1 ERROR on a release whose criteria
# were all substantively sound, and the causes were three parser defects rather
# than three unverifiable criteria:
#   (i)   extract_command took the LAST backtick span, so a method that mentions
#         a flag or a symbol in backticks yielded that as its "verb";
#   (ii)  a non-allowlisted verb rendered ERROR (malformed input) rather than an
#         honest SKIP (the executor declining to run a tool);
#   (iii) no comparator but ">=", so "expect zero" — the shape most verification
#         criteria actually take — was inexpressible and fell through to prose.
# Each arm below carries a control that must move the other way.
# ---------------------------------------------------------------------------
eval "$(sed -n '/^RUNNABLE_VERBS=/,/^}/p'      "$VERIFY")"
# extract_command reads spans through method_spans, which asks span_invokes_tool;
# extract_threshold reads the comparator vocabulary from the CMP_*_ALT constants.
# Load all three first, or the arms below grade functions that cannot run.
eval "$(sed -n '/^readonly CMP_[A-Z]*_ALT=/p'  "$VERIFY" | sed 's/^readonly //')"
eval "$(sed -n '/^span_invokes_tool()/,/^}/p'  "$VERIFY")"
eval "$(sed -n '/^method_spans()/,/^}/p'       "$VERIFY")"
eval "$(sed -n '/^is_runnable_verb()/,/^}/p'   "$VERIFY")"
eval "$(sed -n '/^looks_like_command()/,/^}/p' "$VERIFY")"
eval "$(sed -n '/^extract_command()/,/^}/p'    "$VERIFY")"
eval "$(sed -n '/^extract_threshold()/,/^}/p'  "$VERIFY")"
eval "$(sed -n '/^compare_threshold()/,/^}/p'  "$VERIFY")"

M_FLAGFIRST='run `--self-test` (expect exit 0); then `grep -c -E "X" some/file.md` — expect exactly 3'
[ "$(extract_command "$M_FLAGFIRST" | awk '{print $1}')" = "grep" ] \
  && ok "extract_command skips a flag-shaped span and takes the first RUNNABLE one" \
  || bad "extract_command still takes the first span regardless of whether it is a command"
# CONTROL — a method whose ONLY span is a tool invocation must still surface that
# verb, not silently report "no runnable command"; otherwise the SKIP below would
# be indistinguishable from an unparseable method.
[ "$(extract_command 'run `python3 release/tools/x.py --self-test`' | awk '{print $1}')" = "python3" ] \
  && ok "extract_command CONTROL — a lone non-allowlisted command is still surfaced by verb" \
  || bad "extract_command control — a lone tool invocation was not surfaced"
is_runnable_verb grep && ! is_runnable_verb python3 \
  && ok "verb allowlist stays closed (grep in, python3 out)" \
  || bad "verb allowlist is not behaving as a closed set"
if looks_like_command "grep" && ! looks_like_command "--self-test" && ! looks_like_command "§Top"; then
  ok "looks_like_command rejects flags and prose, accepts a bare verb"
else
  bad "looks_like_command misclassifies a flag or a prose token"
fi

t_thr() { [ "$(extract_threshold "$1" | tr '\t' ' ')" = "$2" ]; }
if t_thr 'expect 0' '== 0' && t_thr 'expect exactly 3, one per writer' '== 3' \
   && t_thr '≥ 5 hits' '>= 5' && t_thr 'at least 2' '>= 2' \
   && t_thr 'at most 3' '<= 3' && t_thr 'expect zero findings' '== 0'; then
  ok "extract_threshold parses all four comparator shapes (== / >= / <=, incl. zero)"
else
  bad "extract_threshold does not parse the comparator set (BSD sed will not honour \\| in a BRE — use -E)"
fi
# CONTROL — a method with no threshold must yield nothing, or every rc-graded row
# would silently acquire a bogus count comparison.
[ -z "$(extract_threshold 'confirm the recorded no-overlap decision')" ] \
  && ok "extract_threshold CONTROL — a threshold-free method yields no comparator" \
  || bad "extract_threshold invented a comparator for a threshold-free method"
if [ "$(compare_threshold 0 '==' 0)" = PASS ] && [ "$(compare_threshold 1 '==' 0)" = FAIL ] \
   && [ "$(compare_threshold 3 '>=' 2)" = PASS ] && [ "$(compare_threshold 1 '>=' 2)" = FAIL ] \
   && [ "$(compare_threshold 1 '<=' 3)" = PASS ] && [ "$(compare_threshold 4 '<=' 3)" = FAIL ]; then
  ok "compare_threshold discriminates in BOTH directions on all three comparators"
else
  bad "compare_threshold does not discriminate on one or more comparators"
fi

# ---------------------------------------------------------------------------
# G6 — FCM DELIVERY (declared File Change Matrix ADDs vs the merged diff).
# ---------------------------------------------------------------------------
echo "G6 — fcm-delivery: declared ADDs vs the merged diff"

FIXD="release/tools/tests/fixtures"
DIFF_ABSENT="$REPO_ROOT/$FIXD/fcm-diff-absent.tsv"
DIFF_PRESENT="$REPO_ROOT/$FIXD/fcm-diff-present.tsv"

# fcm_run <tool> <fixture-basename> <diff-set> — sets FCM_JSON and FCM_RC in the
# CURRENT shell. It deliberately does NOT print the JSON for the caller to capture
# with `$(...)`: that runs the function in a subshell, where FCM_RC is assigned and
# then discarded, and every exit-code assertion silently grades a stale 0. Two arms
# were passing that way before this was caught.
FCM_JSON=""
FCM_RC=0
fcm_run() {
  local tool="$1" fx="$2" diff="$3"
  set +e
  FCM_JSON="$("$tool" --format=json --fcm-diff-file "$diff" "$REPO_ROOT/$FIXD/$fx" 2>/dev/null)"
  FCM_RC=$?
  set -e
}
observed_of() {
  local json="$1" id="$2" obj
  obj="$(grep -oE "\{[^{}]*\"id\":\"$id\"[^{}]*\}" <<<"$json" || true)"
  # sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
  sed -n 's/.*"observed":"\([^"]*\)".*/\1/p' <<<"$obj" | head -1
}

# --- A1 / A2: the AC4 pair. Same declaration; the ONLY difference is delivery. ---
fcm_run "$VERIFY" fcm-declared-absent.md "$DIFF_ABSENT"; J_ABSENT="$FCM_JSON"; RC_ABSENT="$FCM_RC"
fcm_run "$VERIFY" fcm-conformant.md "$DIFF_PRESENT"; J_PRESENT="$FCM_JSON"

case "$(observed_of "$J_ABSENT" FCM-1)" in
  declared-add-not-delivered*) ok "A1 MUST-FLAG — a declared, undelivered ADD is caught" ;;
  *) bad "A1 expected declared-add-not-delivered, got '$(observed_of "$J_ABSENT" FCM-1)'" ;;
esac
[ "$(verdict_of "$J_ABSENT" FCM-1)" = FAIL ] && ok "A1 verdict is FAIL" || bad "A1 verdict expected FAIL, got '$(verdict_of "$J_ABSENT" FCM-1)'"
[ "$RC_ABSENT" -eq 3 ] && ok "A1 exits 3 (the FAIL reaches the exit predicate)" || bad "A1 expected exit 3, got $RC_ABSENT"
case "$(observed_of "$J_PRESENT" FCM-1)" in
  declared-add-delivered*) ok "A2 CONFORMANT CONTROL — the delivered ADD passes (probe is not stuck-on)" ;;
  *) bad "A2 expected declared-add-delivered, got '$(observed_of "$J_PRESENT" FCM-1)'" ;;
esac

# --- A3: AC2 — the Deviation-Log row is what converts FAIL to PASS. ---
fcm_run "$VERIFY" fcm-deviation-recorded.md "$DIFF_ABSENT"; J_DEV="$FCM_JSON"
case "$(observed_of "$J_DEV" FCM-1)" in
  deviation-recorded*) ok "A3 AC2 — an undelivered declared ADD PASSes only with a NOT DELIVERED row" ;;
  *) bad "A3 expected deviation-recorded, got '$(observed_of "$J_DEV" FCM-1)'" ;;
esac

# --- A4: AC3 — conditional rows are discriminated from unconditional ones. ---
fcm_run "$VERIFY" fcm-conditional.md "$DIFF_ABSENT"; J_COND="$FCM_JSON"; RC_COND="$FCM_RC"
case "$(observed_of "$J_COND" FCM-1)" in
  conditional-unrecorded*) ok "A4 AC3 — an unfired CONDITIONAL ADD is a named SKIP, not a FAIL" ;;
  *) bad "A4 expected conditional-unrecorded, got '$(observed_of "$J_COND" FCM-1)'" ;;
esac
[ "$RC_COND" -eq 0 ] && ok "A4 conditional SKIP does not red-line the run" || bad "A4 expected exit 0, got $RC_COND"
grep -q 'conditional=1' <<<"$(observed_of "$J_COND" FCM-COVERAGE)" \
  && ok "A4 the conditional count is VISIBLE in the coverage record (the exemption is priced)" \
  || bad "A4 coverage record does not carry conditional=1: '$(observed_of "$J_COND" FCM-COVERAGE)'"

# --- A5: fail-closed. An absent matrix is ERROR, never 'no ADDs, no violations'. ---
fcm_run "$VERIFY" fcm-no-matrix.md "$DIFF_ABSENT"; J_NOMX="$FCM_JSON"; RC_NOMX="$FCM_RC"
case "$(observed_of "$J_NOMX" FCM-COVERAGE)" in
  fcm-section-absent*) ok "A5 FAIL-CLOSED — an absent matrix is ERROR, not a silent zero" ;;
  *) bad "A5 expected fcm-section-absent, got '$(observed_of "$J_NOMX" FCM-COVERAGE)'" ;;
esac
[ "$RC_NOMX" -eq 3 ] && ok "A5 the fail-closed ERROR reaches the exit predicate" || bad "A5 expected exit 3, got $RC_NOMX"

# --- A6: marker-less rows are 'unknown', never 'edit' — and they are COUNTED. ---
fcm_run "$VERIFY" fcm-bare-paths.md "$DIFF_ABSENT"; J_BARE="$FCM_JSON"
case "$(observed_of "$J_BARE" FCM-COVERAGE)" in
  *fcm-rows-uninterpreted:3*) ok "A6 bare rows are reported as uninterpreted, with their count" ;;
  *) bad "A6 expected fcm-rows-uninterpreted:3, got '$(observed_of "$J_BARE" FCM-COVERAGE)'" ;;
esac
[ "$(verdict_of "$J_BARE" FCM-COVERAGE)" = SKIP ] \
  && ok "A6 partial row coverage is NON-PASS (silence must not read as zero)" \
  || bad "A6 expected coverage SKIP, got '$(verdict_of "$J_BARE" FCM-COVERAGE)'"

# --- A7: READ / non-scope rows are excluded from the obligation set. ---
fcm_run "$VERIFY" fcm-readonly-rows.md "$DIFF_PRESENT"; J_RO="$FCM_JSON"
case "$(observed_of "$J_RO" FCM-COVERAGE)" in
  *excluded=4*obligations=1*|*obligations=1*excluded=4*)
    ok "A7 READ + NOT EDITED/NOT TOUCHED rows are excluded, not asserted" ;;
  *) bad "A7 expected excluded=4 obligations=1, got '$(observed_of "$J_RO" FCM-COVERAGE)'" ;;
esac

# --- A8: the glob arm (FMF-3) + placeholder normalization. ---
fcm_run "$VERIFY" fcm-glob.md "$DIFF_PRESENT"; J_GLOB="$FCM_JSON"; RC_GLOB="$FCM_RC"
case "$(observed_of "$J_GLOB" FCM-1)" in
  declared-add-delivered*) ok "A8 GLOB ARM — an authored glob ADD resolves (18+ such tokens are authored)" ;;
  *) bad "A8 expected declared-add-delivered for the glob row, got '$(observed_of "$J_GLOB" FCM-1)'" ;;
esac
case "$(observed_of "$J_GLOB" FCM-2)" in
  declared-add-delivered*) ok "A8 PLACEHOLDER ARM — ADR-NNN-<slug>.md normalizes and resolves" ;;
  *) bad "A8 expected declared-add-delivered for the placeholder row, got '$(observed_of "$J_GLOB" FCM-2)'" ;;
esac
[ "$RC_GLOB" -eq 0 ] && ok "A8 a correctly-authored glob matrix does not red-line" || bad "A8 expected exit 0, got $RC_GLOB"

# --- A9: extraction fidelity — the row after an in-fence '#' comment is SEEN. ---
fcm_run "$VERIFY" fcm-truncating.md "$DIFF_PRESENT"; J_TRUNC="$FCM_JSON"
case "$(observed_of "$J_TRUNC" FCM-1)" in
  declared-add-delivered*) ok "A9 EXTRACTION FIDELITY — an ADD after an in-fence '#' comment is graded" ;;
  *) bad "A9 expected declared-add-delivered, got '$(observed_of "$J_TRUNC" FCM-1)'" ;;
esac

# --- A10: fixture-mode is REFUSED against a real release plan (no off-switch). ---
# This is v4.03's plan, at the ADR-092 claim-time home (a plan's identity is its
# VERSION, so it is filed under plans/v4/ by version). It previously carried the
# legacy milestone-slug name closeout-output-set-integrity_RELEASE_PLAN.md. Both the
# A11 replay below and its own prose speak of "the v4.03 merge", so the versioned
# name is also the one that agrees with what these arms actually assert.
REALPLAN="release/releases/plans/v4/v4.03_RELEASE_PLAN.md"
# PRECONDITION, and it is load-bearing rather than decorative. Every REALPLAN
# consumer below (A10, A11, M6) decides its verdict by reading the tool's OUTPUT, and
# a target the tool cannot open yields empty output plus EXIT_BAD_TARGET(2). A10 and
# A11 read that as a WRONG ANSWER, but M6 reads it as a clean PASS — M6's success
# condition is the ABSENCE of the refusal string, and nothing absent is more absent
# than a run that never happened. So a relocated or renamed plan silently converts one
# arm into a false green while reddening two others, and the red arms point at the
# family rather than at the missing file. Assert the target once, loudly, so this
# suite can never grade "the tool refused" and "the tool never ran" as the same
# observation.
if [ ! -f "$REPO_ROOT/$REALPLAN" ]; then
  bad "A10/A11/M6 PRECONDITION — REALPLAN target absent: $REALPLAN (relocated or renamed? the arms below cannot grade)"
fi
set +e
J_FIXLIVE="$("$VERIFY" --format=json --fcm-diff-file "$DIFF_PRESENT" "$REPO_ROOT/$REALPLAN" 2>/dev/null)"
RC_FIXLIVE=$?
set -e
case "$(observed_of "$J_FIXLIVE" FCM-COVERAGE)" in
  fcm-fixture-mode-on-live-plan*) ok "A10 the determinism seam is REFUSED on a real release plan" ;;
  *) bad "A10 expected fcm-fixture-mode-on-live-plan, got '$(observed_of "$J_FIXLIVE" FCM-COVERAGE)'" ;;
esac
[ "$RC_FIXLIVE" -eq 3 ] && ok "A10 the refusal is a hard ERROR, not an advisory stamp" || bad "A10 expected exit 3, got $RC_FIXLIVE"

# --- A11: NON-SYNTHETIC historical replay against the release that motivated this. ---
# v4.03 declared 5 ADDs; merge 2adf533e delivered 24 files with 5 A-status paths, none
# of them the declared ADR. The fifth declared ADD is a PLACEHOLDER path
# (release/ADRs/<self-arming-conditional-gate-posture>.md), so a literal `test -f`
# would have failed it even had the ADR shipped — the placeholder arm is what makes
# the verdict correct rather than accidentally right. Guarded for a shallow clone:
# an unreachable commit degrades to a stated skip, never a false pass.
if git -C "$REPO_ROOT" cat-file -e 2adf533e^{commit} 2>/dev/null; then
  set +e
  J_V403="$("$VERIFY" --format=json --merge-base '2adf533e^1' --head 2adf533e "$REPO_ROOT/$REALPLAN" 2>/dev/null)"
  RC_V403=$?
  set -e
  V403_MISS="$(grep -c '"observed":"declared-add-not-delivered' <<<"$J_V403" || true)"
  V403_HIT="$(grep -c '"observed":"declared-add-delivered' <<<"$J_V403" || true)"
  # Print the replay's own denominator. A control that reports only "ok" has not
  # shown what it examined, and this is the one arm whose evidence is worth reading.
  printf '       replay: %s\n       replay: delivered=%s undelivered=%s exit=%s\n' \
    "$(observed_of "$J_V403" FCM-COVERAGE)" "$V403_HIT" "$V403_MISS" "$RC_V403"
  grep -oE '"observed":"declared-add-not-delivered[^"]*"' <<<"$J_V403" | sed 's/^/       replay: /' || true
  [ "$V403_MISS" -ge 1 ] \
    && ok "A11 HISTORICAL REPLAY — the v4.03 merge FAILs on its undelivered declared ADD" \
    || bad "A11 v4.03 replay did not flag the undelivered ADD (miss=$V403_MISS hit=$V403_HIT)"
  [ "$V403_HIT" -ge 1 ] \
    && ok "A11 CONTROL — the v4.03 ADDs that DID ship still PASS (not a stuck-on probe)" \
    || bad "A11 v4.03 replay flagged everything — no delivered ADD passed (hit=$V403_HIT)"
  [ "$RC_V403" -eq 3 ] && ok "A11 the replay exits 3" || bad "A11 expected exit 3, got $RC_V403"
else
  ok "A11 SKIP — historical-commit-unreachable (shallow clone); degraded honestly, not passed"
fi

# --- A12: the first-segment enum admits `operations`, a top-level module. ---
# The enum omitted it, and the omission was SILENT: 286 declaration rows across 47
# plans of the 189-plan corpus returned no path and left the population before
# classification. This arm is the sensitivity half — it fires only if the segment
# is recognised. M14 below is what proves the arm observes the enum rather than
# passing for some unrelated reason.
DIFF_OPS="$REPO_ROOT/$FIXD/fcm-diff-operations.tsv"
fcm_run "$VERIFY" fcm-operations-module.md "$DIFF_OPS"; J_OPS="$FCM_JSON"
case "$(observed_of "$J_OPS" FCM-1)" in
  declared-add-delivered:operations/*)
    ok "A12 FIRST-SEGMENT ENUM — an operations/ ADD is recognised and graded" ;;
  *) bad "A12 expected declared-add-delivered:operations/…, got '$(observed_of "$J_OPS" FCM-1)'" ;;
esac

# --- A13: a row the recogniser CANNOT read is disclosed, never discarded. ---
# The durable half of the same defect. `required_status_checks (branch protection)`
# is a non-file target: no enum entry recognises it, and it is not shaped like a
# repository-root file either (that row was `ops-runbook.md` until root files were
# read by position and shape, which A15 covers); it must surface in `uninterpreted`
# instead of leaving the denominator. Paired with its specificity control below,
# because a count that the all-recognised fixture also produces is a broken
# harness rather than a finding.
case "$(observed_of "$J_OPS" FCM-COVERAGE)" in
  *uninterpreted:1*|*uninterpreted=1*)
    ok "A13 UNRECOGNISED-PATH DISCLOSURE — an unreadable row is COUNTED, not dropped" ;;
  *) bad "A13 expected uninterpreted=1, got '$(observed_of "$J_OPS" FCM-COVERAGE)'" ;;
esac
[ "$(verdict_of "$J_OPS" FCM-COVERAGE)" = SKIP ] \
  && ok "A13 an unreadable row makes coverage NON-PASS (silence must not read as full coverage)" \
  || bad "A13 expected coverage SKIP, got '$(verdict_of "$J_OPS" FCM-COVERAGE)'"
case "$(observed_of "$J_PRESENT" FCM-COVERAGE)" in
  *uninterpreted=0*)
    ok "A13 SPECIFICITY CONTROL — a fully-recognised matrix reports uninterpreted=0 (count is not stuck-on)" ;;
  *) bad "A13 control — fcm-conformant.md should report uninterpreted=0, got '$(observed_of "$J_PRESENT" FCM-COVERAGE)'" ;;
esac

# --- A14: a registered in-repo home's README ADD is recognised. ---
# A registered home is a top-level directory the repository tracks as its
# README alone. Two of the three were absent from the first-segment enum, so a
# plan declaring one of those READMEs as an ADD read the row as uninterpreted,
# and FCM-COVERAGE could not reach PASS on a release that ships a home. Both
# rows must now be graded, and the coverage COUNT must say no row was lost.
DIFF_HOME="$REPO_ROOT/$FIXD/fcm-diff-home-readme.tsv"
fcm_run "$VERIFY" fcm-home-readme.md "$DIFF_HOME"; J_HOME="$FCM_JSON"
HOME_OBS="$(observed_of "$J_HOME" FCM-1) | $(observed_of "$J_HOME" FCM-2)"
case "$HOME_OBS" in
  *declared-add-delivered:local-state/README.md*)
    ok "A14 HOME README — a local-state/README.md ADD is recognised and graded" ;;
  *) bad "A14 expected declared-add-delivered:local-state/README.md, got '$HOME_OBS'" ;;
esac
case "$HOME_OBS" in
  *declared-add-delivered:analysis/README.md*)
    ok "A14 HOME README — an analysis/README.md ADD is recognised and graded" ;;
  *) bad "A14 expected declared-add-delivered:analysis/README.md, got '$HOME_OBS'" ;;
esac
case "$(observed_of "$J_HOME" FCM-COVERAGE)" in
  *uninterpreted=0*)
    ok "A14 a matrix of home README rows reports uninterpreted=0 (no row left the denominator)" ;;
  *) bad "A14 expected uninterpreted=0, got '$(observed_of "$J_HOME" FCM-COVERAGE)'" ;;
esac

# --- A15: a repository-root file named in a matrix row is interpreted. ---
# A root file carries no directory segment, so the first-segment recogniser read
# its row as uninterpreted (fence) or pathless (table), and a release that edits
# install.sh, update.sh or .gitignore could not reach FCM-COVERAGE PASS. The root
# names in the fixture are synthetic and absent from the tree (except the dotfile,
# declared EDIT), so each delivery verdict is decided by the diff seam alone.
DIFF_ROOT="$REPO_ROOT/$FIXD/fcm-diff-root-level.tsv"
fcm_run "$VERIFY" fcm-root-level.md "$DIFF_ROOT"; J_ROOT="$FCM_JSON"; RC_ROOT="$FCM_RC"
ROOT_OBS=""
for _rid in FCM-1 FCM-2 FCM-3 FCM-4 FCM-5 FCM-6; do
  ROOT_OBS="$ROOT_OBS | $_rid=$(observed_of "$J_ROOT" "$_rid")/$(verdict_of "$J_ROOT" "$_rid")"
done
case "$(observed_of "$J_ROOT" FCM-COVERAGE)" in
  *"declared=7 interpreted=7 obligations=5 excluded=0 conditional=1 uninterpreted=0 pathless=0"*)
    ok "A15 ROOT-LEVEL ROWS — all 7 rows interpreted (a script, an extensionless dotfile EDIT, the verb-first, CONDITIONAL and table forms); uninterpreted=0 pathless=0" ;;
  *) bad "A15 expected declared=7 interpreted=7 ... uninterpreted=0 pathless=0, got '$(observed_of "$J_ROOT" FCM-COVERAGE)'" ;;
esac
[ "$(verdict_of "$J_ROOT" FCM-COVERAGE)" = PASS ] \
  && ok "A15 a fully-read matrix of root rows reaches coverage PASS" \
  || bad "A15 expected coverage PASS, got '$(verdict_of "$J_ROOT" FCM-COVERAGE)'"
case "$ROOT_OBS" in
  *"=declared-add-delivered:fcm-root-probe-delivered.sh (fence-path-first)/PASS"*)
    ok "A15 DELIVERED — a root ADD the diff adds reads declared-add-delivered" ;;
  *) bad "A15 expected the delivered root ADD to PASS, got '$ROOT_OBS'" ;;
esac
case "$ROOT_OBS" in
  *"=declared-add-not-delivered:fcm-root-probe-missing.sh "*"/FAIL"*)
    ok "A15 MUST-FLAG — a root ADD the diff does not add FAILs declared-add-not-delivered" ;;
  *) bad "A15 expected the undelivered root ADD to FAIL, got '$ROOT_OBS'" ;;
esac
[ "$RC_ROOT" -eq 3 ] && ok "A15 the undelivered root ADD reaches the exit predicate (exit 3)" \
  || bad "A15 expected exit 3, got $RC_ROOT"
case "$ROOT_OBS" in
  *"=deviation-recorded:fcm-root-probe-recorded.sh/PASS"*)
    ok "A15 a root ADD named on its own in a NOT DELIVERED row reads deviation-recorded" ;;
  *) bad "A15 expected deviation-recorded for fcm-root-probe-recorded.sh, got '$ROOT_OBS'" ;;
esac
case "$ROOT_OBS" in
  *"=declared-add-delivered:fcm-root-probe-verbfirst.md (fence-verb-first)/PASS"*)
    ok "A15 VERB-FIRST — the token after a leading verb is the declared root path" ;;
  *) bad "A15 expected the verb-first root ADD to PASS, got '$ROOT_OBS'" ;;
esac
case "$ROOT_OBS" in
  *"=conditional-unrecorded:fcm-root-probe-cond.sh "*"/SKIP"*)
    ok "A15 CONDITIONAL — the token after a CONDITIONAL marker is the declared root path" ;;
  *) bad "A15 expected conditional-unrecorded for fcm-root-probe-cond.sh, got '$ROOT_OBS'" ;;
esac
case "$ROOT_OBS" in
  *"=declared-add-delivered:fcm-root-probe-table.md (table)/PASS"*)
    ok "A15 TABLE — a root file in the path cell of a marked row is graded, not pathless" ;;
  *) bad "A15 expected the table root ADD to PASS, got '$ROOT_OBS'" ;;
esac

# --- A16: the specificity control. Prose that names a root file is not a path. ---
# The recogniser reads a root name only at the declared-path position and only in
# a file shape. A sentence naming install.sh after its first word, a non-file
# target and an abbreviation that carries dots must all stay uninterpreted, while
# the one real root row beside them is graded (the recogniser is live here).
fcm_run "$VERIFY" fcm-root-prose-control.md "$DIFF_ROOT"; J_RPC="$FCM_JSON"; RC_RPC="$FCM_RC"
case "$(observed_of "$J_RPC" FCM-COVERAGE)" in
  *"declared=4 interpreted=1 "*"uninterpreted=3 pathless=0"*)
    ok "A16 PROSE CONTROL — 3 prose rows stay uninterpreted beside 1 interpreted root row" ;;
  *) bad "A16 expected declared=4 interpreted=1 uninterpreted=3, got '$(observed_of "$J_RPC" FCM-COVERAGE)'" ;;
esac
[ "$(verdict_of "$J_RPC" FCM-COVERAGE)" = SKIP ] \
  && ok "A16 prose rows keep coverage NON-PASS (they are disclosed, not read as paths)" \
  || bad "A16 expected coverage SKIP, got '$(verdict_of "$J_RPC" FCM-COVERAGE)'"
case "$(observed_of "$J_RPC" FCM-1)" in
  "declared-add-delivered:fcm-root-probe-delivered.sh (fence-path-first)")
    ok "A16 CONTROL — the real root row in the same fixture is graded (the recogniser is not stuck-off)" ;;
  *) bad "A16 expected the real root row graded, got '$(observed_of "$J_RPC" FCM-1)'" ;;
esac
[ -z "$(observed_of "$J_RPC" FCM-2)" ] \
  && ok "A16 no prose row produced an obligation record" \
  || bad "A16 a prose row produced an obligation: '$(observed_of "$J_RPC" FCM-2)'"
[ "$RC_RPC" -eq 0 ] && ok "A16 the control run exits 0" || bad "A16 expected exit 0, got $RC_RPC"

# ---------------------------------------------------------------------------
# G6-M — MUTATION ARMS. Each removes ONE observing step and asserts an arm moves.
# ---------------------------------------------------------------------------
echo "G6-M — mutation arms (each deletes one observing step)"
MUTD="$(mktemp -d -t verify-plan-fcm-mut.XXXXXX)"

# mutate <name> <sed-expr> — writes a mutated tool copy, prints its path.
mutate() {
  local name="$1"; shift
  local dst="$MUTD/$name.sh"
  cp "$VERIFY" "$dst"
  local e
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  printf '%s' "$dst"
}
# mutant_differs <label> <mutant> <fixture> <diff> <id> <live-observed-prefix>
mutant_differs() {
  local label="$1" mut="$2" fx="$3" diff="$4" id="$5" live="$6" got
  fcm_run "$mut" "$fx" "$diff"
  got="$(observed_of "$FCM_JSON" "$id")"
  case "$got" in
    "$live"*) bad "$label — SURVIVED the mutation (still '$got'): the arm observes nothing" ;;
    *)        ok  "$label — mutation detected (observed moved to '${got:-<no record at all>}')" ;;
  esac
}

# M1 flips the VERDICT and leaves the observed text alone — which is exactly how a
# neutered control still looks healthy in an evidence table. The arm therefore reads
# the verdict, not the prose. (Comparing observed here would have passed under the
# mutation; that was caught on the first run of this group.)
M1="$(mutate m1-must-flag 's/"\$VERDICT_FAIL" "declared-add-not-delivered/"$VERDICT_PASS" "declared-add-not-delivered/')"
fcm_run "$M1" fcm-declared-absent.md "$DIFF_ABSENT"
[ "$(verdict_of "$FCM_JSON" FCM-1)" != FAIL ] \
  && ok "M1 must-flag emission neutered — mutation detected (verdict moved to '$(verdict_of "$FCM_JSON" FCM-1)')" \
  || bad "M1 SURVIVED — the undelivered ADD still FAILs with the FAIL emission removed"
[ "$FCM_RC" -eq 0 ] \
  && ok "M1 CONTROL — the neutered build also stops exiting 3 (the verdict really is load-bearing)" \
  || bad "M1 control — the neutered build still exits $FCM_RC"

M2="$(mutate m2-fence-blind \
      '/infence = 1 - infence; print \}; next \}/d' \
      's/\(insec == 0 \|\| infence == 0\) \&\& \/\^#\+ \/ \{/\/^#+ \/ {/')"
mutant_differs "M2 fence-aware extraction reverted to the shared fence-blind seam" \
      "$M2" fcm-truncating.md "$DIFF_PRESENT" FCM-1 "declared-add-delivered"

M3="$(mutate m3-no-trunc-guard 's/exit \(n % 2 == 0\)/exit 1/')"
M23="$(mutate m23-blind-and-unguarded \
      '/infence = 1 - infence; print \}; next \}/d' \
      's/\(insec == 0 \|\| infence == 0\) \&\& \/\^#\+ \/ \{/\/^#+ \/ {/' \
      's/exit \(n % 2 == 0\)/exit 1/')"
# The pair is the real demonstration: with BOTH removed the obligation is not merely
# mis-graded, it becomes invisible and the matrix reads as having nothing to assert.
fcm_run "$M23" fcm-truncating.md "$DIFF_PRESENT"; J_M23="$FCM_JSON"
case "$(observed_of "$J_M23" FCM-COVERAGE)" in
  *fcm-no-unconditional-adds*|*obligations=0*)
    ok "M2+M3 VACUITY DEMO — without both guards the declared ADD vanishes and the matrix reads clean" ;;
  *) bad "M2+M3 expected a vacuous obligations=0 reading, got '$(observed_of "$J_M23" FCM-COVERAGE)'" ;;
esac
[ "$(observed_of "$J_M23" FCM-1)" = "" ] \
  && ok "M2+M3 the obligation record is ABSENT under the unguarded mutant (this is the defect class)" \
  || bad "M2+M3 an obligation record survived: '$(observed_of "$J_M23" FCM-1)'"

M4="$(mutate m4-unwired 's/fcm_records="\$\(handle_fcm_delivery "\$PLAN_ABS" \|\| true\)"/fcm_records=""/')"
fcm_run "$M4" fcm-declared-absent.md "$DIFF_ABSENT"; J_M4="$FCM_JSON"
[ -z "$(observed_of "$J_M4" FCM-COVERAGE)" ] && [ -z "$(observed_of "$J_M4" FCM-1)" ] \
  && ok "M4 WIRING — with the main() record source removed the family emits NOTHING (FMF-2 class)" \
  || bad "M4 the unwired mutant still emitted FCM records — the mutation did not take"
grep -q 'FCM-COVERAGE' <<<"$J_ABSENT" \
  && ok "M4 CONTROL — the wired build DOES emit the coverage record (absence is detectable)" \
  || bad "M4 control — the wired build emitted no coverage record either; M4 proves nothing"

M5="$(mutate m5-default-edit 's/iv = "unknown"; form = "fence-bare"/iv = "edit"; form = "fence-bare"/')"
mutant_differs "M5 marker-less default flipped from unknown to edit" \
      "$M5" fcm-bare-paths.md "$DIFF_ABSENT" FCM-COVERAGE "declared=3 interpreted=0"

M6="$(mutate m6-seam-open 's/if \[ -n "\$ARG_FCM_DIFF_FILE" \] \&\& \[ "\$in_corpus" -eq 1 \]; then/if false; then/')"
set +e
J_M6="$("$M6" --format=json --fcm-diff-file "$DIFF_PRESENT" "$REPO_ROOT/$REALPLAN" 2>/dev/null)"
set -e
case "$(observed_of "$J_M6" FCM-COVERAGE)" in
  fcm-fixture-mode-on-live-plan*) bad "M6 SURVIVED — the seam refusal fired without its guard" ;;
  # An EMPTY record is not evidence the refusal was removed — it is evidence nothing
  # was graded. Without this arm M6's success condition is satisfied by any failure
  # that produces no output at all, which is the same "silence must not read as zero"
  # defect A6 pins for coverage. This arm is what makes M6 discriminate.
  "") bad "M6 NOT GRADEABLE — the mutant emitted no coverage record at all; absence of the refusal is not evidence its guard was removed" ;;
  *) ok "M6 fixture-seam refusal removed — a real plan becomes gradeable against an authored diff" ;;
esac

M7="$(mutate m7-no-glob-arm "s/printf 'glob'/printf 'literal'/")"
mutant_differs "M7 glob arm removed (falls to the literal arm)" \
      "$M7" fcm-glob.md "$DIFF_PRESENT" FCM-1 "declared-add-delivered"

M8="$(mutate m8-no-devlog 's/devlog="\$\(parse_deviation_log "\$plan" \|\| true\)"/devlog=""/')"
mutant_differs "M8 Deviation-Log read removed" \
      "$M8" fcm-deviation-recorded.md "$DIFF_ABSENT" FCM-1 "deviation-recorded"

# M14 NARROWS THE ENUM BACK. This is the regression arm the family shipped
# without: `operations` was missing for the whole life of the check and no test
# noticed, because the rows it lost were not merely mis-graded — they were gone,
# and a shorter denominator grades clean. Removing the word must now MOVE A12.
M14="$(mutate m14-enum-narrowed 's/\(core\|operations\|release\|docs/(core|release|docs/')"
mutant_differs "M14 first-segment enum narrowed (operations removed again)" \
      "$M14" fcm-operations-module.md "$DIFF_OPS" FCM-1 "declared-add-delivered:operations/"
# THE TWO ARMS THAT KILL THIS MUTANT are the FCM-1 arm above (the observed value
# stops reading `declared-add-delivered:operations/`) and the coverage-COUNT arm
# immediately below (uninterpreted moves 1 -> 3). Between them M14 is not a
# spelling test. Narrowing the enum is a stand-in for the NEXT top-level module
# nobody adds; under the shipped tool that omission was invisible — the rows left
# the denominator and coverage read PASS. It must now be DISCLOSED instead: all
# three fixture rows become unreadable, and the COUNT is what has to say so.
fcm_run "$M14" fcm-operations-module.md "$DIFF_OPS"; J_M14="$FCM_JSON"
case "$(observed_of "$J_M14" FCM-COVERAGE)" in
  *declared=3*uninterpreted=3*)
    ok "M14 NEXT-OMISSION VISIBILITY (discriminating arm) — an unknown module is COUNTED (declared=3 uninterpreted=3, up from 1 live), not silently dropped" ;;
  *) bad "M14 expected declared=3 uninterpreted=3 under the narrowed enum, got '$(observed_of "$J_M14" FCM-COVERAGE)'" ;;
esac
# NON-DISCRIMINATING INVARIANT — kept deliberately, and labelled so no reader
# mistakes it for the arm doing the work. This comment previously read "THE ARM
# THAT MATTERS", and that was false: fcm-operations-module.md's third row
# (`required_status_checks (branch protection)`) is a non-file target that neither
# the enum nor the root-level shape reads, so coverage is pinned non-PASS
# by the FIXTURE regardless of the enum — A13 above asserts exactly that SKIP on
# the UNMUTATED tool, which is the same measurement this arm makes. It therefore
# holds identically with and without the mutation and cannot fail here, so it
# proves nothing about the enum. Retained as a standing invariant (coverage must
# never reach a clean PASS while a module is unreadable) rather than deleted,
# because the invariant is still worth asserting — it is simply not the kill.
# Demoted at Stage 6; the kill belongs to the two arms above.
[ "$(verdict_of "$J_M14" FCM-COVERAGE)" != PASS ] \
  && ok "M14 INVARIANT (not discriminating — see note) — the narrowed enum still cannot reach a clean PASS" \
  || bad "M14 coverage reached a clean PASS with an entire module unreadable"

# M15 RESTORES THE DROP. The enum arm above only proves one word is present; this
# proves the drop-to-nowhere behaviour itself is observed. With the discard back,
# the unreadable row leaves the population and the coverage record reports a
# CONFIDENT count over a denominator that lost it — no ERROR, no FAIL, just a
# smaller true-looking number. That is the defect class, so the arm reads the
# coverage record rather than any single row.
M15="$(mutate m15-drop-unrecognized \
      's/key = s; gsub\(\/\\t\/, " ", key\)/next/' \
      's/printf "%s\\t%s\\t%s\\t%s\\t%s\\n", key, "unknown", "uncond", "fence-unrecognized-path", s/next/')"
fcm_run "$M15" fcm-operations-module.md "$DIFF_OPS"; J_M15="$FCM_JSON"
case "$(observed_of "$J_M15" FCM-COVERAGE)" in
  *uninterpreted=0*)
    ok "M15 SILENT-DROP DEMO — with the discard restored the unreadable row VANISHES and coverage reads clean" ;;
  *) bad "M15 SURVIVED — the unreadable row is still counted: '$(observed_of "$J_M15" FCM-COVERAGE)'" ;;
esac
# CONTROL. An empty record satisfies the case above for the wrong reason: nothing
# absent is more absent than a run that never happened. Assert the mutant still
# GRADED the fixture, so M15 discriminates the drop from a broken mutation.
case "$(observed_of "$J_M15" FCM-1)" in
  declared-add-delivered:operations/*)
    ok "M15 CONTROL — the mutant still grades the recognised rows (the mutation removed the drop, not the run)" ;;
  *) bad "M15 NOT GRADEABLE — mutant emitted no operations/ row: '$(observed_of "$J_M15" FCM-1)'" ;;
esac

# MR1 NEUTERS THE ROOT-LEVEL RECOGNISER (rootname returns nothing, so neither the
# fence arm nor the table arm reads a root name). A15 must move: every fenced root
# row falls back to uninterpreted and the table row to pathless, which is the
# state a release editing a root file was stuck in before the recogniser existed.
MR1="$(mutate mr1-no-root-level 's/function rootname\(t\) \{/function rootname(t) { return ""/')"
if cmp -s "$VERIFY" "$MR1"; then
  bad "MR1 NOT APPLIED — the mutant is byte-identical to the tool (the sed matched nothing)"
else
  mutant_differs "MR1 root-level recogniser neutered" \
        "$MR1" fcm-root-level.md "$DIFF_ROOT" FCM-1 "declared-add-delivered:fcm-root-probe-delivered.sh"
  fcm_run "$MR1" fcm-root-level.md "$DIFF_ROOT"; J_MR1="$FCM_JSON"
  case "$(observed_of "$J_MR1" FCM-COVERAGE)" in
    *"declared=7 interpreted=0 "*"uninterpreted=6 pathless=1"*)
      ok "MR1 COUNT — without the recogniser the 7 root rows read 6 uninterpreted + 1 pathless (A15 reads 0 + 0)" ;;
    *) bad "MR1 expected declared=7 interpreted=0 uninterpreted=6 pathless=1, got '$(observed_of "$J_MR1" FCM-COVERAGE)'" ;;
  esac
fi

# MR2 REVERTS THE DEVIATION-LOG BOUND to the substring match every other path uses.
# The fixture names `tools/fcm-root-probe-missing.sh`, a nested file sharing the
# undelivered root ADD's basename, in a NOT DELIVERED row. Under a substring match
# that row converts the root FAIL into deviation-recorded; A15's FAIL must move.
MR2="$(mutate mr2-devlog-substring 's/if fcm_devlog_names_root "\$path" "\$devlog"; then/if grep -Fq -- "$path" <<<"$devlog"; then/')"
if cmp -s "$VERIFY" "$MR2"; then
  bad "MR2 NOT APPLIED — the mutant is byte-identical to the tool (the sed matched nothing)"
else
  fcm_run "$MR2" fcm-root-level.md "$DIFF_ROOT"; J_MR2="$FCM_JSON"
  case "$(observed_of "$J_MR2" FCM-2)" in
    "deviation-recorded:fcm-root-probe-missing.sh")
      ok "MR2 SUBSTRING DEMO — with the bound reverted a nested file's NOT DELIVERED row passes the undelivered root ADD" ;;
    *) bad "MR2 SURVIVED — FCM-2 did not move to deviation-recorded: '$(observed_of "$J_MR2" FCM-2)'" ;;
  esac
  case "$(observed_of "$J_MR2" FCM-3)" in
    "deviation-recorded:fcm-root-probe-recorded.sh")
      ok "MR2 CONTROL — the mutant still grades the rest of the matrix (the root row named on its own still records)" ;;
    *) bad "MR2 NOT GRADEABLE — FCM-3 read '$(observed_of "$J_MR2" FCM-3)'" ;;
  esac
fi

# ===========================================================================
# G6 — #6257: THE POST-MERGE RANGE, ITS ATTRIBUTION, AND TREE PRESENCE
#      (A6257-1..A6257-4 with M6257-1..M6257-4; the arms sit here, inside G6-M,
#      because their mutations need `mutate` and its temp directory)
#
# WHY. The family's default range was merge-base(origin/main, HEAD)..HEAD. Once a
# release has merged, that range no longer holds the release's own commits: on the
# mainline it is empty, and on any later branch it is another release's diff. Every
# file the release added then read `declared-add-not-delivered` -- a FAIL for a
# delivered file, flipped by the range alone, with nothing in the row to say so.
# Three properties are pinned:
#   AC-1  the same plan grades the same before and after its release merges. With no
#         --merge-base, a head that CONTAINS the plan's own merge is graded against
#         that merge (<merge>^1..<merge>) -- found from the plan's RELEASE_LOG row on
#         origin/main or, before that row exists, from the mainline commit that added
#         the plan -- and every other head keeps the default range;
#   AC-2  a FAIL names the range it compared and how that range was chosen;
#   AC-3  "absent from the tree" and "outside the range" are different observations.
#
# Every fixture is built in a temp directory: no tracked fixture is added. A6257-3
# replays real history and degrades to a stated skip where that history is
# unreachable, as A11 does. A6257-4 is a hermetic repository built here, so its arms
# and the two mutations graded on it need no history at all. Each mutation first
# proves it took: a substitution that matched nothing leaves a byte-identical copy,
# and the arm paired with it would pass on the shipped tool's own behaviour.
# ===========================================================================
echo "G6 — #6257: the post-merge range, its attribution and tree presence (A6257-1..4, M6257-1..4)"
T6257="$(mktemp -d -t verify-plan-6257.XXXXXX)"

# g6257_run <tool> <args...> — sets G6257_JSON and G6257_RC in the CURRENT shell, for
# the reason fcm_run does. The three git location variables are cleared for the run:
# a GIT_DIR inherited from a hook would point every git call the tool makes at that
# repository, whatever --root says, and the hermetic arms would grade the wrong one.
G6257_JSON=""
G6257_RC=0
g6257_run() {
  local tool="$1"; shift
  set +e
  G6257_JSON="$(env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE "$tool" --format=json "$@" 2>/dev/null)"
  G6257_RC=$?
  set -e
}
# g6257_has / g6257_starts <json> <id> <text> — the record's observed text carries
# <text>, or opens with it. An absent record carries nothing, so both read false.
g6257_has()    { case "$(observed_of "$1" "$2")" in *"$3"*) return 0 ;; *) return 1 ;; esac; }
g6257_starts() { case "$(observed_of "$1" "$2")" in "$3"*)  return 0 ;; *) return 1 ;; esac; }
# g6257_took <label> <mutant> — TRUE when the mutant's bytes differ from the shipped tool's.
g6257_took() {
  if cmp -s "$VERIFY" "$2"; then
    bad "$1 — MUTATION DID NOT TAKE (the mutant is byte-identical to the shipped tool); its arm is not graded"
    return 1
  fi
  ok "$1 — mutation applied (the mutant's bytes differ from the shipped tool's)"
  return 0
}

# --- A6257-1 (AC-3): in the tree and outside the range is its own observation. ---
# Row 1 declares a file every checkout that runs this suite carries, and the diff seam
# does not list it: it is in the tree and outside the range. Row 2 declares a path
# that is a DIRECTORY in the tree. A directory at the declared path is not the
# declared file, so that row stays not-delivered; M6257-3 is what moves it.
cat > "$T6257/fcm-declared-in-tree.md" <<'EOF'
# fcm-declared-in-tree — a declared ADD present in the tree, outside the diff set

## File Change Matrix

```
release/tools/tests/test_verify_release_plan.sh  ADD
release/tools/tests  ADD
```

## Deviation Log

| # | Deviation | Severity | Basis |
|---|---|---|---|
| — | none | — | — |
EOF
g6257_run "$VERIFY" --fcm-diff-file "$DIFF_ABSENT" "$T6257/fcm-declared-in-tree.md"; J6257_1="$G6257_JSON"; RC6257_1="$G6257_RC"
O6257_1="$(observed_of "$J6257_1" FCM-1)"
O6257_A1="$(observed_of "$J_ABSENT" FCM-1)"
g6257_starts "$J6257_1" FCM-1 "declared-add-not-in-range:release/tools/tests/test_verify_release_plan.sh " \
  && ok "A6257-1 AC-3 — a declared ADD that is in the tree and outside the range reads declared-add-not-in-range" \
  || bad "A6257-1 AC-3 expected declared-add-not-in-range:release/tools/tests/test_verify_release_plan.sh, got '$O6257_1'"
[ "$(verdict_of "$J6257_1" FCM-1)" = FAIL ] && [ "$RC6257_1" -eq 3 ] \
  && ok "A6257-1 AC-3 — it is still a FAIL and the run still exits 3: a new observation, not a weaker verdict" \
  || bad "A6257-1 AC-3 expected FAIL and exit 3, got '$(verdict_of "$J6257_1" FCM-1)' and exit $RC6257_1"
[ -n "$O6257_A1" ] && [ -n "$O6257_1" ] && [ "${O6257_A1%%:*}" != "${O6257_1%%:*}" ] \
  && ok "A6257-1 AC-3 — absent-from-the-tree (A1: ${O6257_A1%%:*}) and outside-the-range (${O6257_1%%:*}) are two distinct observed strings" \
  || bad "A6257-1 AC-3 the two observations are not distinct: A1 '${O6257_A1%%:*}' vs in-tree '${O6257_1%%:*}'"
case "$(observed_of "$J6257_1" FCM-2)" in
  "declared-add-not-delivered:release/tools/tests"|"declared-add-not-delivered:release/tools/tests "*)
    ok "A6257-1 CONTROL — a directory at the declared path is not the declared file: the row stays declared-add-not-delivered" ;;
  *) bad "A6257-1 control expected declared-add-not-delivered:release/tools/tests, got '$(observed_of "$J6257_1" FCM-2)'" ;;
esac
[ "$(grep -c -F 'declared-add-not-in-range' "$VERIFY" || true)" -ge 1 ] \
  && ok "A6257-1 AC-3 — the shipped tool carries the declared-add-not-in-range token (the plan's count predicate: at least 1)" \
  || bad "A6257-1 AC-3 the shipped tool does not carry the declared-add-not-in-range token"

# --- A6257-2 (AC-2): a FAIL names its range. In fixture mode the range is the diff seam. ---
g6257_has "$J_ABSENT" FCM-1 "[range fcm-diff-file:fcm-diff-absent.tsv fixture]" \
   && g6257_has "$J6257_1" FCM-1 "[range fcm-diff-file:fcm-diff-absent.tsv fixture; present at " \
  && ok "A6257-2 AC-2 — each FAIL row names the range it compared and how it was chosen (here the diff seam), and a not-in-range row names the tree it was found in" \
  || bad "A6257-2 AC-2 FAIL rows carry no range: A1 '$O6257_A1'; in-tree '$O6257_1'"
g6257_has "$J_ABSENT" FCM-COVERAGE "range=fcm-diff-file:fcm-diff-absent.tsv range_source=fixture" \
  && ok "A6257-2 AC-2 — the coverage record carries range= and range_source=, so every row of the run is attributed, PASS rows included" \
  || bad "A6257-2 AC-2 the coverage record carries no range: '$(observed_of "$J_ABSENT" FCM-COVERAGE)'"
case "$(observed_of "$J_PRESENT" FCM-1)" in
  *"[range "*) bad "A6257-2 control — a PASS row gained a range suffix: '$(observed_of "$J_PRESENT" FCM-1)'" ;;
  declared-add-delivered*) ok "A6257-2 CONTROL — a PASS row is unchanged: it carries no range suffix" ;;
  *) bad "A6257-2 control — A2's PASS row is absent or changed: '$(observed_of "$J_PRESENT" FCM-1)'" ;;
esac
# The range rule is stated where an operator meets it. A row can say only WHICH range it
# was read over; --help says how a default range is chosen once the release has merged,
# and what to do at the one head whose rows are marked by name -- a head on the mainline
# whose plan resolves no merge, which reads an empty range. It is not the only head the
# default range does not grade: Stage 12's release-log chore branch, from its rename of
# the plan to its merge, and the merged release's own branch tip read merge-base, and
# neither is marked or named in --help.
H6257="$("$VERIFY" --help 2>&1 || true)"
if grep -q -F '<merge>^1..<merge>' <<<"$H6257" && grep -q -F 'post-merge-unresolved' <<<"$H6257" \
   && grep -q -F 'name the range with --merge-base and --head' <<<"$H6257"; then
  ok "A6257-2 AC-2 — --help states the range a run after the merge compares, and names the unresolved case with its remedy (an explicit range)"
else
  bad "A6257-2 AC-2 — --help does not state the post-merge range, the unresolved case (post-merge-unresolved), or its remedy"
fi

# --- M6257-2 / M6257-3: the tree probe is what separates the two strings, and it reads a FILE. ---
M6257_2="$(mutate m6257-2-tree-probe-off 's/\[ "\$t" = "blob" \]/false/')"
if g6257_took "M6257-2" "$M6257_2"; then
  g6257_run "$M6257_2" --fcm-diff-file "$DIFF_ABSENT" "$T6257/fcm-declared-in-tree.md"
  g6257_starts "$G6257_JSON" FCM-1 "declared-add-not-delivered:release/tools/tests/test_verify_release_plan.sh" \
    && ok "M6257-2 detected — with the tree probe off, the in-tree file reads declared-add-not-delivered again: the probe is what separates the two strings" \
    || bad "M6257-2 SURVIVED or is not gradeable — the in-tree row reads '$(observed_of "$G6257_JSON" FCM-1)' with the tree probe off"
fi
M6257_3="$(mutate m6257-3-blob-test-relaxed 's/\[ "\$t" = "blob" \]/[ -n "$t" ]/')"
if g6257_took "M6257-3" "$M6257_3"; then
  g6257_run "$M6257_3" --fcm-diff-file "$DIFF_ABSENT" "$T6257/fcm-declared-in-tree.md"
  g6257_starts "$G6257_JSON" FCM-2 "declared-add-not-in-range:release/tools/tests " \
     && g6257_starts "$G6257_JSON" FCM-1 "declared-add-not-in-range:release/tools/tests/test_verify_release_plan.sh " \
    && ok "M6257-3 detected — with the probe admitting any object, the DIRECTORY row reads declared-add-not-in-range too: the file test is what the exact-path probe decides" \
    || bad "M6257-3 SURVIVED or is not gradeable — directory row '$(observed_of "$G6257_JSON" FCM-2)', file row '$(observed_of "$G6257_JSON" FCM-1)'"
fi

# --- A6257-3 (AC-1): NON-SYNTHETIC replay — one plan, graded before and after its merge. ---
# v4.68 declared three ADDs and its release merged at the commit below; its RELEASE_LOG
# row and its plan's rename to the version landed LATER, with the Stage-12 chore. The
# fixture plan carries those three rows and one that never shipped, under the release's
# own filename, so the tool keys the real ledger row. It is graded twice: at the release
# branch's tip (an explicit pre-merge range), and at origin/main with NO --merge-base --
# a descendant of the merge, the run that used to read three delivered files as
# not delivered. The control row must FAIL in both.
V468_MERGE=25b2344272d60848407aa70dc24b0786f4fcd7ca
G6257_LIVE=0
P6257_3="$T6257/release/releases/plans/v4/v4.68_RELEASE_PLAN.md"
g6257_pass3() { [ "$(verdict_of "$1" FCM-1)" = PASS ] && [ "$(verdict_of "$1" FCM-2)" = PASS ] && [ "$(verdict_of "$1" FCM-3)" = PASS ]; }
g6257_v3() { printf '%s/%s/%s' "$(verdict_of "$1" FCM-1)" "$(verdict_of "$1" FCM-2)" "$(verdict_of "$1" FCM-3)"; }
if git -C "$REPO_ROOT" cat-file -e "${V468_MERGE}^{commit}" 2>/dev/null \
   && git -C "$REPO_ROOT" rev-parse --verify -q origin/main >/dev/null 2>&1; then
  G6257_LIVE=1
  mkdir -p "$T6257/release/releases/plans/v4"
  cat > "$P6257_3" <<'EOF'
# v4.68 replay — three ADDs a merged release delivered, and one that never shipped

## File Change Matrix

```
release/releases/plans/autonomy-ceiling-domains-resolve-canonically_RELEASE_PLAN.md  ADD
core/hooks/lib/platform-membership.sh  ADD
core/ADRs/ADR-204-cross-domain-classification-is-repository-membership.md  ADD
core/does-not-exist-6257.md  ADD
```

## Deviation Log

| # | Deviation | Severity | Basis |
|---|---|---|---|
| — | none | — | — |
EOF
  G6257_MB="$(git -C "$REPO_ROOT" merge-base "${V468_MERGE}^1" "${V468_MERGE}^2")"
  G6257_S_MB="$(git -C "$REPO_ROOT" rev-parse --short "$G6257_MB")"
  G6257_S_TIP="$(git -C "$REPO_ROOT" rev-parse --short "${V468_MERGE}^2")"
  G6257_S_P1="$(git -C "$REPO_ROOT" rev-parse --short "${V468_MERGE}^1")"
  G6257_S_M="$(git -C "$REPO_ROOT" rev-parse --short "$V468_MERGE")"
  g6257_run "$VERIFY" --root "$REPO_ROOT" --merge-base "$G6257_MB" --head "${V468_MERGE}^2" "$P6257_3"; J6257_PRE="$G6257_JSON"
  g6257_run "$VERIFY" --root "$REPO_ROOT" --head origin/main "$P6257_3"; J6257_POST="$G6257_JSON"
  # Print the replay's own denominators (the A11 discipline): what each run examined.
  printf '       replay pre-merge:  %s\n       replay post-merge: %s\n' \
    "$(observed_of "$J6257_PRE" FCM-COVERAGE)" "$(observed_of "$J6257_POST" FCM-COVERAGE)"
  g6257_pass3 "$J6257_PRE" \
    && ok "A6257-3 AC-1 CONTROL — at the release branch tip, over the explicit pre-merge range, the three delivered ADDs PASS" \
    || bad "A6257-3 control — the pre-merge run reads $(g6257_v3 "$J6257_PRE") for the three delivered ADDs (expected PASS/PASS/PASS)"
  g6257_pass3 "$J6257_POST" \
    && ok "A6257-3 AC-1 — at a descendant of the merge, with no --merge-base, the same three ADDs PASS: the verdict does not flip at the merge" \
    || bad "A6257-3 AC-1 the post-merge run reads $(g6257_v3 "$J6257_POST") for the three delivered ADDs (expected PASS/PASS/PASS): '$(observed_of "$J6257_POST" FCM-1)'"
  [ "$(verdict_of "$J6257_PRE" FCM-4)" = FAIL ] && [ "$(verdict_of "$J6257_POST" FCM-4)" = FAIL ] \
     && g6257_starts "$J6257_PRE" FCM-4 "declared-add-not-delivered:core/does-not-exist-6257.md" \
     && g6257_starts "$J6257_POST" FCM-4 "declared-add-not-delivered:core/does-not-exist-6257.md" \
    && ok "A6257-3 AC-1 CONTROL — the declared ADD that never shipped FAILs in both runs, absent from the tree: the range repair passes nothing it should not" \
    || bad "A6257-3 control — the undelivered row reads '$(verdict_of "$J6257_PRE" FCM-4)' / '$(verdict_of "$J6257_POST" FCM-4)': '$(observed_of "$J6257_POST" FCM-4)'"
  g6257_has "$J6257_POST" FCM-COVERAGE "range=${G6257_S_P1}..${G6257_S_M} range_source=release-log" \
    && ok "A6257-3 AC-1 — the post-merge run graded the plan's own merge (${G6257_S_P1}..${G6257_S_M}), found from the ledger row on origin/main" \
    || bad "A6257-3 AC-1 the post-merge run did not grade the plan's own merge from the ledger row: '$(observed_of "$J6257_POST" FCM-COVERAGE)'"
  g6257_has "$J6257_POST" FCM-4 "[range ${G6257_S_P1}..${G6257_S_M} release-log]" \
     && g6257_has "$J6257_PRE" FCM-4 "[range ${G6257_S_MB}..${G6257_S_TIP} explicit]" \
    && ok "A6257-3 AC-2 — the FAIL row names the base and head it compared in both runs, so the verdict can be reproduced without guessing the invocation" \
    || bad "A6257-3 AC-2 the FAIL row does not name its range: pre '$(observed_of "$J6257_PRE" FCM-4)'; post '$(observed_of "$J6257_POST" FCM-4)'"
else
  ok "A6257-3 SKIP — historical-commit-unreachable (a shallow clone, or no origin/main); degraded honestly, not passed"
fi

# --- A6257-4: the hermetic repository — the window, a branch ahead, an older head, a rename. ---
# main:  c0 --------- M (merge of rel: the plan and core/new-6257.md) ---- N (the plan renamed)
# rel:      \-- c1 --/                                    \-- X (branch `ahead`)
# origin/main sits at M, then at N. There is no RELEASE_LOG, so only the plan-add
# commit can name the merge: the window between a release's merge and the Stage-12
# chore that writes its ledger row.
R6257="$T6257/repo"
g6257_git() {
  env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE git -C "$R6257" \
    -c user.name=vrp-selftest -c user.email=vrp-selftest -c commit.gpgsign=false \
    -c core.hooksPath=/dev/null -c advice.detachedHead=false "$@"
}
cat > "$T6257/window-plan.md" <<'EOF'
# window-6257 — a release merged to the mainline before any ledger row exists

## File Change Matrix

```
core/new-6257.md  ADD
core/absent-6257.md  ADD
```

## Deviation Log

| # | Deviation | Severity | Basis |
|---|---|---|---|
| — | none | — | — |
EOF
P6257_W="$R6257/release/releases/plans/window-6257_RELEASE_PLAN.md"
P6257_V="$R6257/release/releases/plans/v9/v9.99_RELEASE_PLAN.md"
G6257_BUILT=1
G6257_C0=""
{
  mkdir -p "$R6257" \
  && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE git init -q "$R6257" \
  && g6257_git symbolic-ref HEAD refs/heads/main \
  && printf 'fixture\n' > "$R6257/README.md" \
  && g6257_git add README.md \
  && g6257_git commit -q -m c0 \
  && G6257_C0="$(g6257_git rev-parse HEAD)" \
  && g6257_git checkout -q -b rel \
  && mkdir -p "$R6257/release/releases/plans" "$R6257/core" \
  && cp "$T6257/window-plan.md" "$P6257_W" \
  && printf 'new\n' > "$R6257/core/new-6257.md" \
  && g6257_git add -A \
  && g6257_git commit -q -m c1 \
  && g6257_git checkout -q main \
  && g6257_git merge -q --no-ff rel -m merge \
  && g6257_git update-ref refs/remotes/origin/main HEAD
} >/dev/null 2>&1 || G6257_BUILT=0
if [ "$G6257_BUILT" -eq 1 ] && [ -n "$G6257_C0" ]; then
  ok "A6257-4 fixture — the hermetic repository is built: c0, a release branch, its merge M, and origin/main at M"

  # (a) THE WINDOW: on the mainline at the merge, no ledger row, default flags.
  g6257_run "$VERIFY" --root "$R6257" "$P6257_W"; J6257_W="$G6257_JSON"
  [ "$(verdict_of "$J6257_W" FCM-1)" = PASS ] && g6257_has "$J6257_W" FCM-COVERAGE "range_source=plan-add-commit" \
    && ok "A6257-4 a AC-1 — in the window before any ledger row, the delivered ADD PASSes: the merge is the mainline commit that added the plan (range_source=plan-add-commit)" \
    || bad "A6257-4 a — the window run reads FCM-1 '$(verdict_of "$J6257_W" FCM-1)' / '$(observed_of "$J6257_W" FCM-1)'; coverage '$(observed_of "$J6257_W" FCM-COVERAGE)'"
  [ "$(verdict_of "$J6257_W" FCM-2)" = FAIL ] && g6257_starts "$J6257_W" FCM-2 "declared-add-not-delivered:core/absent-6257.md" \
    && ok "A6257-4 a CONTROL — the declared ADD the release never delivered still FAILs, absent from the tree" \
    || bad "A6257-4 a control — the undelivered row reads '$(verdict_of "$J6257_W" FCM-2)' / '$(observed_of "$J6257_W" FCM-2)'"

  # (b) AN OLDER HEAD: c0 is on the mainline and does NOT contain the merge. The merge
  # record resolves, and it is not an ancestor of this head, so the head keeps the
  # default range -- it is never graded against a merge it does not contain.
  g6257_run "$VERIFY" --root "$R6257" --head "$G6257_C0" "$P6257_W"; J6257_OLD="$G6257_JSON"
  [ "$(verdict_of "$J6257_OLD" FCM-1)" = FAIL ] && g6257_starts "$J6257_OLD" FCM-1 "declared-add-not-delivered:core/new-6257.md" \
     && g6257_has "$J6257_OLD" FCM-COVERAGE "range_source=merge-base" \
    && ok "A6257-4 b AC-1 CONTROL — a head that does not contain the plan's merge keeps the default range (range_source=merge-base): the file is absent from that tree and reads not-delivered" \
    || bad "A6257-4 b — an older head reads FCM-1 '$(verdict_of "$J6257_OLD" FCM-1)' / '$(observed_of "$J6257_OLD" FCM-1)'; coverage '$(observed_of "$J6257_OLD" FCM-COVERAGE)'"

  # M6257-4: remove the ancestor test. The older head is then graded against the later
  # merge and the undelivered-at-that-head file reads delivered.
  M6257_4="$(mutate m6257-4-ancestor-test-off 's/git merge-base --is-ancestor "\$FCM_MERGE_SHA" "\$head_sha"/true/')"
  if g6257_took "M6257-4" "$M6257_4"; then
    g6257_run "$M6257_4" --root "$R6257" --head "$G6257_C0" "$P6257_W"
    [ "$(verdict_of "$G6257_JSON" FCM-1)" = PASS ] \
      && ok "M6257-4 detected — without the ancestor test, a head that predates the merge is graded against it and the file reads delivered: (b) observes the test" \
      || bad "M6257-4 SURVIVED or is not gradeable — the older head reads FCM-1 '$(verdict_of "$G6257_JSON" FCM-1)' / '$(observed_of "$G6257_JSON" FCM-1)' without the ancestor test"
  fi

  # M6257-1: disable the merge-record lookup. The window run stops passing.
  M6257_1="$(mutate m6257-1-resolver-call-off 's/^( +)fcm_plan_merge_commit( +#.*)?$/\1:/')"
  if g6257_took "M6257-1" "$M6257_1"; then
    g6257_run "$M6257_1" --root "$R6257" "$P6257_W"
    if [ -z "$(observed_of "$G6257_JSON" FCM-COVERAGE)" ]; then
      bad "M6257-1 NOT GRADEABLE — the mutant emitted no coverage record on the hermetic repository"
    elif [ "$(verdict_of "$G6257_JSON" FCM-1)" != PASS ]; then
      ok "M6257-1 detected — with the merge-record lookup disabled, the window run stops passing its delivered ADD ('$(observed_of "$G6257_JSON" FCM-1)')"
    else
      bad "M6257-1 SURVIVED — the window run still PASSes its delivered ADD with the merge-record lookup disabled"
    fi
    if [ "$G6257_LIVE" -eq 1 ]; then
      g6257_run "$M6257_1" --root "$REPO_ROOT" --head origin/main "$P6257_3"
      if [ -z "$(observed_of "$G6257_JSON" FCM-COVERAGE)" ]; then
        bad "M6257-1 NOT GRADEABLE — the mutant emitted no coverage record on the replay"
      elif g6257_pass3 "$G6257_JSON"; then
        bad "M6257-1 SURVIVED — the replay's post-merge run still PASSes all three delivered ADDs with the lookup disabled; A6257-3 does not measure the resolver"
      else
        ok "M6257-1 detected — with the lookup disabled, the replay's post-merge run reads $(g6257_v3 "$G6257_JSON") for the three delivered ADDs: A6257-3 measures the resolver"
      fi
    else
      ok "M6257-1 SKIP (replay leg) — historical-commit-unreachable; the hermetic leg above graded the mutation"
    fi
  fi

  # (c) A BRANCH AHEAD OF MAIN: one commit past the merge, origin/main still at M. The
  # head contains the merge and is not contained in origin/main -- the shape a later
  # release branch or a worktree branch takes, and Stage 12's release-log chore branch
  # too until it renames the plan. From that rename to that chore branch's own merge the
  # plan sits at a path the mainline does not yet hold, and neither source resolves from
  # the branch: that window is not this limb's, and no arm here covers it.
  G6257_AHEAD=1
  {
    g6257_git checkout -q -b ahead \
    && mkdir -p "$R6257/docs" \
    && printf 'later\n' > "$R6257/docs/later-6257.md" \
    && g6257_git add -A \
    && g6257_git commit -q -m x
  } >/dev/null 2>&1 || G6257_AHEAD=0
  if [ "$G6257_AHEAD" -eq 1 ]; then
    g6257_run "$VERIFY" --root "$R6257" "$P6257_W"; J6257_AH="$G6257_JSON"
    [ "$(verdict_of "$J6257_AH" FCM-1)" = PASS ] && g6257_has "$J6257_AH" FCM-COVERAGE "range_source=plan-add-commit" \
      && ok "A6257-4 c AC-1 — on a branch ahead of main the delivered ADD PASSes: a head that contains the plan's merge is graded against it, whether or not origin/main contains the head" \
      || bad "A6257-4 c — a branch ahead of main reads FCM-1 '$(verdict_of "$J6257_AH" FCM-1)' / '$(observed_of "$J6257_AH" FCM-1)'; coverage '$(observed_of "$J6257_AH" FCM-COVERAGE)'"
  else
    bad "A6257-4 c fixture — could not build the branch ahead of main; the arm is not graded"
  fi

  # (d) THE RENAME GUARD: the plan is renamed on the mainline, as the Stage-12 chore
  # does, and there is still no ledger row. The newest commit that "added" the plan at
  # its new path MOVED it and did not deliver the release, so it is refused; the merge
  # record does not resolve, and the run says so instead of passing or reading absent.
  G6257_RENAMED=1
  {
    g6257_git checkout -q main \
    && mkdir -p "$R6257/release/releases/plans/v9" \
    && g6257_git mv release/releases/plans/window-6257_RELEASE_PLAN.md release/releases/plans/v9/v9.99_RELEASE_PLAN.md \
    && g6257_git commit -q -m n \
    && g6257_git update-ref refs/remotes/origin/main HEAD
  } >/dev/null 2>&1 || G6257_RENAMED=0
  if [ "$G6257_RENAMED" -eq 1 ]; then
    g6257_run "$VERIFY" --root "$R6257" "$P6257_V"; J6257_RN="$G6257_JSON"
    g6257_has "$J6257_RN" FCM-COVERAGE "range_source=post-merge-unresolved" \
      && ok "A6257-4 d — a commit that only RENAMED the plan is refused as its merge, and with no ledger row the run names the range unresolved (range_source=post-merge-unresolved)" \
      || bad "A6257-4 d — after the rename the coverage record reads '$(observed_of "$J6257_RN" FCM-COVERAGE)'"
    [ "$(verdict_of "$J6257_RN" FCM-1)" = FAIL ] && g6257_starts "$J6257_RN" FCM-1 "declared-add-not-in-range:core/new-6257.md " \
       && g6257_has "$J6257_RN" FCM-1 " post-merge-unresolved; present at " \
      && ok "A6257-4 d AC-3 — on a live run, a delivered file outside an unresolved range reads declared-add-not-in-range and names the tree it was found in: never not-delivered" \
      || bad "A6257-4 d — the delivered file reads '$(verdict_of "$J6257_RN" FCM-1)' / '$(observed_of "$J6257_RN" FCM-1)'"
    [ "$(verdict_of "$J6257_RN" FCM-2)" = FAIL ] && g6257_starts "$J6257_RN" FCM-2 "declared-add-not-delivered:core/absent-6257.md" \
      && ok "A6257-4 d CONTROL — on the same run, the file absent from the tree reads declared-add-not-delivered: the two observations stay apart on a live run" \
      || bad "A6257-4 d control — the absent file reads '$(verdict_of "$J6257_RN" FCM-2)' / '$(observed_of "$J6257_RN" FCM-2)'"
  else
    bad "A6257-4 d fixture — could not rename the plan in the hermetic repository; the arm is not graded"
  fi
else
  bad "A6257-4 fixture — could not build the hermetic repository (git unavailable?); its arms and M6257-1 and M6257-4 are not graded"
fi

rm -rf "$MUTD" "$T6257"

# ===========================================================================
# G9 — MARKDOWN PIPE ESCAPE: field parity, and where the escape may be resolved
# G8 — MATCHER COUNT-MODE FIDELITY: a count that cannot be read is not a zero
#
# Both groups exist because a parser produced a CONFIDENT WRONG NUMBER, which is
# the failure mode this suite is least able to notice without a paired control:
# a false FAIL looks like a finding and a false PASS looks like success.
# ===========================================================================
FIX_ESC="release/tools/tests/fixtures/verify-plan-escaped-pipe.md"
FIX_ESCCTL="release/tools/tests/fixtures/verify-plan-escaped-pipe-control.md"
FIX_COUNT="release/tools/tests/fixtures/verify-plan-count-modes.md"

# vrp_run <tool> <fixture-path> — sets VRP_JSON + VRP_RC in the CURRENT shell.
# Deliberately not `$(...)`-capturable, for the same reason fcm_run is not: a
# subshell would assign VRP_RC and discard it, and every exit-code assertion
# below would silently grade a stale 0.
VRP_JSON=""
VRP_RC=0
vrp_run() {
  local tool="$1" fx="$2"
  set +e
  VRP_JSON="$("$tool" --format=json --root "$REPO_ROOT" "$REPO_ROOT/$fx" 2>/dev/null)"
  VRP_RC=$?
  set -e
}
# count_verdict <json> <VERDICT> — how many records carry that verdict.
count_verdict() { grep -c "\"verdict\":\"$2\"" <<<"$1" || true; }

echo
echo "G9 — markdown pipe escape: field parity + resolution boundary"

# --- G9-1..G9-3: the three SPLIT sites heal and their rows execute. ---
vrp_run "$VERIFY" "$FIX_ESC"; J_ESC="$VRP_JSON"; RC_ESC="$VRP_RC"
[ "$(verdict_of "$J_ESC" AC-1)" = PASS ] \
  && ok "G9-1 Verification-Plan table: an escaped-pipe row heals to its header's field count and executes" \
  || bad "G9-1 expected PASS for the escaped VP row, got '$(verdict_of "$J_ESC" AC-1)'"
[ "$(verdict_of "$J_ESC" AC-2)" = PASS ] \
  && ok "G9-2 ROW-LEVEL CONTROL — the unescaped row in the same table is unaffected" \
  || bad "G9-2 expected PASS for the unescaped sibling row, got '$(verdict_of "$J_ESC" AC-2)'"
[ "$(verdict_of "$J_ESC" CIAC-2)" = PASS ] \
  && ok "G9-3 CIAC table form: the same heal applies at the second split site" \
  || bad "G9-3 expected PASS for the escaped CIAC table row, got '$(verdict_of "$J_ESC" CIAC-2)'"

# --- G9-4/5/6: the parity guard is an ERROR, is attributable, and is observed. ---
[ "$(verdict_of "$J_ESC" ROW)" = ERROR ] \
  && ok "G9-4 PARITY GUARD — an UNESCAPED bare pipe is ERROR, not a verdict read at shifted indices" \
  || bad "G9-4 expected ERROR for the malformed row, got '$(verdict_of "$J_ESC" ROW)'"
case "$(observed_of "$J_ESC" ROW)" in
  *table-row-field-parity*fields=7*header=6*)
    ok "G9-5 the parity ERROR is ATTRIBUTABLE — it names both field counts" ;;
  *) bad "G9-5 parity ERROR does not carry its field counts: '$(observed_of "$J_ESC" ROW)'" ;;
esac
[ "$RC_ESC" -eq 3 ] \
  && ok "G9-6 the parity ERROR reaches the exit predicate (exit 3)" \
  || bad "G9-6 expected exit 3 on the malformed row, got $RC_ESC"

# --- G9-7..G9-9: the CONTROL TWIN. Without this the group proves only that the
#     parser became permissive, not that it became correct. ---
vrp_run "$VERIFY" "$FIX_ESCCTL"; J_CTL="$VRP_JSON"; RC_CTL="$VRP_RC"
[ "$(count_verdict "$J_CTL" ERROR)" -eq 0 ] \
  && ok "G9-7 CONTROL TWIN — the escape-free twin raises ZERO errors (the guard is inert without its trigger)" \
  || bad "G9-7 control twin raised $(count_verdict "$J_CTL" ERROR) ERROR record(s); the guard fires on clean input"
[ "$(count_verdict "$J_CTL" FAIL)" -eq 0 ] \
  && ok "G9-8 CONTROL TWIN — and zero failures" \
  || bad "G9-8 control twin raised $(count_verdict "$J_CTL" FAIL) FAIL record(s)"
[ "$RC_CTL" -eq 0 ] && ok "G9-9 CONTROL TWIN exits 0" || bad "G9-9 control twin expected exit 0, got $RC_CTL"

# --- G9-10: THE RESOLUTION BOUNDARY. The escape is resolved by the SPLITTER, at
#     the point a split created it — never on a string that was never split.
#     A scaffold bullet is line-based, so a `\|` inside one is matcher syntax,
#     not markdown, and under a BRE matcher it is the alternation operator.
#     Resolving it there was implemented and then falsified against the corpus:
#     of the 5 CIAC bullet methods carrying `\|`, 4 are BRE alternations and the
#     5th deliberately matches a literal pipe — all 5 broke. This arm is what
#     catches the substitution being re-introduced.
[ "$(verdict_of "$J_ESC" CIAC-1)" = PASS ] \
  && ok "G9-10 BULLET PASSTHROUGH — a BRE alternation in a bullet reaches the matcher byte-intact" \
  || bad "G9-10 the bullet's escaped pipe was rewritten before it reached the matcher, got '$(verdict_of "$J_ESC" CIAC-1)'"

# --- G9-R: NON-SYNTHETIC replay against a live corpus plan. ---
REALESC="release/releases/plans/v4/v4.07_RELEASE_PLAN.md"
if [ ! -f "$REPO_ROOT/$REALESC" ]; then
  bad "G9-R PRECONDITION — replay target absent: $REALESC (relocated or renamed? the arm below cannot grade)"
else
  # DENOMINATOR FIRST. An escaped-pipe replay over a plan carrying no escaped
  # pipe is vacuous, and a vacuous arm that reports "ok" is worse than no arm.
  ESC_LINES="$(grep -cF '\|' "$REPO_ROOT/$REALESC" || true)"
  printf '       replay: %s carries %s escaped-pipe line(s)\n' "$REALESC" "$ESC_LINES"
  if [ "$ESC_LINES" -lt 1 ]; then
    bad "G9-R VACUOUS — the replay target carries no escaped pipe; this arm asserts nothing"
  else
    vrp_run "$VERIFY" "$REALESC"; J_REAL="$VRP_JSON"
    REAL_RECORDS="$(grep -c '"verdict":"' <<<"$J_REAL" || true)"
    REAL_PARITY="$(grep -c 'table-row-field-parity' <<<"$J_REAL" || true)"
    printf '       replay: records=%s parity-errors=%s\n' "$REAL_RECORDS" "$REAL_PARITY"
    [ "$REAL_RECORDS" -ge 1 ] \
      && ok "G9-R the replay actually graded the plan (records=$REAL_RECORDS, not a silent no-parse)" \
      || bad "G9-R the replay produced no records at all; nothing was graded"
    [ "$REAL_PARITY" -eq 0 ] \
      && ok "G9-R NON-SYNTHETIC — every escaped row on a live plan heals to header parity (0 parity errors)" \
      || bad "G9-R $REAL_PARITY row(s) on a live plan still fail field parity after healing"
  fi
fi

echo
echo "G8 — matcher count-mode fidelity + absence-vs-zero"

vrp_run "$VERIFY" "$FIX_COUNT"; J_CNT="$VRP_JSON"; RC_CNT="$VRP_RC"
# G8-1/G8-2 are the CONTROLS: these two shapes returned the right answer before
# the fix and must still return it, so a green match-mode arm is evidence of a
# repair rather than of a counter that now reports whatever is needed.
[ "$(verdict_of "$J_CNT" AC-1)" = PASS ] \
  && ok "G8-1 CONTROL — count mode, single file (grep -c) still reads a genuine count" \
  || bad "G8-1 expected PASS, got '$(verdict_of "$J_CNT" AC-1)'"
[ "$(verdict_of "$J_CNT" AC-2)" = PASS ] \
  && ok "G8-2 CONTROL — count mode, multi-file (path:n per line) still sums correctly" \
  || bad "G8-2 expected PASS, got '$(verdict_of "$J_CNT" AC-2)'"
[ "$(verdict_of "$J_CNT" AC-3)" = PASS ] \
  && ok "G8-3 match mode (grep -n): real hits are counted, not coerced to 0 by trailing text" \
  || bad "G8-3 expected PASS for the grep -n row, got '$(verdict_of "$J_CNT" AC-3)'"
[ "$(verdict_of "$J_CNT" AC-4)" = PASS ] \
  && ok "G8-4 match mode (plain grep): matching LINES are the hit count" \
  || bad "G8-4 expected PASS for the plain-grep row, got '$(verdict_of "$J_CNT" AC-4)'"

# G8-5/G8-6 — THE FALSE PASS. A matcher exiting 2 produced empty output, a
# fabricated count of 0, and an "expect zero" criterion rendering PASS: a silent
# false pass inside the tool that grades the release's own verification plan.
[ "$(verdict_of "$J_CNT" AC-5)" = ERROR ] \
  && ok "G8-5 FALSE PASS CLOSED — an unreadable target is ERROR, and an expect-zero criterion no longer PASSes on it" \
  || bad "G8-5 expected ERROR for the unreadable-target row, got '$(verdict_of "$J_CNT" AC-5)' (a false PASS is back)"
case "$(observed_of "$J_CNT" AC-5)" in
  *matcher-exit-2*) ok "G8-6 the error NAMES the exit status that produced it" ;;
  *) bad "G8-6 the error does not name the matcher exit status: '$(observed_of "$J_CNT" AC-5)'" ;;
esac
[ "$RC_CNT" -eq 3 ] && ok "G8-7 the count ERROR reaches the exit predicate (exit 3)" || bad "G8-7 expected exit 3, got $RC_CNT"

# --- Unit arms on the shared reader, extracted from the shipped file. The reader
#     reads what each verb's status and output mean from the reader table, so the
#     table is extracted with it. ---
eval "$(sed -n '/^tokenize_cmd()/,/^}/p'      "$VERIFY")"
eval "$(sed -n '/^reader_rule()/,/^}/p'       "$VERIFY")"
eval "$(sed -n '/^count_mode_cmd()/,/^}/p'    "$VERIFY")"
eval "$(sed -n '/^count_from_output()/,/^}/p' "$VERIFY")"

if count_mode_cmd "grep -c x f" && count_mode_cmd "grep -cE x f" \
   && count_mode_cmd "grep -rc x f" && count_mode_cmd "grep --count x f"; then
  ok "G8-8 count mode is detected from every flag shape (-c, -cE, -rc, --count)"
else
  bad "G8-8 count mode missed one of the flag shapes (-c / -cE / -rc / --count)"
fi
# CONTROL — without this, a detector that simply returns true always would pass.
if ! count_mode_cmd "grep -n x f" && ! count_mode_cmd "grep -i x f" && ! count_mode_cmd "grep x f"; then
  ok "G8-9 CONTROL — match-mode invocations are NOT read as count mode (the detector discriminates)"
else
  bad "G8-9 the count-mode detector fires on a match-mode invocation; it is stuck on"
fi
[ "$(count_from_output 'grep -c x f' '' 2   | cut -f1)" = ERROR ] \
  && ok "G8-10 exit >= 2 is an ERROR regardless of output (the matcher could not run)" \
  || bad "G8-10 an exit-2 matcher did not produce ERROR"
[ "$(count_from_output 'grep -c x f' '0' 1  | cut -f2)" = "0" ] \
  && ok "G8-11 CONTROL — exit 1 is a LEGITIMATE zero, not an error (absence and failure stay distinct)" \
  || bad "G8-11 exit 1 was not treated as a legitimate zero"
[ "$(count_from_output 'grep -c x a b' 'a:3
b:4' 0 | cut -f2)" = "7" ] \
  && ok "G8-12 count mode sums the last colon field across files (3 + 4 = 7)" \
  || bad "G8-12 count mode did not sum multi-file counts"
[ "$(count_from_output 'grep -n x f' '12:some trailing prose
19:more prose' 0 | cut -f2)" = "2" ] \
  && ok "G8-13 match mode counts LINES — the shape that used to sum prose to 0" \
  || bad "G8-13 match mode did not count lines"
[ "$(count_from_output 'grep -c x f' 'not-a-number' 0 | cut -f1)" = ERROR ] \
  && ok "G8-14 a non-integer count field is an ERROR, never a silent 0" \
  || bad "G8-14 a non-integer count field was coerced instead of raising ERROR"

# ===========================================================================
# G9-M / G8-M — MUTATION ARMS.
#
# Each arm reverts ONE fix and asserts the paired assertion CHANGES ITS ANSWER.
# Every arm first proves the mutation TOOK: a sed that matches nothing yields a
# byte-identical copy, the arm reads green, and it has tested nothing. That is
# not hypothetical — it is the failure this release caught four separate times,
# including a mutation arm that was green while never mutating anything.
# ===========================================================================
echo
echo "G9-M / G8-M — mutation arms (each reverts one fix; each proves it took)"
MUTD2="$(mktemp -d -t verify-plan-esc-mut.XXXXXX)"

# mutate_proved <name> <sed-expr>... — mutate the tool, ASSERT THE BYTES MOVED,
# and publish the mutant path in the global MUT_PATH.
#
# It sets a GLOBAL rather than printing the path, and that is not a style choice.
# Printing it would force every caller to use `$(...)`, which (a) runs the
# function in a subshell where the ok/bad counters are incremented and then
# discarded, and (b) captures the ok/bad TEXT into the path string, so the
# "mutant" the caller then executes is not a file at all. Every arm downstream
# would grade an empty result — and three of the arms below assert "the verdict
# is no longer PASS", which an empty result satisfies. That is a vacuous green:
# the arm passes precisely because the mutation never ran. This was caught by the
# two arms whose assertion names a SPECIFIC expected value instead of a negation,
# which is why every arm below now does both: it requires the mutant to have
# produced output, and then names what the answer must become.
MUT_PATH=""
mutate_proved() {
  local name="$1"; shift
  local dst="$MUTD2/$name.sh" e
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  if cmp -s "$VERIFY" "$dst"; then
    bad "$name — MUTATION DID NOT TAKE (mutant is byte-identical); the paired arm would pass vacuously"
  else
    ok "$name — mutation applied (mutant bytes differ from the shipped tool)"
  fi
}

# mutant_ran <label> — assert the mutant actually produced a graded record set.
# Absence of a verdict is not evidence that a verdict changed.
mutant_ran() {
  if [ -n "$(grep -c '"verdict":"' <<<"$VRP_JSON" || true)" ] && grep -q '"verdict":"' <<<"$VRP_JSON"; then
    return 0
  fi
  bad "$1 NOT GRADEABLE — the mutant emitted no records at all; nothing was measured"
  return 1
}

# G9-M1 — revert the heal: the re-join never fires, so the splitter is a plain
# split on `|` again and the escaped row mis-parses.
PARITY_LIVE="$(grep -c 'table-row-field-parity' <<<"$J_ESC" || true)"
mutate_proved g9-m1-no-heal 's/bs % 2 == 1 && i < m/0 == 1/'
vrp_run "$MUT_PATH" "$FIX_ESC"
if mutant_ran "G9-M1"; then
  PARITY_MUT="$(grep -c 'table-row-field-parity' <<<"$VRP_JSON" || true)"
  printf '       g9-m1: parity errors with the heal = %s ; without it = %s\n' "$PARITY_LIVE" "$PARITY_MUT"
  [ "$PARITY_MUT" -gt "$PARITY_LIVE" ] \
    && ok "G9-M1 heal reverted — correctly-escaped rows now break field parity ($PARITY_LIVE -> $PARITY_MUT)" \
    || bad "G9-M1 SURVIVED — removing the re-join changed no parity count ($PARITY_LIVE -> $PARITY_MUT); G9-1 observes nothing"
fi

# G9-M2 — revert the parity guard: the malformed row is parsed at shifted
# indices again instead of being named.
mutate_proved g9-m2-no-parity-guard 's/hdr_n > 0 && n != hdr_n/0 == 1/g'
vrp_run "$MUT_PATH" "$FIX_ESC"
if mutant_ran "G9-M2"; then
  G9M2_PARITY="$(grep -c 'table-row-field-parity' <<<"$VRP_JSON" || true)"
  printf '       g9-m2: parity errors with the guard = %s ; without it = %s\n' "$PARITY_LIVE" "$G9M2_PARITY"
  [ "$G9M2_PARITY" -eq 0 ] && [ "$PARITY_LIVE" -ge 1 ] \
    && ok "G9-M2 parity guard reverted — the malformed row stops being named and is parsed at shifted indices again" \
    || bad "G9-M2 SURVIVED — parity errors went $PARITY_LIVE -> $G9M2_PARITY with the guard removed; G9-4 observes nothing"
fi

# G9-M3 — revert the per-table-block column reset. A markdown table ends at the
# first non-table line, so its column map must end with it. Without the reset the
# map is STICKY and a later PROSE table in the same section is parsed as check
# rows at the earlier table's column index — cells read against a header that is
# not theirs, which is the same defect as the escaped split one level up.
STICKY_FIX="$(mktemp -t verify-plan-sticky.XXXXXX.md)"
cat > "$STICKY_FIX" <<'EOF'
# vTEST sticky-column-map plan

## Verification Plan

**#931 — a real check table**

| AC | Predicate class | Verification method | Expected result |
|---|---|---|---|
| AC-1 | file-path+state | `test -f release/tools/verify-release-plan.sh` | exists |

A prose evidence table follows, in the same section. It declares no Verification
method column, so it must not be graded as if it did.

| Field | Value |
|---|---|
| Denominator | 224 issues read at a pinned anchor |
| Partition | F1 123 / F2 39 / F3 62 |
EOF
set +e
STICKY_LIVE="$("$VERIFY" --format=json --root "$REPO_ROOT" "$STICKY_FIX" 2>/dev/null)"
set -e
STICKY_LIVE_N="$(grep -c '"verdict":"' <<<"$STICKY_LIVE" || true)"
mutate_proved g9-m3-sticky-columns 's/\{ reset_cols\(\); next \}/{ next }/'
set +e
STICKY_MUT="$("$MUT_PATH" --format=json --root "$REPO_ROOT" "$STICKY_FIX" 2>/dev/null)"
set -e
STICKY_MUT_N="$(grep -c '"verdict":"' <<<"$STICKY_MUT" || true)"
rm -f "$STICKY_FIX"
printf '       sticky: records with the reset = %s ; without it = %s\n' "$STICKY_LIVE_N" "$STICKY_MUT_N"
[ "$STICKY_MUT_N" -gt "$STICKY_LIVE_N" ] \
  && ok "G9-M3 per-table-block reset reverted — the prose table is graded as checks again ($STICKY_LIVE_N -> $STICKY_MUT_N records)" \
  || bad "G9-M3 SURVIVED — removing the reset changed no record count ($STICKY_LIVE_N -> $STICKY_MUT_N); the reset observes nothing"

# G8-M1 — revert count-mode discrimination: every matcher is read as match mode,
# so `grep -c`'s single integer line counts as one hit.
mutate_proved g8-m1-no-count-mode 's/if count_mode_cmd "\$cmd"; then/if false; then/'
vrp_run "$MUT_PATH" "$FIX_COUNT"
if mutant_ran "G8-M1"; then
  G8M1_GOT="$(verdict_of "$VRP_JSON" AC-1)"
  [ "$G8M1_GOT" = FAIL ] \
    && ok "G8-M1 count-mode detection reverted — grep -c's single integer line is miscounted as one hit, so a real count FAILs" \
    || bad "G8-M1 SURVIVED — with its detector removed the count still reads correctly (got '$G8M1_GOT'); G8-1 observes nothing"
fi

# G8-M2 — THE DECISIVE ARM. Revert the unconditional exit-status guard and the
# false PASS must come back. If this arm cannot re-open the false pass, the guard
# was never what was closing it.
mutate_proved g8-m2-no-exit-guard 's/if \[ "\$rc" -ge 2 \]; then/if false; then/'
vrp_run "$MUT_PATH" "$FIX_COUNT"
if mutant_ran "G8-M2"; then
  G8M2_GOT="$(verdict_of "$VRP_JSON" AC-5)"
  [ "$G8M2_GOT" = PASS ] \
    && ok "G8-M2 exit-status guard reverted — THE FALSE PASS RETURNS (expect-zero PASSes on a matcher that exited 2)" \
    || bad "G8-M2 SURVIVED — removing the exit guard did not restore the false PASS, so G8-5 is not what closes it (got '$G8M2_GOT')"
  [ "$VRP_RC" -eq 0 ] \
    && ok "G8-M2 CONTROL — and the neutered build exits 0, so the false PASS reaches the roll-up too" \
    || bad "G8-M2 control — the neutered build still exits $VRP_RC"
fi

rm -rf "$MUTD2"

# ---------------------------------------------------------------------------
# G7 — PROVENANCE SURVIVAL (the domain_practice label across Commit-0).
#
# WHY THE FIXTURES ARE STAGED INTO A TEMP TREE. This family's applicability gate
# is a PATH test: a target outside */release/releases/plans/* is a named SKIP.
# A fixture sitting at release/tools/tests/fixtures/ therefore takes the SKIP arm
# and NOTHING below it can ever be graded. The options were to weaken the gate
# with a test-only override, or to commit fixtures into the live plan corpus, or
# to stage a committed fixture into a temp tree whose PATH satisfies the gate.
# The third is the only one that neither installs an off-switch on the control
# nor pollutes the corpus the control governs, so that is what prov_stage does.
#
# WHY EACH PLAN FIXTURE DECLARES A READ ROW AND NO ADDS. These fixtures are real
# release-plan targets as far as the tool is concerned, so fcm-delivery grades
# them too. Without a parseable matrix every run would carry an fcm ERROR, every
# exit code would be 3 for a reason having nothing to do with provenance, and the
# exit-code arms below would assert nothing.
# ---------------------------------------------------------------------------
echo "G7 — provenance-survival: the label across the Commit-0 transcription"

PROVD="$(mktemp -d -t verify-plan-prov.XXXXXX)"
PROV_PLANS="$PROVD/release/releases/plans"
mkdir -p "$PROV_PLANS"

PROV_N=0
# prov_stage <fixture> [<replacement-source-value>] — copy a committed fixture
# into the gate-satisfying temp tree, optionally rewriting ONLY the source: value.
# Every other field and the rest of the file stay byte-identical, so a value arm
# differs from its base in exactly the field under test.
prov_stage() {
  local fx="$1" newsrc="${2:-}" dst
  PROV_N=$((PROV_N+1))
  dst="$PROV_PLANS/staged-$PROV_N-$fx"
  cp "$REPO_ROOT/$FIXD/$fx" "$dst"
  if [ -n "$newsrc" ]; then
    sed -i.bak -E "s|(domain_practice: \{ source: )[^,]*|\1$newsrc|" "$dst"
    rm -f "$dst.bak"
  fi
  printf '%s' "$dst"
}

# prov_run <tool> <plan-path> [<comment-path>] — sets PROV_JSON and PROV_RC in the
# CURRENT shell, for the same reason fcm_run does: capturing through $(...) runs
# the function in a subshell where PROV_RC is assigned and then discarded, and
# every exit-code assertion silently grades a stale 0. A run with a comment leaves
# its error output in $PROVD/stderr, where the strict-awk arms count refused calls.
PROV_JSON=""
PROV_RC=0
prov_run() {
  local tool="$1" plan="$2" comment="${3:-}"
  set +e
  if [ -n "$comment" ]; then
    PROV_JSON="$("$tool" --format=json --stage4-comment "$comment" "$plan" 2>"$PROVD/stderr")"
  else
    PROV_JSON="$("$tool" --format=json "$plan" 2>/dev/null)"
  fi
  PROV_RC=$?
  set -e
}

C_LABEL="$REPO_ROOT/$FIXD/prov-comment-with-label.txt"
C_THIN="$REPO_ROOT/$FIXD/prov-comment-thin.txt"

# --- P1: conformant plan, no comment supplied. ---
P_CONF="$(prov_stage prov-conformant.md)"
prov_run "$VERIFY" "$P_CONF"; J_P1="$PROV_JSON"; RC_P1="$PROV_RC"
[ "$(verdict_of "$J_P1" PROV-PRESENCE)" = PASS ] && ok "P1 conformant plan → PRESENCE PASS" || bad "P1 PRESENCE expected PASS, got '$(verdict_of "$J_P1" PROV-PRESENCE)'"
[ "$(verdict_of "$J_P1" PROV-GRAMMAR)" = PASS ] && ok "P1 conformant plan → GRAMMAR PASS" || bad "P1 GRAMMAR expected PASS, got '$(verdict_of "$J_P1" PROV-GRAMMAR)' obs='$(observed_of "$J_P1" PROV-GRAMMAR)'"
[ "$(verdict_of "$J_P1" PROV-DELTA)" = SKIP ] && ok "P1 no comment supplied → DELTA SKIP" || bad "P1 DELTA expected SKIP, got '$(verdict_of "$J_P1" PROV-DELTA)'"
[ "$RC_P1" -eq 0 ] && ok "P1 a fully conformant plan does not red-line the run" || bad "P1 expected exit 0, got $RC_P1 (cov='$(observed_of "$J_P1" FCM-COVERAGE)')"

# --- P2: the v4.37 shape. THE NEGATIVE ARM. ---
P_ABS="$(prov_stage prov-label-absent.md)"
prov_run "$VERIFY" "$P_ABS"; J_P2="$PROV_JSON"; RC_P2="$PROV_RC"
[ "$(verdict_of "$J_P2" PROV-PRESENCE)" = FAIL ] && ok "P2 MUST-FLAG — a plan carrying no label FAILs presence" || bad "P2 PRESENCE expected FAIL, got '$(verdict_of "$J_P2" PROV-PRESENCE)'"
case "$(observed_of "$J_P2" PROV-PRESENCE)" in
  prov-label-absent*) ok "P2 the finding names itself (prov-label-absent)" ;;
  *) bad "P2 expected prov-label-absent, got '$(observed_of "$J_P2" PROV-PRESENCE)'" ;;
esac
[ "$RC_P2" -eq 3 ] && ok "P2 the presence FAIL reaches the exit predicate" || bad "P2 expected exit 3, got $RC_P2"
[ "$(verdict_of "$J_P2" PROV-GRAMMAR)" = SKIP ] && ok "P2 GRAMMAR SKIPs honestly when there is no label to grade" || bad "P2 GRAMMAR expected SKIP, got '$(verdict_of "$J_P2" PROV-GRAMMAR)'"

# --- P3: both surfaces carry the label → no loss. ---
prov_run "$VERIFY" "$P_CONF" "$C_LABEL"; J_P3="$PROV_JSON"
[ "$(verdict_of "$J_P3" PROV-DELTA)" = PASS ] && ok "P3 comment + plan both carry the label → DELTA PASS" || bad "P3 DELTA expected PASS, got '$(verdict_of "$J_P3" PROV-DELTA)' obs='$(observed_of "$J_P3" PROV-DELTA)'"

# --- P4: emitted at Stage 4, dropped at Commit 0. THE CARD'S OWN SYMPTOM. ---
prov_run "$VERIFY" "$P_ABS" "$C_LABEL"; J_P4="$PROV_JSON"
[ "$(verdict_of "$J_P4" PROV-DELTA)" = FAIL ] && ok "P4 MUST-FLAG — label in the comment, absent from the plan → DELTA FAIL" || bad "P4 DELTA expected FAIL, got '$(verdict_of "$J_P4" PROV-DELTA)'"
case "$(observed_of "$J_P4" PROV-DELTA)" in
  *domain_practice-label*) ok "P4 the lost element is NAMED, not merely counted" ;;
  *) bad "P4 expected the lost element named, got '$(observed_of "$J_P4" PROV-DELTA)'" ;;
esac
# The partial-loss control: file-change-matrix is present on BOTH surfaces and must
# NOT be reported lost, or the arm is a stuck-on probe reporting everything.
case "$(observed_of "$J_P4" PROV-DELTA)" in
  *file-change-matrix*) bad "P4 CONTROL — a surviving element was reported lost; the delta set is stuck-on" ;;
  *) ok "P4 CONTROL — the element present on BOTH surfaces is not reported lost" ;;
esac

# --- P5a: THE LOAD-BEARING CASE. Both surfaces empty. ---
# The comment holds none of the survival elements, so the delta limb had nothing to
# compare and says so: ERROR, never the PASS it once read, which reported this release
# CLEAN. That ERROR does not name the missing label, so PRESENCE must still FAIL.
prov_run "$VERIFY" "$P_ABS" "$C_THIN"; J_P5A="$PROV_JSON"; RC_P5A="$PROV_RC"
[ "$(verdict_of "$J_P5A" PROV-DELTA)" = ERROR ] && [ "$(observed_of "$J_P5A" PROV-DELTA)" = "prov-comment-no-elements (the Stage-4 comment holds none of the survival elements, so nothing was compared; check that --stage4-comment names the planning comment)" ] \
  && ok "P5a the delta limb on the v4.37 shape is ERROR prov-comment-no-elements: nothing was compared, so nothing reads as intact" \
  || bad "P5a DELTA expected ERROR prov-comment-no-elements, got '$(verdict_of "$J_P5A" PROV-DELTA)' obs='$(observed_of "$J_P5A" PROV-DELTA)'"
[ "$(verdict_of "$J_P5A" PROV-PRESENCE)" = FAIL ] \
  && ok "P5a LOAD-BEARING — the run still FAILs, on the absolute limb" \
  || bad "P5a PRESENCE expected FAIL, got '$(verdict_of "$J_P5A" PROV-PRESENCE)'"
[ "$RC_P5A" -eq 3 ] \
  && ok "P5a AC2 SATISFIED — a release where NEITHER surface carries the field exits 3" \
  || bad "P5a expected exit 3, got $RC_P5A"

# --- P5b: withholding the evidence must not manufacture a pass. ---
prov_run "$VERIFY" "$P_ABS"; J_P5B="$PROV_JSON"
[ "$(verdict_of "$J_P5B" PROV-DELTA)" = SKIP ] && ok "P5b absent evidence → SKIP, never PASS" || bad "P5b DELTA expected SKIP, got '$(verdict_of "$J_P5B" PROV-DELTA)'"
case "$(observed_of "$J_P5B" PROV-DELTA)" in
  prov-no-stage4-comment-supplied*) ok "P5b the SKIP is NAMED (it says why it could not assert)" ;;
  *) bad "P5b expected prov-no-stage4-comment-supplied, got '$(observed_of "$J_P5B" PROV-DELTA)'" ;;
esac
[ "$(verdict_of "$J_P5B" PROV-PRESENCE)" = FAIL ] && ok "P5b presence still FAILs without any comment at all" || bad "P5b PRESENCE expected FAIL, got '$(verdict_of "$J_P5B" PROV-PRESENCE)'"

# --- V7898: the two element sets are compared, or the record says they were not. ---
# The old step handed the plan's elements to awk in a -v assignment. A set of two or more holds a
# newline, which the macOS awk refuses there; its status was not read, so nothing was compared and
# the limb PASSed. The conformant plan holds two elements, so each pair below meets that case.
C_STAMP="$PROVD/comment-with-stamp.txt"
{ cat "$C_LABEL"; printf '\nThe plan header reads {{RELEASE_VERSION}} until the version is claimed.\n'; } > "$C_STAMP"
V98_LOST='FAIL/prov-elements-lost:release-version-stamp (present in the Stage-4 comment, absent from the plan; denominator=3)'
V98_SAME='PASS/prov-no-loss (comment_elements=2 all present in the plan)'
C_TWO="$PROVD/comment-with-two-more.txt"
{ cat "$C_STAMP"; printf '\n## Verification Plan\n'; } > "$C_TWO"
V98_TWO='FAIL/prov-elements-lost:verification-plan,release-version-stamp (present in the Stage-4 comment, absent from the plan; denominator=4)'
V98_DIR='ERROR/prov-comment-unreadable (--stage4-comment supplied but the path is not a readable file with content: it is missing, empty, a directory or unreadable; never infer an empty comment from an unreadable one)'
V98_NONE='ERROR/prov-comment-no-elements (the Stage-4 comment holds none of the survival elements, so nothing was compared; check that --stage4-comment names the planning comment)'
# v98 — the delta limb's reading in the last prov_run, verdict and observed text.
v98() { printf '%s/%s' "$(verdict_of "$PROV_JSON" PROV-DELTA)" "$(observed_of "$PROV_JSON" PROV-DELTA)"; }
# v98_is <label> <want> <what> — that reading in full. A run that emitted no delta record reads '/'.
v98_is() { local got; got="$(v98)"; if [ "$got" = "$2" ]; then ok "$1 — $3"; else bad "$1 — PROV-DELTA reads '$got' (want '$2')"; fi; }
prov_run "$VERIFY" "$P_CONF" "$C_STAMP"
case "$(v98)" in 'FAIL/prov-elements-lost:'*) ok "V7898-AC1 the card's reproduction — an element in the comment and not in the plan FAILs as lost" ;;
  *) bad "V7898-AC1 the card's reproduction — PROV-DELTA reads '$(v98)' (want FAIL/prov-elements-lost:…)" ;; esac
v98_is "V7898-AC3 lost" "$V98_LOST" "the one lost element is named out of three compared, and the two on both surfaces are not"
[ "$PROV_RC" -eq 3 ] && ok "V7898-AC3 lost — the finding reaches the exit (3)" || bad "V7898-AC3 lost — the run exits $PROV_RC (want 3)"
prov_run "$VERIFY" "$P_CONF" "$C_TWO"
v98_is "V7898-AC3 two lost" "$V98_TWO" "two lost elements are both named, in order, with a comma between them, and the Verification Plan is one of the elements compared"
prov_run "$VERIFY" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC3 control" "$V98_SAME" "with both elements on both surfaces the limb PASSes and says two were compared"
[ "$PROV_RC" -eq 0 ] && ok "V7898-AC3 control — the run exits 0" || bad "V7898-AC3 control — the run exits $PROV_RC (want 0)"
prov_run "$VERIFY" "$P_CONF" "$C_THIN"
v98_is "V7898-D2 no elements" "$V98_NONE" "a comment holding none of the survival elements gave the step nothing to compare, and is an ERROR"

# --- P6: the five observed non-conformant source values. NEGATIVE ARM. ---
# Every one of these was authored into a real release plan. None is a fourth form:
# each has a codified home it should have routed to, which is why the grammar
# ROUTES rather than EXTENDS. All five must FAIL, and on the source limb.
P6_VALUES="N/A — in-repo precedent governs; no external practice consulted
N/A — governance/skill-corpus release; conventions already encoded
N/A — pipeline-internal
release-hub Mode O Stage-13 fold-in
UNSOURCED-DOMAIN ... domain: governance"
P6_FAILS=0
P6_TOTAL=0
while IFS= read -r v; do
  [ -z "$v" ] && continue
  P6_TOTAL=$((P6_TOTAL+1))
  P6_PLAN="$(prov_stage prov-conformant.md "$v")"
  prov_run "$VERIFY" "$P6_PLAN"
  if [ "$(verdict_of "$PROV_JSON" PROV-GRAMMAR)" = FAIL ]; then
    P6_FAILS=$((P6_FAILS+1))
  else
    bad "P6 non-conformant source accepted: '$v' → '$(verdict_of "$PROV_JSON" PROV-GRAMMAR)'"
  fi
done <<< "$P6_VALUES"
[ "$P6_FAILS" -eq "$P6_TOTAL" ] && [ "$P6_TOTAL" -eq 5 ] \
  && ok "P6 all $P6_FAILS/$P6_TOTAL observed non-conformant source values FAIL the grammar" \
  || bad "P6 only $P6_FAILS of $P6_TOTAL non-conformant values failed (expected 5/5)"

# --- P7: Forms A / B / X all PASS. THE SENSITIVITY ARM. ---
# Without this, P6 is satisfied by a predicate that rejects everything.
prov_run "$VERIFY" "$(prov_stage prov-form-a.md)"; J_FA="$PROV_JSON"
[ "$(verdict_of "$J_FA" PROV-GRAMMAR)" = PASS ] && ok "P7-A SENSITIVITY — Form A (repo-relative path + anchor) is accepted" || bad "P7-A expected PASS, got '$(verdict_of "$J_FA" PROV-GRAMMAR)' obs='$(observed_of "$J_FA" PROV-GRAMMAR)'"
prov_run "$VERIFY" "$(prov_stage prov-form-b.md)"; J_FB="$PROV_JSON"
[ "$(verdict_of "$J_FB" PROV-GRAMMAR)" = PASS ] && ok "P7-B SENSITIVITY — Form B with a rationale sibling is accepted" || bad "P7-B expected PASS, got '$(verdict_of "$J_FB" PROV-GRAMMAR)' obs='$(observed_of "$J_FB" PROV-GRAMMAR)'"
[ "$(verdict_of "$J_P1" PROV-GRAMMAR)" = PASS ] && ok "P7-X SENSITIVITY — Form X (the exemption token) is accepted" || bad "P7-X expected PASS via P1"
prov_run "$VERIFY" "$(prov_stage prov-conformant.md 'https://example.invalid/practice-guide')"; J_FURL="$PROV_JSON"
[ "$(verdict_of "$J_FURL" PROV-GRAMMAR)" = PASS ] && ok "P7-A SENSITIVITY — the URL spelling of Form A is accepted" || bad "P7-A URL expected PASS, got '$(verdict_of "$J_FURL" PROV-GRAMMAR)'"

# --- P8: Form B with no rationale sibling. ---
prov_run "$VERIFY" "$(prov_stage prov-form-b-no-rationale.md)"; J_FBN="$PROV_JSON"
[ "$(verdict_of "$J_FBN" PROV-GRAMMAR)" = FAIL ] && ok "P8 Form B with no rationale FAILs" || bad "P8 expected FAIL, got '$(verdict_of "$J_FBN" PROV-GRAMMAR)'"
case "$(observed_of "$J_FBN" PROV-GRAMMAR)" in
  *limb=rationale*) ok "P8 the failing LIMB is named (limb=rationale), not just the verdict" ;;
  *) bad "P8 expected limb=rationale, got '$(observed_of "$J_FBN" PROV-GRAMMAR)'" ;;
esac

# --- P9: dash variants normalize. A typographic slip is not a semantic finding. ---
P9_OK=0
P9_TOTAL=0
for d in "N/A - pipeline-internal release" "N/A -- pipeline-internal release" "N/A – pipeline-internal release"; do
  P9_TOTAL=$((P9_TOTAL+1))
  prov_run "$VERIFY" "$(prov_stage prov-conformant.md "$d")"
  if [ "$(verdict_of "$PROV_JSON" PROV-GRAMMAR)" = PASS ]; then P9_OK=$((P9_OK+1)); else bad "P9 dash variant rejected: '$d'"; fi
done
[ "$P9_OK" -eq "$P9_TOTAL" ] && ok "P9 all $P9_OK/$P9_TOTAL dash variants normalize to Form X" || bad "P9 only $P9_OK of $P9_TOTAL normalized"

# --- P9 CONTROL: normalization must not swallow a genuinely different value. ---
prov_run "$VERIFY" "$(prov_stage prov-conformant.md 'N/A — pipeline-internal')"; J_P9C="$PROV_JSON"
[ "$(verdict_of "$J_P9C" PROV-GRAMMAR)" = FAIL ] \
  && ok "P9 CONTROL — the truncated token is still rejected (normalization folds the DASH, not the value)" \
  || bad "P9 CONTROL — normalization accepted a truncated token; it is folding too much"

# --- The date limb, both arms. ---
prov_run "$VERIFY" "$(prov_stage prov-conformant.md)"; J_DOK="$PROV_JSON"
[ "$(verdict_of "$J_DOK" PROV-GRAMMAR)" = PASS ] && ok "date limb CONTROL — a well-formed date passes" || bad "date limb control expected PASS"
P_BADDATE="$(prov_stage prov-conformant.md)"
sed -i.bak 's/date: 2026-08-24/date: August 2026/' "$P_BADDATE"; rm -f "$P_BADDATE.bak"
prov_run "$VERIFY" "$P_BADDATE"; J_BD="$PROV_JSON"
[ "$(verdict_of "$J_BD" PROV-GRAMMAR)" = FAIL ] && ok "date limb — a malformed date FAILs" || bad "date limb expected FAIL, got '$(verdict_of "$J_BD" PROV-GRAMMAR)'"
case "$(observed_of "$J_BD" PROV-GRAMMAR)" in
  *limb=date*) ok "date limb — the failing limb is named" ;;
  *) bad "expected limb=date, got '$(observed_of "$J_BD" PROV-GRAMMAR)'" ;;
esac

# --- The in-label domain limb: a wrapped body satisfies presence and fails here. ---
P_NODOM="$(prov_stage prov-conformant.md)"
sed -i.bak 's/, domain: governance }/ }/' "$P_NODOM"; rm -f "$P_NODOM.bak"
prov_run "$VERIFY" "$P_NODOM"; J_ND="$PROV_JSON"
[ "$(verdict_of "$J_ND" PROV-PRESENCE)" = PASS ] && ok "domain limb — the label still satisfies PRESENCE" || bad "domain limb: presence expected PASS"
[ "$(verdict_of "$J_ND" PROV-GRAMMAR)" = FAIL ] && ok "domain limb — the missing mandatory class field FAILs GRAMMAR" || bad "domain limb expected FAIL, got '$(verdict_of "$J_ND" PROV-GRAMMAR)'"
case "$(observed_of "$J_ND" PROV-GRAMMAR)" in
  *limb=domain*) ok "domain limb — the failing limb is named" ;;
  *) bad "expected limb=domain, got '$(observed_of "$J_ND" PROV-GRAMMAR)'" ;;
esac

# --- Multi-label (the v1.16 shape): surfaced with line numbers, not resolved. ---
prov_run "$VERIFY" "$(prov_stage prov-quoted-in-prose.md)"; J_MULTI="$PROV_JSON"
case "$(observed_of "$J_MULTI" PROV-COVERAGE)" in
  *prov-multiple-labels:2*) ok "multi-label — both matches are reported with their line numbers" ;;
  *) bad "expected prov-multiple-labels:2, got '$(observed_of "$J_MULTI" PROV-COVERAGE)'" ;;
esac
case "$(observed_of "$J_P1" PROV-COVERAGE)" in
  *prov-multiple-labels*) bad "multi-label CONTROL — the single-label plan also reported multiple labels" ;;
  *) ok "multi-label CONTROL — a single-label plan does NOT carry the note (not stuck-on)" ;;
esac

# --- P10: outside the plan corpus → a NAMED skip, and nothing else graded. ---
prov_run "$VERIFY" "$REPO_ROOT/$FIXD/prov-conformant.md"; J_OUT="$PROV_JSON"
case "$(observed_of "$J_OUT" PROV-COVERAGE)" in
  prov-not-a-release-plan*) ok "P10 a target outside the plan corpus is a NAMED skip" ;;
  *) bad "P10 expected prov-not-a-release-plan, got '$(observed_of "$J_OUT" PROV-COVERAGE)'" ;;
esac
[ -z "$(verdict_of "$J_OUT" PROV-PRESENCE)" ] \
  && ok "P10 REGRESSION BOUND — no other provenance record is emitted off-corpus" \
  || bad "P10 a graded record leaked outside the corpus: '$(verdict_of "$J_OUT" PROV-PRESENCE)'"

# --- P11: an unreadable comment is ERROR, never PASS. ---
prov_run "$VERIFY" "$P_CONF" "$PROVD/does-not-exist.txt"; J_P11="$PROV_JSON"
[ "$(verdict_of "$J_P11" PROV-DELTA)" = ERROR ] \
  && ok "P11 SPECIFICITY — --stage4-comment naming a non-existent path is ERROR, never PASS" \
  || bad "P11 DELTA expected ERROR, got '$(verdict_of "$J_P11" PROV-DELTA)'"
prov_run "$VERIFY" "$P_CONF" "$PROVD"
v98_is "P11 directory" "$V98_DIR" "a directory given as the comment path is named as no readable file, not as a comment with no elements"

# --- Coverage record carries its denominators. ---
case "$(observed_of "$J_P1" PROV-COVERAGE)" in
  *labels_found=*plan_lines=*delta_source=*) ok "COVERAGE reports its denominators (labels_found / plan_lines / delta_source)" ;;
  *) bad "COVERAGE denominators missing: '$(observed_of "$J_P1" PROV-COVERAGE)'" ;;
esac
case "$(observed_of "$J_P1" PROV-COVERAGE)" in
  *survival-rows-1-5-only*) ok "COVERAGE states the delta-limb SCOPE, so it is visible rather than inferred" ;;
  *) bad "COVERAGE does not state the delta set scope: '$(observed_of "$J_P1" PROV-COVERAGE)'" ;;
esac

# --- P12: NON-SYNTHETIC historical replay. The releases that motivated the card. ---
V431="release/releases/plans/v4/v4.31_RELEASE_PLAN.md"
V437="release/releases/plans/v4/v4.37_RELEASE_PLAN.md"
# PRECONDITION, load-bearing for the same reason A10/A11's is: a missing target
# yields empty output, and an empty verdict would grade as "not FAIL" on the v4.31
# arm — a false green produced by a file that was never read.
if [ ! -f "$REPO_ROOT/$V431" ] || [ ! -f "$REPO_ROOT/$V437" ]; then
  bad "P12 PRECONDITION — a replay target is absent (v4.31/v4.37 relocated or renamed?); the arms below cannot grade"
else
  prov_run "$VERIFY" "$REPO_ROOT/$V431"; J_431="$PROV_JSON"
  prov_run "$VERIFY" "$REPO_ROOT/$V437"; J_437="$PROV_JSON"
  printf '       replay: v4.31 %s\n       replay: v4.37 %s\n' \
    "$(observed_of "$J_431" PROV-COVERAGE)" "$(observed_of "$J_437" PROV-COVERAGE)"
  [ "$(verdict_of "$J_437" PROV-PRESENCE)" = FAIL ] \
    && ok "P12 HISTORICAL REPLAY — v4.37 (merged with no label) FAILs presence" \
    || bad "P12 v4.37 did not fail presence (got '$(verdict_of "$J_437" PROV-PRESENCE)') — the live recurrence is not caught"
  [ "$(verdict_of "$J_431" PROV-PRESENCE)" = PASS ] \
    && ok "P12 CONTROL — v4.31 (which DID carry the label) still passes (not a stuck-on probe)" \
    || bad "P12 v4.31 failed presence too — the replay flags everything and proves nothing"
fi

# ---------------------------------------------------------------------------
# G7-M — MUTATION ARMS for provenance-survival. Same contract as G6-M: each
# deletes ONE observing step and asserts an arm changes its answer.
# ---------------------------------------------------------------------------
echo "G7-M — provenance mutation arms (each deletes one observing step)"
PMUTD="$(mktemp -d -t verify-plan-prov-mut.XXXXXX)"
pmutate() {
  local name="$1"; shift
  local dst="$PMUTD/$name.sh"
  cp "$VERIFY" "$dst"
  local e
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  printf '%s' "$dst"
}

# M9 — the must-flag emission. Reads the VERDICT, not the prose: flipping the
# verdict while leaving the observed text intact is exactly how a neutered control
# still looks healthy in an evidence table.
M9="$(pmutate m9-presence-neutered 's/"at least one conformant single-line label" "\$VERDICT_FAIL"/"at least one conformant single-line label" "$VERDICT_PASS"/')"
prov_run "$M9" "$P_ABS"
[ "$(verdict_of "$PROV_JSON" PROV-PRESENCE)" != FAIL ] \
  && ok "M9 presence FAIL emission neutered — mutation detected (verdict moved to '$(verdict_of "$PROV_JSON" PROV-PRESENCE)')" \
  || bad "M9 SURVIVED — the label-absent plan still FAILs with the FAIL emission removed"
[ "$PROV_RC" -eq 0 ] \
  && ok "M9 CONTROL — the neutered build also stops exiting 3 (the verdict really is load-bearing)" \
  || bad "M9 control — the neutered build still exits $PROV_RC"

# M10 — WIRING. With the main() record source removed the family emits NOTHING.
M10="$(pmutate m10-unwired 's/prov_records="\$\(handle_provenance_survival "\$PLAN_ABS" \|\| true\)"/prov_records=""/')"
prov_run "$M10" "$P_ABS"; J_M10="$PROV_JSON"
[ -z "$(observed_of "$J_M10" PROV-COVERAGE)" ] && [ -z "$(verdict_of "$J_M10" PROV-PRESENCE)" ] \
  && ok "M10 WIRING — the unwired mutant emits no provenance records at all" \
  || bad "M10 the unwired mutant still emitted provenance records — the mutation did not take"
grep -q 'PROV-COVERAGE' <<<"$J_P2" \
  && ok "M10 CONTROL — the wired build DOES emit the coverage record (absence is detectable)" \
  || bad "M10 control — the wired build emitted no coverage record either; M10 proves nothing"

# M11 — the DIRECTION OF THE DEFAULT. This is the arm that proves withholding the
# Stage-4 comment cannot buy a pass. It is the substitute for the fixture-refusal
# guard fcm-delivery has, and it is the whole reason that refusal was not copied.
M11="$(pmutate m11-absent-comment-passes 's/"no survival element lost at transcription" "\$VERDICT_SKIP"/"no survival element lost at transcription" "$VERDICT_PASS"/')"
prov_run "$M11" "$P_ABS"
[ "$(verdict_of "$PROV_JSON" PROV-DELTA)" != SKIP ] \
  && ok "M11 absent-evidence SKIP flipped to PASS — mutation detected (withholding would buy a pass)" \
  || bad "M11 SURVIVED — the absent-comment arm still SKIPs with the SKIP emission removed"

# M12 — the grammar must-flag emission.
M12="$(pmutate m12-grammar-neutered 's/source" "\$VERDICT_FAIL"/source" "$VERDICT_PASS"/')"
prov_run "$M12" "$(prov_stage prov-form-b-no-rationale.md)"
[ "$(verdict_of "$PROV_JSON" PROV-GRAMMAR)" != FAIL ] \
  && ok "M12 grammar FAIL emission neutered — mutation detected" \
  || bad "M12 SURVIVED — a non-conformant label still FAILs with the FAIL emission removed"

# M13 — the delta SET. Removing the label detector from the element sweep must move
# P4, or the delta limb is not really computing a set difference.
M13="$(pmutate m13-no-label-element '/domain_practice-label/d')"
prov_run "$M13" "$P_ABS" "$C_LABEL"
case "$(observed_of "$PROV_JSON" PROV-DELTA)" in
  *domain_practice-label*) bad "M13 SURVIVED — the lost element is still reported with its detector deleted" ;;
  *) ok "M13 delta element detector removed — mutation detected (observed moved to '$(observed_of "$PROV_JSON" PROV-DELTA)')" ;;
esac

# --- V7898 — the comparison under an awk that refuses a newline in a -v value, and with the step
#     broken. mutate_proved's own folder went with G9-M, so its mutants are written to this group's. ---
MUTD2="$PMUTD"
# prov_strict_awk <dir> — an awk that refuses a newline inside a -v value whatever the host awk
# does, and, with a non-empty fail-token file beside it, fails any call whose arguments hold that text.
prov_strict_awk() {
  mkdir -p "$1"
  cat > "$1/awk" <<'STRICTAWK'
#!/bin/bash
here="$(cd "$(dirname "$0")" && pwd)"
prev=""
for a in "$@"; do
  if [ "$prev" = "-v" ]; then case "$a" in *$'\n'*) echo "strict-awk: newline in -v value" >&2; exit 2 ;; esac; fi
  case "$a" in -v?*) case "$a" in *$'\n'*) echo "strict-awk: newline in -v value" >&2; exit 2 ;; esac ;; esac
  if [ -s "$here/fail-token" ]; then case "$a" in *"$(cat "$here/fail-token")"*) echo "strict-awk: forced failure" >&2; exit 2 ;; esac; fi
  prev="$a"
done
exec /usr/bin/awk "$@"
STRICTAWK
  chmod +x "$1/awk"
}
# v98_refused — how many calls the strict awk refused in the last prov_run.
v98_refused() { grep -c -F 'strict-awk: newline in -v value' "$PROVD/stderr" || true; }
# v98_failed <status> <bytes> — the reading of a comparison that did not run to its end.
v98_failed() { printf 'ERROR/prov-delta-comparison-failed (the set-difference step exited %s and wrote %s bytes; the two sets were not compared, so this is not a pass)' "$1" "$2"; }
V98_AWK="$PMUTD/strict"; prov_strict_awk "$V98_AWK"
V98_FORCED="$PMUTD/forced"; prov_strict_awk "$V98_FORCED"; printf 'prov-delta-set-difference' > "$V98_FORCED/fail-token"
V98_EMPTY="$PMUTD/emptytoken"; prov_strict_awk "$V98_EMPTY"; : > "$V98_EMPTY/fail-token"
# Each sed expression below changes one line of the verifier.
V98_OLD="s/printf '#plan.*\" \\| awk '\$/printf '%s\\\\n#end\\\\n' \"\$c_elems\" | awk -v have=\"\$p_elems\" 'BEGIN { n = split(have, a, \"\\\\n\"); for (i = 1; i <= n; i++) seen[a[i]] = 1; side = \"#plan#comment\" }/"
V98_NOCHECK='s/^    if \[ "\$d_rc" -ne 0 \] \|\| .*; then$/    if false; then/'
V98_SILENT="s/( \"\\\$c_elems\" \\| awk )'\$/\\1'{ next }'; : '/"

mutate_proved v7898-ac2-strict "s|^PATH=\"/usr/bin|PATH=\"$V98_AWK:/usr/bin|"
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC2 strict awk" "$V98_LOST" "under an awk that refuses a newline in a -v value the lost element is still named"
[ "$(v98_refused)" = 0 ] && ok "V7898-AC2 strict awk — no call was refused: no value holding a newline rides in a -v assignment" \
  || bad "V7898-AC2 strict awk — $(v98_refused) call(s) refused (want 0)"
mutate_proved v7898-ac2-m1-old-step "s|^PATH=\"/usr/bin|PATH=\"$V98_AWK:/usr/bin|" "$V98_OLD" "$V98_NOCHECK"
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC2 M1 detected" 'PASS/prov-no-loss (comment_elements=3 all present in the plan)' "with the old step restored, its call is refused and the lost element PASSes"
[ "$(v98_refused)" = 1 ] && ok "V7898-AC2 M1 — the strict awk refused that call, so the count of refusals above can be other than 0" \
  || bad "V7898-AC2 M1 — $(v98_refused) call(s) refused (want 1)"
mutate_proved v7898-ac2-m2-old-value "s|^PATH=\"/usr/bin|PATH=\"$V98_AWK:/usr/bin|" "$V98_OLD"
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC2 M2" "$(v98_failed 2 0)" "with only the old -v value restored, the refused call is an ERROR and not a pass"

mutate_proved v7898-d2-m1-empty-comment 's/^    if \[ "\$c_n" -eq 0 \]; then .*$//'
prov_run "$MUT_PATH" "$P_CONF" "$C_THIN"
v98_is "V7898-D2 M1 detected" 'PASS/prov-no-loss (comment_elements=0 all present in the plan)' "with the empty-comment line removed, nothing compared reads as nothing lost"

mutate_proved p11-m1-directory 's/^    if \[ ! -f "\$ARG_STAGE4_COMMENT" \] \|\| /    if /'
prov_run "$MUT_PATH" "$P_CONF" "$PROVD"
v98_is "P11 M1 detected" "$V98_NONE" "with the regular-file test removed, a directory reads as a comment with no elements"
mutate_proved v7898-ac3-m1-separator 's/\(m\+\+ \? "," : ""\)/(m++ ? "" : "")/'
prov_run "$MUT_PATH" "$P_CONF" "$C_TWO"
v98_is "V7898-AC3 M1 detected" "${V98_TWO/plan,release/planrelease}" "with no separator, two lost names run together"
mutate_proved v7898-ac3-m2-element '/^  if grep -qE .Verification Plan. /d'
prov_run "$MUT_PATH" "$P_CONF" "$C_TWO"
v98_is "V7898-AC3 M2 detected" "$V98_LOST" "with the Verification Plan not looked for, its loss is not reported"

mutate_proved v7898-ac4-forced "s|^PATH=\"/usr/bin|PATH=\"$V98_FORCED:/usr/bin|"
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 forced failure" "$(v98_failed 2 0)" "a comparison whose awk fails is an ERROR, on a pair that would PASS"
[ "$PROV_RC" -eq 3 ] && ok "V7898-AC4 forced failure — the ERROR reaches the exit (3)" || bad "V7898-AC4 forced failure — the run exits $PROV_RC (want 3)"
mutate_proved v7898-ac4-specificity "s|^PATH=\"/usr/bin|PATH=\"$V98_EMPTY:/usr/bin|"
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 specificity" "$V98_SAME" "the same awk with nothing to fail on changes no reading"

mutate_proved v7898-ac4-silent "$V98_SILENT"
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC4 silent step" "$(v98_failed 0 0)" "a step that exits 0 and writes nothing is an ERROR, on the pair that has a loss"
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 silent step, no loss" "$(v98_failed 0 0)" "and on the pair that has none"
mutate_proved v7898-ac4-m1-no-completion "$V98_SILENT" 's/ \|\| \[ "\$d_done" != "prov-delta-compared" \]//' 's/ \|\| \[ "\$d_out" = "\$d_done" \]//'
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC4 M1 detected" 'PASS/prov-no-loss (comment_elements=3 all present in the plan)' "with the completion record not read, the silent step PASSes a lost element"

mutate_proved v7898-ac4-one-side "s/#comment.*\" \\| awk/' \"\$p_elems\" | awk/"
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC4 one side missing" "$(v98_failed 0 22)" "a stream cut before the comment's set is incomplete, and an ERROR"
mutate_proved v7898-ac4-m2-any-order "s/#comment.*\" \\| awk/' \"\$p_elems\" | awk/" 's/\(side == "#plan#comment#end"\) \? "prov-delta-compared" : "prov-delta-incomplete"/"prov-delta-compared"/'
prov_run "$MUT_PATH" "$P_CONF" "$C_STAMP"
v98_is "V7898-AC4 M2 detected" 'PASS/prov-no-loss (comment_elements=3 all present in the plan)' "with the headers not checked, a stream that lost the comment's set PASSes"

V98_EXITS='s/^(      END \{ printf .*) \}'"'"' \)" \|\| d_rc=\$\?$/\1; exit 1 }'"'"' )" || d_rc=$?/'
mutate_proved v7898-ac4-late-failure "$V98_EXITS"
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 late failure" "$(v98_failed 1 20)" "a step that writes its whole output and then exits 1 is an ERROR"
mutate_proved v7898-ac4-m3-status-unread "$V98_EXITS" 's/if \[ "\$d_rc" -ne 0 \] \|\| /if /'
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 M3 detected" "$V98_SAME" "with the exit status not read, that failed step PASSes"

V98_ONELINE='s/(END \{ printf ")\\n%s/\1%s/'
mutate_proved v7898-ac4-one-line "$V98_ONELINE"
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 no line for the result" "$(v98_failed 0 19)" "output that holds the completion record and no result line is an ERROR"
mutate_proved v7898-ac4-m4-one-line-accepted "$V98_ONELINE" 's/ \|\| \[ "\$d_out" = "\$d_done" \]//'
prov_run "$MUT_PATH" "$P_CONF" "$C_LABEL"
v98_is "V7898-AC4 M4 detected" 'FAIL/prov-elements-lost:prov-delta-compared (present in the Stage-4 comment, absent from the plan; denominator=2)' "with that not checked, the completion record itself is reported as a lost element"

rm -rf "$PMUTD"
rm -rf "$PROVD"

# ---------------------------------------------------------------------------
# G10 — #6383: the header-trap regression arm, the runtime-suite verdict floor,
#       the roll-up denominator, and declared-not-inferred FCM intent.
#
# Four properties, each with a seeded failure that MUST flip it:
#   (H)  a data row carrying schema vocabulary is indexed as DATA — the arm the
#        already-landed positional header fix shipped WITHOUT.
#   (R)  handle_runtime_suite cannot return PASS, and the retired keyword route
#        can no longer steal an executable row from the family that runs it.
#   (D)  the verdict roll-up carries the denominator its counts were taken over.
#   (V)  FCM intent is the FIRST verb token of the path-stripped declaration;
#        annotation prose and filename segments decide nothing.
# ---------------------------------------------------------------------------
echo
echo "G10 — #6383: header trap · runtime floor · roll-up denominator · declared intent"

FIX_TRAP="release/tools/tests/fixtures/verify-plan-header-trap.md"
FIX_TRAPCTL="release/tools/tests/fixtures/verify-plan-header-trap-control.md"
FIX_HIJACK="release/tools/tests/fixtures/verify-plan-runtime-hijack.md"
FIX_NOTABLE="release/tools/tests/fixtures/verify-plan-no-table.md"

# rows_of <json> — the roll-up denominator. acs_of <json> — emitted AC-N records.
# sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
rows_of() { sed -n 's/.*"per_issue_rows": \([0-9]*\).*/\1/p' <<<"$1" | head -1; }
acs_of()  { grep -c '"id":"AC-' <<<"$1" || true; }

MUTD3="$(mktemp -d -t verify-plan-6383-mut.XXXXXX)"
m6383() {
  local name="$1"; shift
  local dst="$MUTD3/$name.sh" e
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  if cmp -s "$VERIFY" "$dst"; then
    bad "$name — MUTATION DID NOT TAKE (mutant is byte-identical); the paired arm would pass vacuously"
  else
    ok "$name — mutation applied (mutant bytes differ from the shipped tool)"
  fi
}

# --- H: the header trap. THE ARM 94dcadb7 SHIPPED WITHOUT. -------------------
vrp_run "$VERIFY" "$FIX_TRAP";    J_TRAP="$VRP_JSON"
vrp_run "$VERIFY" "$FIX_TRAPCTL"; J_TRAPC="$VRP_JSON"
R_TRAP="$(rows_of "$J_TRAP")"; R_TRAPC="$(rows_of "$J_TRAPC")"
A_TRAP="$(acs_of "$J_TRAP")";  A_TRAPC="$(acs_of "$J_TRAPC")"

# H-0 is the arm that stops H-1 from being 0 == 0. Two files that both parsed to
# nothing would "agree" perfectly, which is the vacuity this group exists to
# refuse. Assert the population is non-empty BEFORE asserting the pair matches.
[ "${R_TRAP:-0}" -eq 4 ] \
  && ok "H-0 SENSITIVITY — the trap fixture indexes all 4 of its data rows (the pair below is not 0 == 0)" \
  || bad "H-0 expected 4 indexed rows in the trap fixture, got '${R_TRAP:-<none>}'"
[ "$R_TRAP" = "$R_TRAPC" ] \
  && ok "H-1 a data cell carrying predicate / expected / verification method is indexed as DATA (trap $R_TRAP == control $R_TRAPC)" \
  || bad "H-1 trap indexed $R_TRAP rows, control indexed $R_TRAPC — a trap row was consumed as a header"
[ "$A_TRAP" = "$A_TRAPC" ] && [ "${A_TRAP:-0}" -eq 4 ] \
  && ok "H-2 every indexed trap row also EMITS a record ($A_TRAP == $A_TRAPC) — nothing vanished after indexing" \
  || bad "H-2 emitted AC records differ: trap $A_TRAP vs control $A_TRAPC (expected 4 each)"

# H-M — SEEDED FAILURE. Revert the positional anchor so every row is header
# eligible again. Only the TRAP fixture loses rows, so the PAIR separates; that
# separation is what proves H-1 observes the fix rather than the fixture.
m6383 g10-m1-header-not-positional 's/if \(block_row == 1\) \{/if (block_row >= 1) {/'
vrp_run "$MUT_PATH" "$FIX_TRAP";    JM_TRAP="$VRP_JSON"
vrp_run "$MUT_PATH" "$FIX_TRAPCTL"; JM_TRAPC="$VRP_JSON"
MR_TRAP="$(rows_of "$JM_TRAP")"; MR_TRAPC="$(rows_of "$JM_TRAPC")"
[ "$MR_TRAP" != "$MR_TRAPC" ] \
  && ok "H-M mutation detected — with the positional anchor reverted the pair separates (trap $MR_TRAP vs control $MR_TRAPC)" \
  || bad "H-M SURVIVED — trap and control still agree at $MR_TRAP with the anchor reverted; H-1 observes nothing"
[ "${MR_TRAPC:-0}" -eq 4 ] \
  && ok "H-M CONTROL — the mutation costs the control fixture nothing (still 4); the loss is attributable to the trap vocabulary" \
  || bad "H-M control — the control fixture also moved to '${MR_TRAPC:-<none>}'; the mutation is not isolating the trap"

# --- R: the runtime-suite verdict floor + the retired keyword route ----------
vrp_run "$VERIFY" "$FIX_HIJACK"; J_HJ="$VRP_JSON"; RC_HJ="$VRP_RC"

# R-0 STRUCTURAL. "Cannot return PASS without an executed check" is checkable at
# the source: the function performs no execution, so PASS must not be reachable
# from its body at all: neither the verdict itself nor a call to a function that
# grades and can return it. The sensitivity arm runs the SAME extractor over
# handle_per_issue, which grades through those calls — without it, a broken
# extractor would report a clean zero.
RS_BODY="$(awk '/^handle_runtime_suite\(\) \{/,/^\}/' "$VERIFY")"
PI_BODY="$(awk '/^handle_per_issue\(\) \{/,/^\}/' "$VERIFY")"
R0_PASSES='VERDICT_PASS|grade_limbs|grade_on_method_comparator|grade_without_method_comparator'
RS_HITS="$(grep -c -E "$R0_PASSES" <<<"$RS_BODY" || true)"
PI_HITS="$(grep -c -E "$R0_PASSES" <<<"$PI_BODY" || true)"
[ "${PI_HITS:-0}" -gt 0 ] \
  && ok "R-0 SENSITIVITY — the body extractor finds the calls that can return PASS in handle_per_issue ($PI_HITS); a zero below is a real absence" \
  || bad "R-0 the extractor found no way to PASS in handle_per_issue either — it is broken, and R-0 would pass vacuously"
[ "${RS_HITS:-0}" -eq 0 ] \
  && ok "R-0 handle_runtime_suite cannot return PASS — neither VERDICT_PASS nor a call that grades appears in its body" \
  || bad "R-0 VERDICT_PASS or a call that grades appears $RS_HITS time(s) in handle_runtime_suite; the family can fabricate a pass again"

# R-1 THE HIJACK. AC-1 and AC-2 carry the SAME grep command; AC-2 merely says
# "Exercise the register" first. Before the fix AC-1 executed and AC-2 did not.
[ "$(family_of "$J_HJ" AC-1)" = "per-issue" ] && [ "$(family_of "$J_HJ" AC-2)" = "per-issue" ] \
  && ok "R-1 an executable row is not stolen by prose — bare and Exercise-prefixed both classify per-issue" \
  || bad "R-1 families differ: AC-1 '$(family_of "$J_HJ" AC-1)' vs AC-2 '$(family_of "$J_HJ" AC-2)'"
[ "$(verdict_of "$J_HJ" AC-1)" = "PASS" ] && [ "$(verdict_of "$J_HJ" AC-2)" = "PASS" ] \
  && ok "R-1b both rows EXECUTE and agree (PASS / PASS) — the earned verdict and the once-fabricated one now coincide honestly" \
  || bad "R-1b verdicts differ: AC-1 '$(verdict_of "$J_HJ" AC-1)' vs AC-2 '$(verdict_of "$J_HJ" AC-2)'"

# R-2 THE CARD AC. A method carrying `exercise`, no fail-word and no executable
# probe must not report PASS. It reaches the classifier's residual and grades SKIP
# no-executable-command-in-method: the executor read the method and found nothing it
# runs. Never a fabricated green.
[ "$(verdict_of "$J_HJ" AC-3)" != "PASS" ] \
  && ok "R-2 an 'exercise' method with no fail-word and no probe is NOT PASS (got '$(verdict_of "$J_HJ" AC-3)')" \
  || bad "R-2 an 'exercise' method still reports PASS — the fabricated-verdict path is open"

# R-3 THE SURVIVING ROUTE. A declared test-run subtype still reaches the family,
# floored at SKIP; a declared failure still FAILs. Without R-3 the retirement
# would have silently orphaned the handler, which is the same vacuity one level
# over: a floor on a family nothing can reach holds nothing down.
[ "$(family_of "$J_HJ" AC-4)" = "runtime-suite" ] && [ "$(verdict_of "$J_HJ" AC-4)" = "SKIP" ] \
  && ok "R-3 a declared suite-skip still reaches the family and is floored at SKIP" \
  || bad "R-3 AC-4 expected runtime-suite/SKIP, got '$(family_of "$J_HJ" AC-4)'/'$(verdict_of "$J_HJ" AC-4)'"
[ "$(family_of "$J_HJ" AC-5)" = "runtime-suite" ] && [ "$(verdict_of "$J_HJ" AC-5)" = "FAIL" ] \
  && ok "R-3b a declared suite-fail still FAILs — the floor does not swallow a recorded failure" \
  || bad "R-3b AC-5 expected runtime-suite/FAIL, got '$(family_of "$J_HJ" AC-5)'/'$(verdict_of "$J_HJ" AC-5)'"
[ "$RC_HJ" -eq 3 ] \
  && ok "R-3c the FAIL reaches the exit predicate (exit 3)" \
  || bad "R-3c expected exit 3 from the hijack fixture, got $RC_HJ"

# R-M1 — SEEDED FAILURE on the floor. Raise it and R-2 must flip.
m6383 g10-m2-floor-raised 's|"\$VERDICT_SKIP" "test-run/\$subtype \(not executed|"$VERDICT_PASS" "test-run/$subtype (not executed|'
vrp_run "$MUT_PATH" "$FIX_HIJACK"; JM_HJ="$VRP_JSON"
[ "$(verdict_of "$JM_HJ" AC-4)" = "PASS" ] \
  && ok "R-M1 mutation detected — with the floor raised the declared suite-skip fabricates a PASS again" \
  || bad "R-M1 SURVIVED — AC-4 is '$(verdict_of "$JM_HJ" AC-4)' with the floor raised; R-3 observes nothing"

# R-M2 — SEEDED FAILURES on the retired route, in two layers, because a runnable
# probe is now resolved ahead of every keyword arm (classify_family step 1).
# R-M2a re-inserts the prose keyword arm ALONE, above the executable arm, which is
# exactly the shape that stole the row: AC-2 must STAY per-issue, because the probe
# step resolves it first — the new layer holds. R-M2b re-inserts the arm AND
# removes the probe step: AC-2 must be stolen again while AC-1 is not — the
# original detection, so R-1 still observes the keyword arm's position. Position
# is the defect, so each mutation restores the position.
G10_PROSE_ROUTE='s#^    \*grep\*#    *runtime*suite*|*test-run*|*dispatch*the*runtime*|*suite-*|*exercise*) echo "runtime-suite"; return ;;\
    *grep*#'
m6383 g10-m3a-keyword-route-only "$G10_PROSE_ROUTE"
vrp_run "$MUT_PATH" "$FIX_HIJACK"; JM_HJ2A="$VRP_JSON"
if mutant_ran "R-M2a"; then
  [ "$(family_of "$JM_HJ2A" AC-2)" = "per-issue" ] \
    && ok "R-M2a with only the prose keyword route restored, AC-2 stays per-issue — the probe step resolves it first" \
    || bad "R-M2a AC-2 reads '$(family_of "$JM_HJ2A" AC-2)' with only the prose route restored — a keyword still steals a runnable probe"
fi
m6383 g10-m3-keyword-route-restored "$G10_PROSE_ROUTE" 's/^  if \[ -n "\$probe" \]; then echo "per-issue"; return; fi$/  :/'
vrp_run "$MUT_PATH" "$FIX_HIJACK"; JM_HJ2="$VRP_JSON"
[ "$(family_of "$JM_HJ2" AC-1)" = "per-issue" ] && [ "$(family_of "$JM_HJ2" AC-2)" = "runtime-suite" ] \
  && ok "R-M2b mutation detected — with the keyword route restored above the executable arm and the probe step removed, AC-2 is stolen again while AC-1 is not" \
  || bad "R-M2b SURVIVED — AC-1 '$(family_of "$JM_HJ2" AC-1)' / AC-2 '$(family_of "$JM_HJ2" AC-2)'; R-1 observes nothing"

# --- D: the roll-up denominator ---------------------------------------------
vrp_run "$VERIFY" "$FIX_NOTABLE"; J_NT="$VRP_JSON"; RC_NT="$VRP_RC"
R_NT="$(rows_of "$J_NT")"

# THE CARD AC: run against a plan WITH a per-issue table and one WITHOUT, and
# observe DIFFERENT denominators. Both report 0 ERROR, which is precisely why
# the error count alone was never interpretable.
[ "${R_NT:-x}" = "0" ] && [ "${R_TRAP:-0}" -gt 0 ] && [ "$R_NT" != "$R_TRAP" ] \
  && ok "D-1 a plan with a per-issue table and one without report DIFFERENT denominators ($R_TRAP vs $R_NT)" \
  || bad "D-1 denominators did not separate: with-table '$R_TRAP', without-table '${R_NT:-<none>}'"
# sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
E_NT="$(sed -n 's/.*"error": \([0-9]*\).*/\1/p' <<<"$J_NT" | head -1)"
# sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
E_TRAP="$(sed -n 's/.*"error": \([0-9]*\).*/\1/p' <<<"$J_TRAP" | head -1)"
[ "$E_NT" = "0" ] && [ "$E_TRAP" = "0" ] \
  && ok "D-1b BOTH report 0 ERROR — which is exactly why 0 ERROR alone was uninterpretable, and why the denominator is the fix" \
  || bad "D-1b expected 0 ERROR from both; got no-table '$E_NT', trap '$E_TRAP'"

# D-2 the markdown render must SAY it found nothing, not merely report a zero.
set +e
MD_NT="$("$VERIFY" --no-color --format=md --root "$REPO_ROOT" "$REPO_ROOT/$FIX_NOTABLE" 2>/dev/null)"
set -e
grep -q 'no per-issue verification table found' <<<"$MD_NT" \
  && ok "D-2 the md roll-up STATES the empty denominator rather than rendering a clean-looking zero" \
  || bad "D-2 the md roll-up does not name the empty denominator: '$(tail -1 <<<"$MD_NT")'"
grep -qF '(4 per-issue row(s), ' <<<"$("$VERIFY" --no-color --format=md --root "$REPO_ROOT" "$REPO_ROOT/$FIX_TRAP" 2>/dev/null)" \
  && ok "D-2b CONTROL — a plan that DOES carry a table renders its row count instead of the empty-denominator statement" \
  || bad "D-2b the with-table md roll-up does not carry its row count"

# D-M — SEEDED FAILURE. Zero the denominator at its source. D-1 must flip.
# ANCHORED ON THE ASSIGNMENT, NOT ITS BODY. The previous form pinned the exact
# pipeline text and silently stopped matching the moment #6234 changed the
# counter — the mutant went byte-identical and the paired arm would have passed
# vacuously. It was caught only because the harness asserts the mutant differs.
m6383 g10-m4-denominator-zeroed 's/^  PER_ISSUE_ROWS=.*$/  PER_ISSUE_ROWS=0/'
vrp_run "$MUT_PATH" "$FIX_TRAP"; JM_TRAP2="$VRP_JSON"
[ "$(rows_of "$JM_TRAP2")" = "0" ] \
  && ok "D-M mutation detected — with the counter zeroed the with-table plan reports the empty-denominator statement too" \
  || bad "D-M SURVIVED — the mutant still reports '$(rows_of "$JM_TRAP2")' rows; D-1 observes nothing"

# --- V: FCM intent is DECLARED, not inferred --------------------------------
fcm_run "$VERIFY" fcm-verbof-trap.md "$DIFF_PRESENT";    J_VTRAP="$FCM_JSON"
fcm_run "$VERIFY" fcm-verbof-control.md "$DIFF_PRESENT"; J_VCTL="$FCM_JSON"

# V-1 THE PAIR. The only variable across these two fixtures is annotation prose.
# Before the fix it moved the assertion onto a DIFFERENT FILE: row 1 (a declared
# EDIT whose note says "add") became an ADD obligation and FAILed, while row 2
# (a declared ADD whose note says "renamed") was classified rename, counted
# excluded, and its obligation vanished with no record at all. Both directions,
# one fixture.
[ "$(observed_of "$J_VTRAP" FCM-1)" = "$(observed_of "$J_VCTL" FCM-1)" ] \
  && ok "V-1 annotation prose cannot move the assertion — trap and control grade the SAME file identically ('$(observed_of "$J_VTRAP" FCM-1)')" \
  || bad "V-1 records diverge: trap '$(observed_of "$J_VTRAP" FCM-1)' vs control '$(observed_of "$J_VCTL" FCM-1)'"
[ "$(verdict_of "$J_VTRAP" FCM-1)" = "PASS" ] && [ "$(verdict_of "$J_VCTL" FCM-1)" = "PASS" ] \
  && ok "V-1b both PASS — the declared EDIT raises no false obligation and the declared ADD is delivered" \
  || bad "V-1b verdicts differ: trap '$(verdict_of "$J_VTRAP" FCM-1)' vs control '$(verdict_of "$J_VCTL" FCM-1)'"

# V-2 THE VACUITY HALF. A declared ADD carrying a rename annotation must be
# COUNTED, never dropped into `excluded`. excluded=0 is the whole assertion:
# an ADD in `excluded` is a declared obligation the gate can never fail on.
case "$(observed_of "$J_VTRAP" FCM-COVERAGE)" in
  *"obligations=1 excluded=0"*) ok "V-2 a declared ADD annotated 'renamed from …' is an OBLIGATION, not an exclusion (obligations=1 excluded=0)" ;;
  *) bad "V-2 coverage expected 'obligations=1 excluded=0', got '$(observed_of "$J_VTRAP" FCM-COVERAGE)'" ;;
esac

# V-3 THE DISCLOSURE. The residual — a row whose winning verb is not its first
# token — is reported rather than errored. The control arm is what makes the
# counter meaningful: it must read 0 on the same two paths and intents.
case "$(observed_of "$J_VTRAP" FCM-COVERAGE)" in
  *prose_led=1*) ok "V-3 the prose-led row is DISCLOSED in the coverage record (prose_led=1), not converted to an ERROR" ;;
  *) bad "V-3 expected prose_led=1 in the trap coverage record, got '$(observed_of "$J_VTRAP" FCM-COVERAGE)'" ;;
esac
case "$(observed_of "$J_VCTL" FCM-COVERAGE)" in
  *prose_led=0*) ok "V-3b CONTROL — the annotation-free twin reads prose_led=0, so the counter tracks prose and not the paths" ;;
  *) bad "V-3b expected prose_led=0 in the control coverage record, got '$(observed_of "$J_VCTL" FCM-COVERAGE)'" ;;
esac

# V-4 SCOPE. A path segment is not a declaration: a bare path whose own slug
# carries the word `edit` is intent-UNDECLARED, and undeclared is counted and
# reported — never silently promoted to an intent the author never wrote.
fcm_run "$VERIFY" fcm-verbof-pathword.md "$DIFF_ABSENT"; J_VPW="$FCM_JSON"
case "$(observed_of "$J_VPW" FCM-COVERAGE)" in
  *"declared=2 interpreted=1"*uninterpreted:1*) ok "V-4 a filename containing 'edit' does not declare an EDIT (declared=2 interpreted=1)" ;;
  *) bad "V-4 coverage expected declared=2 interpreted=1 with uninterpreted:1, got '$(observed_of "$J_VPW" FCM-COVERAGE)'" ;;
esac

# V-M1 — SEEDED FAILURE on POSITION. Restore the enum cascade so ADD is tested
# before EDIT again. V-1 must flip: the assertion moves back onto the wrong file.
m6383 g10-m5-enum-cascade-restored 's/      return firstverb\(u\)/      if (index(u,"ADD")) return "add"; return firstverb(u)/'
fcm_run "$MUT_PATH" fcm-verbof-trap.md "$DIFF_PRESENT"; JM_VTRAP="$FCM_JSON"
[ "$(observed_of "$JM_VTRAP" FCM-1)" != "$(observed_of "$J_VCTL" FCM-1)" ] \
  && ok "V-M1 mutation detected — with ADD tested ahead of position the trap grades a different file ('$(observed_of "$JM_VTRAP" FCM-1)')" \
  || bad "V-M1 SURVIVED — the trap still grades '$(observed_of "$JM_VTRAP" FCM-1)' with the cascade restored; V-1 observes nothing"

# V-M2 — SEEDED FAILURE on SCOPE. Stop stripping the declared path and V-4 must
# flip: the filename segment starts declaring an intent again.
m6383 g10-m6-path-not-stripped 's/      u  = toupper\(stripfirst\(s, p\)\)/      u  = toupper(s)/'
fcm_run "$MUT_PATH" fcm-verbof-pathword.md "$DIFF_ABSENT"; JM_VPW="$FCM_JSON"
case "$(observed_of "$JM_VPW" FCM-COVERAGE)" in
  *"declared=2 interpreted=2"*) ok "V-M2 mutation detected — unstripped, the filename segment declares an intent (interpreted 1 -> 2)" ;;
  *) bad "V-M2 SURVIVED — coverage is still '$(observed_of "$JM_VPW" FCM-COVERAGE)' with the path strip removed; V-4 observes nothing" ;;
esac

rm -rf "$MUTD3"

# ===========================================================================
# G11 — #6234: the record format, the header dialects, and the residual ERROR
#
# WHY THIS GROUP EXISTS, AND WHY THE OLD SUITE COULD NOT HAVE CAUGHT IT.
# All five pre-existing verify-plan fixtures carry a literal `AC` column — 10 of
# 10 indexed blocks — so the entire fixture corpus was drawn from the population
# that is IMMUNE to the empty-field collapse. Worse, the suite's only row-
# addressing primitives (verdict_of / family_of) key on `"id":"AC-N"`, which is
# the exact field the collapse destroys: under it every row reads `id` as the
# literal `PENDING`, so the helpers cannot address a collapsed row even in
# principle. 146 green assertions were structurally blind to this class.
#
# Every fixture below is drawn from the AFFECTED population, and every arm is
# paired with either a control that must NOT move or a seeded failure that must
# flip it.
# ===========================================================================
echo
echo "G11 — #6234: record format, header dialects, and the unindexable residual"

FIX_NOAC="release/tools/tests/fixtures/verify-plan-no-ac.md"
FIX_NOACCTL="release/tools/tests/fixtures/verify-plan-no-ac-control.md"
FIX_NOACNOEXP="release/tools/tests/fixtures/verify-plan-no-ac-no-expected.md"
FIX_MCLASS="release/tools/tests/fixtures/verify-plan-method-class.md"
FIX_CMDCOL="release/tools/tests/fixtures/verify-plan-command-col.md"
FIX_LONGFORM="release/tools/tests/fixtures/verify-plan-longform-method.md"
FIX_UNIDX="release/tools/tests/fixtures/verify-plan-unindexable.md"
FIX_NONVERIF="release/tools/tests/fixtures/verify-plan-nonverif-table.md"
FIX_EMPTYM="release/tools/tests/fixtures/verify-plan-empty-method-cell.md"
FIX_CIACPAR="release/tools/tests/fixtures/verify-plan-ciac-parity.md"

# field_by_issue <json> <issue> <field> — address a record by its ISSUE rather
# than by its id. Required here and not a convenience: a plan with no AC column
# has no AC identifier to key on, and inventing one would be the placeholder fix
# the acceptance criterion explicitly disqualifies.
field_by_issue() {
  local json="$1" iss="$2" fld="$3" obj
  obj="$(grep -oE "\{[^{}]*\"issue\":\"$iss\"[^{}]*\}" <<<"$json" || true)"
  # sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
  sed -n "s/.*\"$fld\":\"\([^\"]*\)\".*/\1/p" <<<"$obj" | head -1
}
pending_ids() { grep -c '"id":"PENDING"' <<<"$1" || true; }
# field_by_id <json> <id> <field> — the id-keyed twin. Used for the block-level
# diagnostic, whose ISSUE label is the literal `(plan)`: those parentheses are
# ERE metacharacters, so keying on the issue silently matches nothing and the
# arm reads an empty string. Caught by the arm failing rather than passing.
field_by_id() {
  local json="$1" the_id="$2" fld="$3" obj
  obj="$(grep -oE "\{[^{}]*\"id\":\"$the_id\"[^{}]*\}" <<<"$json" || true)"
  # sigpipe-idiom: allow — `sed`, not the here-string, is the signallable producer: the here-string feeds `sed`, and `sed` writes into the pipe `head -1` closes. Safe on SIZE, not on shape — the extracted field list is a few short lines, far under the pipe buffer, so `sed` writes it all and exits before `head` closes the read end.
  sed -n "s/.*\"$fld\":\"\([^\"]*\)\".*/\1/p" <<<"$obj" | head -1
}

# --- G11-A: THE CARD AC — per-row cell attribution, byte-compared -----------
vrp_run "$VERIFY" "$FIX_NOAC";    J_NOAC="$VRP_JSON"
vrp_run "$VERIFY" "$FIX_NOACCTL"; J_NOACC="$VRP_JSON"

M_NOAC="$(field_by_issue "$J_NOAC" '#811' method)"
E_NOAC="$(field_by_issue "$J_NOAC" '#811' expected)"
M_CTL="$(field_by_issue "$J_NOACC" '#811' method)"
E_CTL="$(field_by_issue "$J_NOACC" '#811' expected)"

# THE byte comparison that surfaced the defect: the emitted Method must equal the
# row's Verification-method cell and must DIFFER from its Expected-result cell.
[ "$M_NOAC" = '`test -f release/tools/verify-release-plan.sh`' ] && [ "$M_NOAC" != "$E_NOAC" ] \
  && ok "G11-A1 no-AC plan: the emitted Method is the METHOD cell and differs from the Expected cell ('$M_NOAC')" \
  || bad "G11-A1 cell attribution wrong on a no-AC plan: method='$M_NOAC' expected='$E_NOAC'"

# THE CONTROL. The AC column is the ONLY variable between the pair, and the two
# Method cells are byte-identical in the fixtures, so the emitted methods must be
# byte-identical too. This is what separates "the parser read the right column"
# from "the parser happened to produce a plausible string".
[ "$M_NOAC" = "$M_CTL" ] && [ "$E_NOAC" = "$E_CTL" ] \
  && ok "G11-A2 CONTROL — trap and control emit BYTE-IDENTICAL method and expected; the AC column changes nothing but the id" \
  || bad "G11-A2 the pair separated: trap method='$M_NOAC' vs control method='$M_CTL'"

[ "$(field_by_issue "$J_NOAC" '#811' id)" = "" ] && [ "$(field_by_issue "$J_NOACC" '#811' id)" = "AC-1" ] \
  && ok "G11-A3 the id field reports what the plan DECLARED — empty when there is no AC column, AC-1 when there is" \
  || bad "G11-A3 id fields wrong: trap '$(field_by_issue "$J_NOAC" '#811' id)', control '$(field_by_issue "$J_NOACC" '#811' id)'"

[ "$(pending_ids "$J_NOAC")" = "0" ] \
  && ok "G11-A4 zero records carry the collapse signature 'id:PENDING' — the marker stays in the position it was written to" \
  || bad "G11-A4 $(pending_ids "$J_NOAC") record(s) leaked the PENDING marker into the id field"

# --- G11-B: TWO empty interior fields (no AC and no Expected) ---------------
vrp_run "$VERIFY" "$FIX_NOACNOEXP"; J_NN="$VRP_JSON"
[ "$(field_by_issue "$J_NN" '#813' method)" = '`test -f release/tools/verify-release-plan.sh`' ] \
  && [ "$(pending_ids "$J_NN")" = "0" ] \
  && ok "G11-B1 a record with TWO empty interior fields still reads its method at the method position" \
  || bad "G11-B1 double-empty record mis-read: method='$(field_by_issue "$J_NN" '#813' method)'"

# --- G11-C: the CIAC parity record survives the read ------------------------
vrp_run "$VERIFY" "$FIX_CIACPAR"; J_CP="$VRP_JSON"
[ "$(family_of "$J_CP" CIAC-2)" = "parity-error" ] && [ "$(verdict_of "$J_CP" CIAC-2)" = "ERROR" ] \
  && ok "G11-C1 the CIAC parity record — whose field 2 is a literal empty string — keeps its family marker and ERRORs" \
  || bad "G11-C1 CIAC-2 family='$(family_of "$J_CP" CIAC-2)' verdict='$(verdict_of "$J_CP" CIAC-2)'; expected parity-error/ERROR"
[ "$(family_of "$J_CP" CIAC-1)" = "integration" ] && [ "$(verdict_of "$J_CP" CIAC-1)" = "PASS" ] \
  && ok "G11-C2 CONTROL — the conformant CIAC row in the same fixture still dispatches as integration and PASSes" \
  || bad "G11-C2 the conformant control row moved: family='$(family_of "$J_CP" CIAC-1)'"

# --- G11-D: the widened header dialects index -------------------------------
vrp_run "$VERIFY" "$FIX_MCLASS";   J_MC="$VRP_JSON"
vrp_run "$VERIFY" "$FIX_CMDCOL";   J_CC="$VRP_JSON"
vrp_run "$VERIFY" "$FIX_LONGFORM"; J_LF="$VRP_JSON"
[ "$(rows_of "$J_MC")" = "2" ] && [ "$(rows_of "$J_CC")" = "2" ] \
  && ok "G11-D1 the two unrecognised dialects index: 'Method class' 2 rows, 'Command' 2 rows (both were 0 before)" \
  || bad "G11-D1 dialects did not index: method-class '$(rows_of "$J_MC")', command '$(rows_of "$J_CC")'"
[ "$(rows_of "$J_LF")" = "2" ] \
  && ok "G11-D2 the long-form header 'Verification method (FMF-1-scoped)' still indexes — containment is preserved" \
  || bad "G11-D2 the long-form header stopped indexing: '$(rows_of "$J_LF")' rows"

# --- G11-E: the residual ERRORs, and does NOT false-positive ----------------
vrp_run "$VERIFY" "$FIX_UNIDX";    J_UI="$VRP_JSON"; RC_UI="$VRP_RC"
vrp_run "$VERIFY" "$FIX_NONVERIF"; J_NV="$VRP_JSON"; RC_NV="$VRP_RC"
U_N="$(grep -c '"family":"table-unindexable"' <<<"$J_UI" || true)"
[ "$U_N" = "1" ] && [ "$(field_by_id "$J_UI" TABLE expected)" = "rows=2" ] && [ "$RC_UI" = "3" ] \
  && ok "G11-E1 an unindexable table ERRORs ONCE per block carrying rows=2, and the run exits 3" \
  || bad "G11-E1 expected 1 block record/rows=2/exit 3; got n=$U_N rows='$(field_by_id "$J_UI" TABLE expected)' rc=$RC_UI"
case "$(field_by_id "$J_UI" TABLE method)" in
  *"| Issue | AC | Expected result |"*) ok "G11-E2 the ERROR carries the offending header VERBATIM, so the author can see which column is missing" ;;
  *) bad "G11-E2 the ERROR does not carry the header: '$(field_by_id "$J_UI" TABLE method)'" ;;
esac
# THE FALSE-POSITIVE CONTROL, and the reason the discriminator is not the looser
# rule. This table shares only the word `Issue` with the schema. ERROR means exit
# 3, so a rule that fires here turns a correct, shipped, unchangeable plan red.
[ "$(grep -c '"family":"table-unindexable"' <<<"$J_NV" || true)" = "0" ] && [ "$RC_NV" = "0" ] \
  && ok "G11-E3 CONTROL — a table naming only 'Issue' is NOT a verification claim: 0 records, exit 0" \
  || bad "G11-E3 FALSE POSITIVE — the non-verification table produced a record or a non-zero exit (rc=$RC_NV)"
# --- G11-F: an empty Method cell inside an indexed table --------------------
vrp_run "$VERIFY" "$FIX_EMPTYM"; J_EM="$VRP_JSON"; RC_EM="$VRP_RC"
[ "$(family_of "$J_EM" AC-2)" = "method-cell-empty" ] && [ "$(verdict_of "$J_EM" AC-2)" = "ERROR" ] && [ "$RC_EM" = "3" ] \
  && ok "G11-F1 a row declaring a check with no method to run it is a NAMED ERROR, not a silent drop" \
  || bad "G11-F1 AC-2 family='$(family_of "$J_EM" AC-2)' verdict='$(verdict_of "$J_EM" AC-2)' rc=$RC_EM"
[ "$(verdict_of "$J_EM" AC-1)" = "PASS" ] \
  && ok "G11-F2 CONTROL — the populated row in the SAME table grades normally, so the ERROR is attributable to the empty cell" \
  || bad "G11-F2 the in-fixture control row moved: '$(verdict_of "$J_EM" AC-1)'"

# ===========================================================================
# G11-M — SEEDED FAILURES. Each mutation must FLIP the arm it is paired with.
# Without these the group is a set of control-shaped assertions, which is the
# defect class this milestone exists to eliminate.
# ===========================================================================
MUTD4="$(mktemp -d -t verify-plan-6234-mut.XXXXXX)"
m6234() {
  local name="$1"; shift
  local dst="$MUTD4/$name.sh" e
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  if cmp -s "$VERIFY" "$dst"; then
    bad "$name — MUTATION DID NOT TAKE (mutant is byte-identical); the paired arm would pass vacuously"
  else
    ok "$name — mutation applied (mutant bytes differ from the shipped tool)"
  fi
}

# M1 — REVERT THE DELIMITER TO A TAB. The replacement builds the tab through
# `printf %b` rather than a shell quote, so this expression carries no invisible
# literal tab that an editor could silently convert to spaces.
m6234 g11-m1-delimiter-reverted-to-tab 's/^readonly REC_FS=.*$/readonly REC_FS="$(printf %b \\\\011)"/'
vrp_run "$MUT_PATH" "$FIX_NOAC"; JM_NOAC="$VRP_JSON"
MM="$(field_by_issue "$JM_NOAC" '#811' method)"
[ "$(pending_ids "$JM_NOAC")" -gt 0 ] && [ "$MM" != "$M_NOAC" ] \
  && ok "G11-M1 mutation detected — under a whitespace delimiter the record shifts: ids read PENDING and the Method becomes '$MM'" \
  || bad "G11-M1 SURVIVED — pending=$(pending_ids "$JM_NOAC") method='$MM'; G11-A observes nothing"
vrp_run "$MUT_PATH" "$FIX_NOACCTL"; JM_NOACC="$VRP_JSON"
[ "$(field_by_issue "$JM_NOACC" '#811' method)" = "$M_CTL" ] \
  && ok "G11-M1b the SAME mutant leaves the AC-bearing control UNMOVED — which is why a fixture corpus drawn only from that population saw nothing" \
  || bad "G11-M1b the mutant moved the control too, so G11-M1 is not attributable to the empty field"

# M2 — REVERT THE WIDENING. The two dialects must stop indexing.
m6234 g11-m2-widening-reverted 's@else if \(c ~ /verification method/ \|\| c ~ /method class/ \|\|@else if (c ~ /verification method/ ||@; s@ *c == "method" \|\| c == "command"\) *\{ H\[i\] = 1;       h_hits\+\+ \}@                   c == "method")                              { H[i] = 1;       h_hits++ }@'
vrp_run "$MUT_PATH" "$FIX_MCLASS"; JM_MC="$VRP_JSON"
vrp_run "$MUT_PATH" "$FIX_CMDCOL"; JM_CC="$VRP_JSON"
[ "$(rows_of "$JM_MC")" = "0" ] && [ "$(rows_of "$JM_CC")" = "0" ] \
  && ok "G11-M2 mutation detected — with the widening reverted both dialects index 0 rows; G11-D1 flips" \
  || bad "G11-M2 SURVIVED — method-class '$(rows_of "$JM_MC")', command '$(rows_of "$JM_CC")'"
# AND the residual now fires on them, which is the whole point of pairing the
# widening with the ERROR: the rows do not vanish, they are named.
[ "$(grep -c '"family":"table-unindexable"' <<<"$JM_MC" || true)" -ge 1 ] \
  && ok "G11-M2b the reverted rows are NAMED, not lost — the residual ERROR fires on the same table" \
  || bad "G11-M2b the reverted rows vanished silently, which is the defect this card exists to close"

# M3 — THE EQUALITY REGRESSION, MADE EXECUTABLE. This is the amendment that was
# carried on a single measurement; here it is a test. Tightening containment to
# full-cell equality must de-index the long-form header.
m6234 g11-m3-method-match-tightened-to-equality 's@c ~ /verification method/ \|\| c ~ /method class/ \|\|@c == "verification method" || c == "method class" ||@'
vrp_run "$MUT_PATH" "$FIX_LONGFORM"; JM_LF="$VRP_JSON"
[ "$(rows_of "$JM_LF")" = "0" ] \
  && ok "G11-M3 mutation detected — full-cell equality silently de-indexes a header that works today; containment is load-bearing, not stylistic" \
  || bad "G11-M3 SURVIVED — the long-form header still indexes '$(rows_of "$JM_LF")' rows under equality"

# M4 — REMOVE THE RESIDUAL ERROR. The unindexable table must go silent again.
m6234 g11-m4-residual-error-removed 's@if \(h_method == 0 && \(h_ac > 0 \|\| h_expected > 0 \|\| h_pred > 0\)\) \{@if (0) {@'
vrp_run "$MUT_PATH" "$FIX_UNIDX"; JM_UI="$VRP_JSON"; RCM_UI="$VRP_RC"
[ "$(grep -c '"family":"table-unindexable"' <<<"$JM_UI" || true)" = "0" ] && [ "$RCM_UI" = "0" ] \
  && ok "G11-M4 mutation detected — without the residual arm the table suppresses its rows silently and the run exits 0" \
  || bad "G11-M4 SURVIVED — records still emitted (rc=$RCM_UI); G11-E1 observes nothing"

# M5 — WIDEN THE DISCRIMINATOR TO THE LOOSER RULE. The false-positive control
# must go red. This is the arm that would have caught the briefed predicate.
m6234 g11-m5-discriminator-loosened 's@if \(h_method == 0 && \(h_ac > 0 \|\| h_expected > 0 \|\| h_pred > 0\)\) \{@if (h_method == 0 \&\& h_hits >= 1) {@'
vrp_run "$MUT_PATH" "$FIX_NONVERIF"; JM_NV="$VRP_JSON"; RCM_NV="$VRP_RC"
[ "$(grep -c '"family":"table-unindexable"' <<<"$JM_NV" || true)" -ge 1 ] && [ "$RCM_NV" = "3" ] \
  && ok "G11-M5 mutation detected — the looser predicate ERRORs on a table making no verification claim and exits 3; G11-E3 flips" \
  || bad "G11-M5 SURVIVED — the looser predicate did not fire (rc=$RCM_NV), so G11-E3 proves nothing"

# M6 — REMOVE THE method-cell-empty ARM. The row must vanish silently.
m6234 g11-m6-empty-method-silent 's@^      if \(method == ""\) \{$@      if (method == "") { next } if (0) {@'
vrp_run "$MUT_PATH" "$FIX_EMPTYM"; JM_EM="$VRP_JSON"; RCM_EM="$VRP_RC"
[ "$(family_of "$JM_EM" AC-2)" = "" ] && [ "$RCM_EM" = "0" ] \
  && ok "G11-M6 mutation detected — without the arm the empty-method row vanishes with no record and the run exits 0" \
  || bad "G11-M6 SURVIVED — AC-2 family '$(family_of "$JM_EM" AC-2)' rc=$RCM_EM"

# M7 — DROP THE -F FROM THE CHECK THAT EVERY DECLARED CIAC HAS A RECORD. The cascade
# the delimiter change creates: read on awk default whitespace, a record's first field
# no longer isolates its id, so every id reads as unread and gets a second record.
m6234 g11-m7-declared-fs-dropped 's@awk -F"\$REC_FS" (.NF \{ print \$1 \}.)@awk \1@'
vrp_run "$MUT_PATH" "$FIX_CIACPAR"; JM_CP="$VRP_JSON"
[ "$(grep -c '"id":"CIAC-' <<<"$J_CP" || true)" = 2 ] && [ "$(grep -c '"id":"CIAC-' <<<"$JM_CP" || true)" = 4 ] \
  && ok "G11-M7 mutation detected — without -F the key runs past the id, so both declared ids read as unread and the CIAC records go from 2 to 4" \
  || bad "G11-M7 SURVIVED — CIAC records $(grep -c '"id":"CIAC-' <<<"$J_CP" || true) and, mutated, $(grep -c '"id":"CIAC-' <<<"$JM_CP" || true) (want 2 and 4); the -F cascade is untested"

rm -rf "$MUTD4"

# ===========================================================================
# G12 — FD-0 (V7531-AC1 / V7531-AC2): a method cell cannot read the record
#       stream the executor iterates.
#
# Both dispatch loops in main() iterate a here-string on fd 0. A method with no
# file operand read the loop's OWN remaining records: every row after it
# vanished with no record while the roll-up still reported the parser's full
# denominator, and the cell itself was graded on the records it swallowed. A
# stdin-reading child outside the verb route did the same and left a clean exit.
# Every arm below carries its criterion label, and every guard is paired with a
# seeded failure that must flip it.
# ===========================================================================
echo
echo "G12 — FD-0: a method cell cannot read the record stream (V7531-AC1 / V7531-AC2)"

FIX_DRAIN="release/tools/tests/fixtures/verify-plan-stdin-drain.md"
FIX_VERBS="release/tools/tests/fixtures/verify-plan-stdin-verbs.md"

# ciacs_of <json> — emitted CIAC-N records. CIAC-STREAM is deliberately NOT one:
# the tripwire's own record must never be counted as a recovered row.
# strunc_of <json> — completeness records the FD-0 tripwire emitted.
ciacs_of()  { grep -c '"id":"CIAC-[0-9]' <<<"$1" || true; }
strunc_of() { grep -c '"family":"stream-truncated"' <<<"$1" || true; }

# g12_refused <json> <id> <reason> — the row is an ERROR, its observed value
# names the reason, and it reads as a REFUSAL (the command never ran) rather than
# through the matcher-outcome text a command that ran and failed carries.
g12_refused() {
  local obs; obs="$(observed_of "$1" "$2")"
  [ "$(verdict_of "$1" "$2")" = ERROR ] || return 1
  case "$obs" in
    "$3 (not run — "*) : ;;
    # A method naming several commands lists them, and its designated command's
    # refusal is named in that list with the same remedy (the executor's METHOD
    # LIMBS): still a refusal, never a count.
    "limbs run 1 of "*"ERROR $3 (not run — "*) : ;;
    *) return 1 ;;
  esac
  case "$obs" in *"the matcher produced no readable result"*) return 1 ;; esac
  return 0
}

# The detector, extracted from the shipped file (tokenize_cmd was loaded in G8).
eval "$(sed -n '/^stdin_input_refusal()/,/^}/p' "$VERIFY")"
eval "$(sed -n '/^reads_stdin_cmd()/,/^}/p'     "$VERIFY")"
G12_DET=0
if type reads_stdin_cmd >/dev/null 2>&1 && type stdin_input_refusal >/dev/null 2>&1; then G12_DET=1; fi

# --- G12-0: SENSITIVITY — the detector exists, and the fixture still plants. ---
if [ "$G12_DET" -eq 1 ] && [ "$(reads_stdin_cmd 'grep -c -F "AC-"' || true)" = "stdin-reader:grep" ]; then
  ok "G12-0 V7531-AC1 SENSITIVITY — the detector is defined and names an operand-less grep (stdin-reader:grep)"
else
  bad "G12-0 V7531-AC1 reads_stdin_cmd is undefined or does not name an operand-less grep; every arm that depends on it grades nothing"
fi
G12_PLANTED="$(grep -c -F 'grep -c -F "AC-"' "$REPO_ROOT/$FIX_DRAIN" || true)"
[ "${G12_PLANTED:-0}" -ge 1 ] \
  && ok "G12-0b V7531-AC2 the drain fixture still carries its planted operand-less grep (without it every arm below is vacuous)" \
  || bad "G12-0b V7531-AC2 the drain fixture no longer carries its planted cell; the arms below would grade nothing"

# --- G12-1..G12-3: the drain fixture (V7531-AC2). ---
vrp_run "$VERIFY" "$FIX_DRAIN"; J_DRAIN="$VRP_JSON"; RC_DRAIN="$VRP_RC"
[ "$(rows_of "$J_DRAIN")" = "6" ] && [ "$(acs_of "$J_DRAIN")" = "6" ] && [ "$(ciacs_of "$J_DRAIN")" = "3" ] \
  && ok "G12-1 V7531-AC2 every indexed row emits past the planted cells — 6 of 6 per-issue records and 3 of 3 CIACs" \
  || bad "G12-1 V7531-AC2 indexed=$(rows_of "$J_DRAIN") emitted AC=$(acs_of "$J_DRAIN") CIAC=$(ciacs_of "$J_DRAIN") (expected 6/6/3): a planted cell drained its loop"
if g12_refused "$J_DRAIN" AC-3 "stdin-reader:grep" && g12_refused "$J_DRAIN" CIAC-2 "stdin-reader:grep" \
   && case "$(observed_of "$J_DRAIN" AC-3)" in *"a file named only in the prose is not read"*) true ;; *) false ;; esac; then
  ok "G12-2 V7531-AC2 each planted cell is a NAMED ERROR rendered as a refusal with its remedy — never a count over the records it swallowed, nor over the null device"
else
  bad "G12-2 V7531-AC2 AC-3 '$(verdict_of "$J_DRAIN" AC-3)' / '$(observed_of "$J_DRAIN" AC-3)' — CIAC-2 '$(verdict_of "$J_DRAIN" CIAC-2)' / '$(observed_of "$J_DRAIN" CIAC-2)'"
fi
G12_CTL=0
for g12id in AC-1 AC-2 AC-4 AC-5 AC-6 CIAC-1 CIAC-3; do
  if [ "$(verdict_of "$J_DRAIN" "$g12id")" = PASS ]; then G12_CTL=$((G12_CTL + 1)); fi
done
[ "$G12_CTL" -eq 7 ] && [ "$(strunc_of "$J_DRAIN")" = "0" ] && [ "$RC_DRAIN" -eq 3 ] \
  && ok "G12-3 V7531-AC2 CONTROLS — all 7 control rows PASS, no completeness record fires, and the named ERROR reaches exit 3" \
  || bad "G12-3 V7531-AC2 controls PASS=$G12_CTL of 7, stream-truncated=$(strunc_of "$J_DRAIN"), rc=$RC_DRAIN (expected 7/0/3)"

# --- G12-4..G12-6: every stdin-capable verb, and each refusal class (V7531-AC1). ---
vrp_run "$VERIFY" "$FIX_VERBS"; J_VERBS="$VRP_JSON"; RC_VERBS="$VRP_RC"
[ "$(acs_of "$J_VERBS")" = "15" ] && [ "$(ciacs_of "$J_VERBS")" = "7" ] \
  && ok "G12-4 V7531-AC1 every row after each planted reader emits, in both loops — 15 of 15 per-issue records and 7 of 7 CIACs" \
  || bad "G12-4 V7531-AC1 emitted AC=$(acs_of "$J_VERBS") CIAC=$(ciacs_of "$J_VERBS") (expected 15 and 7)"
G12_REF=0
for g12pair in "AC-2 stdin-reader:grep" "AC-4 stdin-reader:head" "AC-6 stdin-reader:wc" \
               "AC-10 stdin-reader:grep" "AC-12 device-operand:/dev/stdin" "AC-14 unmodelled-option:--not-an-option" \
               "CIAC-2 stdin-reader:grep" "CIAC-4 stdin-reader:head" "CIAC-6 stdin-reader:cat"; do
  g12id="${g12pair%% *}"; g12why="${g12pair#* }"
  if g12_refused "$J_VERBS" "$g12id" "$g12why"; then G12_REF=$((G12_REF + 1))
  else printf '       %s: %s / %s (wanted %s)\n' "$g12id" "$(verdict_of "$J_VERBS" "$g12id")" "$(observed_of "$J_VERBS" "$g12id")" "$g12why"; fi
done
[ "$G12_REF" -eq 9 ] \
  && ok "G12-5 V7531-AC1 all 9 planted readers are NAMED refusals — grep, head, wc, cat, the stdin operand, a device path and an unmodelled option, in both loops" \
  || bad "G12-5 V7531-AC1 only $G12_REF of 9 planted readers were refused with their reason"
# AC-8 plants `cat` with no argument at all. A bare verb names a tool in prose and is
# never the command (the executor's METHOD LIMBS rule), so the row names no command:
# a named SKIP, and nothing reads stdin. The detector's own zero-argument case stays
# pinned in G12-13, and cat's refusal in a dispatch loop in CIAC-6 above.
[ "$(verdict_of "$J_VERBS" AC-8)" = SKIP ] && [ "$(observed_of "$J_VERBS" AC-8)" = "no-executable-command-in-method" ] \
  && ok "G12-5b V7531-AC1 a bare cat is prose, not a stdin reader: AC-8 names no command (SKIP no-executable-command-in-method)" \
  || bad "G12-5b V7531-AC1 AC-8 '$(verdict_of "$J_VERBS" AC-8)' / '$(observed_of "$J_VERBS" AC-8)' (expected SKIP no-executable-command-in-method)"
G12_CTL=0
for g12id in AC-1 AC-3 AC-5 AC-7 AC-9 AC-11 AC-13 AC-15 CIAC-1 CIAC-3 CIAC-5 CIAC-7; do
  if [ "$(verdict_of "$J_VERBS" "$g12id")" = PASS ]; then G12_CTL=$((G12_CTL + 1)); fi
done
[ "$G12_CTL" -eq 12 ] && [ "$(strunc_of "$J_VERBS")" = "0" ] && [ "$RC_VERBS" -eq 3 ] \
  && ok "G12-6 V7531-AC1 CONTROLS — all 12 control rows PASS, no completeness record fires, exit 3" \
  || bad "G12-6 V7531-AC1 controls PASS=$G12_CTL of 12, stream-truncated=$(strunc_of "$J_VERBS"), rc=$RC_VERBS (expected 12/0/3)"

# --- G12-7: CONTROL — a command that RAN and failed keeps the matcher text. ---
# The refusal's own rendering must not leak onto a matcher that genuinely ran.
case "$(observed_of "$J_CNT" AC-5)" in
  "count-unreadable:matcher-exit-2 (the matcher produced no readable result; this is NOT a zero)")
    ok "G12-7 V7531-AC2 CONTROL — a matcher that ran and exited 2 keeps the matcher-outcome text; only a command that never ran reads as a refusal" ;;
  *) bad "G12-7 V7531-AC2 the matcher-outcome text changed for a command that ran: '$(observed_of "$J_CNT" AC-5)'" ;;
esac

# --- G12-8..G12-10: the CHILD route (V7531-AC1). ---
# A deploy --check child that READS ITS STDIN, ahead of three rows. Before the
# fix it drained the loop and the run still exited 0: a silent green.
G12_STUB="$(mktemp -d -t verify-plan-7531-stub.XXXXXX)"
mkdir -p "$G12_STUB/core/deploy" "$G12_STUB/release/tools" "$G12_STUB/plan"
cp "$VERIFY" "$G12_STUB/release/tools/"
G12_RAN="$G12_STUB/deploy-child-ran"
printf '#!/usr/bin/env bash\ncat >/dev/null\n: > "%s"\nexit 0\n' "$G12_RAN" > "$G12_STUB/core/deploy/deploy.sh"
chmod +x "$G12_STUB/core/deploy/deploy.sh"
# The sync row names its invocation IN BACKTICKS. That keeps its declared route
# to the deploy-check oracle under the keyword-precedence carve-out, so the row
# still spawns the child; written in prose, a later routing change would leave
# this arm, and the mutation paired with it, vacuous.
cat > "$G12_STUB/plan/p.md" <<'EOF'
# stub plan — a stdin-reading deploy child ahead of three rows
## Verification Plan
**#602 — the child route**
| AC | Predicate class | Verification method | Expected result |
|---|---|---|---|
| AC-1 | sync | source-to-deployed via `deploy.sh --check` | in-sync |
| AC-2 | file-path+state | `test -f release/tools/verify-release-plan.sh` | control |
| AC-3 | file-path+state | `test -f release/tools/verify-release-plan.sh` | control |
| AC-4 | file-path+state | `test -f release/tools/verify-release-plan.sh` | control |
EOF
# g12_child <tool> [<format>] — run a tool on the child-route plan inside the stub
# root; sets VRP_JSON / VRP_RC in the CURRENT shell, for the reason vrp_run does.
g12_child() {
  rm -f "$G12_RAN"
  set +e
  VRP_JSON="$("$1" --no-color --format="${2:-json}" --root "$G12_STUB" "$G12_STUB/plan/p.md" 2>/dev/null)"
  VRP_RC=$?
  set -e
}
g12_child "$G12_STUB/release/tools/verify-release-plan.sh"; J_CHILD="$VRP_JSON"; RC_CHILD="$VRP_RC"
[ -f "$G12_RAN" ] && [ "$(family_of "$J_CHILD" AC-1)" = "sync" ] \
  && ok "G12-8 V7531-AC1 CHILD-ROUTE SENSITIVITY — the backticked sync row reached the deploy-check oracle and its stdin-reading child RAN" \
  || bad "G12-8 V7531-AC1 the deploy child never ran (AC-1 family '$(family_of "$J_CHILD" AC-1)'); G12-9 would be vacuous"
[ "$(acs_of "$J_CHILD")" = "4" ] && [ "$(strunc_of "$J_CHILD")" = "0" ] && [ "$RC_CHILD" -eq 0 ] \
  && ok "G12-9 V7531-AC1 a stdin-reading child OUTSIDE the verb route cannot drain the loop — 4 of 4 rows, clean exit 0" \
  || bad "G12-9 V7531-AC1 child route emitted AC=$(acs_of "$J_CHILD") stream-truncated=$(strunc_of "$J_CHILD") rc=$RC_CHILD (expected 4/0/0)"
grep -q -F '"stream_state": "fetched"' <<<"$J_CHILD" \
  && ok "G12-10 V7531-AC1 a complete stream says so — the JSON roll-up reports stream_state fetched" \
  || bad "G12-10 V7531-AC1 the JSON roll-up does not report stream_state fetched on a complete stream"

# --- G12-11/G12-12: REACHABILITY, measured on the bash running this suite (V7531-AC1). ---
# The FD-0 rule relies on bash keeping its saved copy of fd 0 close-on-exec while
# the loop body is redirected. That is a property of the bash, not of this file,
# so it is MEASURED here — on CI, on the runner's bash — rather than assumed per
# version. An exec'd child lists its own descriptors inside the executor's loop
# form and outside it; a descriptor the loop adds is a copy the child could read.
G12_LOOPS="$(grep -c -F '} </dev/null; done <<< "$per_issue_records"' "$VERIFY" || true)"
G12_LOOPS="$G12_LOOPS/$(grep -c -F '} </dev/null; done <<< "$ciac_records"' "$VERIFY" || true)"
[ "$G12_LOOPS" = "1/1" ] \
  && ok "G12-11 V7531-AC1 both dispatch loops carry the FD-0 form the arm below measures" \
  || bad "G12-11 V7531-AC1 the dispatch loops do not carry the FD-0 form (per-issue/CIAC = $G12_LOOPS, expected 1/1)"
g12_fds() { ls /dev/fd 2>/dev/null | tr '\n' ' '; }
g12_extra() {   # <baseline set> <observed set> -> descriptors observed but not in the baseline
  local base=" $1 " fd out=""
  for fd in $2; do case "$base" in *" $fd "*) : ;; *) out="$out $fd" ;; esac; done
  printf '%s' "$out"
}
G12_MK="R$$K"   # built at run time, so this file's own text can never match it
G12_RECS="$(printf '%s-1\n%s-2\n%s-3\n%s-4' "$G12_MK" "$G12_MK" "$G12_MK" "$G12_MK")"
G12_BASE="$(g12_fds)"
# SUBJECT — the executor's loop form.
G12_N=0; G12_SEEN=""
while IFS= read -r _g12rec; do {
  G12_N=$((G12_N + 1))
  if [ -z "$G12_SEEN" ]; then G12_SEEN="$(g12_fds)"; fi
} </dev/null; done <<< "$G12_RECS"
G12_XTRA="$(g12_extra "$G12_BASE" "$G12_SEEN")"
# SENSITIVITY — the same loop with one explicitly INHERITED copy of the stream.
G12_SXTRA=""; G12_SREACH=0
while IFS= read -r _g12rec; do {
  if [ -z "$G12_SXTRA" ]; then
    G12_SXTRA="$(g12_extra "$G12_BASE" "$(g12_fds)")"
    for g12fd in $G12_SXTRA; do
      g12hits="$(cat "/dev/fd/$g12fd" 2>/dev/null | grep -c "$G12_MK" || true)"
      G12_SREACH=$((G12_SREACH + ${g12hits:-0}))
    done
  fi
} 9<&0 </dev/null; done <<< "$G12_RECS"
if [ -z "$G12_XTRA" ] && [ "$G12_N" -eq 4 ]; then
  ok "G12-12 V7531-AC1 REACHABILITY (bash $BASH_VERSION) — an exec'd child inside the FD-0 loop form sees only its baseline descriptors [$G12_BASE], and the loop read 4 of 4"
else
  bad "G12-12 V7531-AC1 REACHABILITY (bash $BASH_VERSION) — the child sees extra descriptor(s) [$G12_XTRA] and the loop read $G12_N of 4: this bash leaves an inheritable copy of the stream"
fi
if [ -n "$G12_SXTRA" ] && [ "$G12_SREACH" -ge 1 ]; then
  ok "G12-12b V7531-AC1 REACHABILITY SENSITIVITY — the same probe sees an inherited copy [$G12_SXTRA] and reads $G12_SREACH record(s) through it, so an empty result above is a real absence"
else
  bad "G12-12b V7531-AC1 the probe did not detect a deliberately inherited copy (extra [$G12_SXTRA], reach $G12_SREACH); G12-12 is a broken probe"
fi

# --- G12-13..G12-15: the detector, unit by unit (V7531-AC1 / V7531-AC2). ---
# THE MODEL IS CLOSED, so both directions are asserted: every must-flag command is
# refused with its reason, and no must-pass command is refused. A detector that
# refused everything would satisfy the first table alone.
G12_MUST_FLAG="$(cat <<'EOF'
stdin-reader:grep %% grep -c -F "AC-"
stdin-reader:grep %% grep -m 1 x
stdin-reader:grep %% grep -c -m1 x
stdin-reader:grep %% grep -ec
stdin-reader:grep %% grep -c -e x
stdin-reader:grep %% grep -c -f patterns.txt
stdin-reader:grep %% grep -c -f - release/tools/verify-release-plan.sh
stdin-reader:grep %% grep -c x -
stdin-reader:grep %% grep -c -- x
stdin-reader:grep %% grep -c --regexp x
stdin-reader:grep %% grep -c --regexp=x
stdin-reader:grep %% grep -c --max-count 1 x
stdin-reader:grep %% grep -c --file=- release/tools/verify-release-plan.sh
stdin-reader:grep %% grep -c --exclude-from=- x release
stdin-reader:grep %% grep -c -A 2 x
stdin-reader:grep %% grep -c --include=*.md x
stdin-reader:grep %% grep -c --label L x
stdin-reader:head %% head -n 1
stdin-reader:head %% head -5
stdin-reader:head %% head
stdin-reader:wc %% wc -l
stdin-reader:wc %% wc
stdin-reader:cat %% cat
stdin-reader:cat %% cat -u
stdin-reader:cat %% cat -
device-operand:/dev/stdin %% grep -c x /dev/stdin
device-operand:/dev/fd/0 %% grep -c x /dev/fd/0
device-operand:/dev/fd/3 %% cat /dev/fd/3
device-operand://dev/stdin %% cat //dev/stdin
device-operand:/dev//stdin %% cat /dev//stdin
device-operand:/proc/self/fd/0 %% wc -l /proc/self/fd/0
device-operand:/dev/zero %% head -n 1 /dev/zero
device-operand:/dev/stdin %% grep -c -f /dev/stdin release/tools/verify-release-plan.sh
device-operand:/dev/fd/0 %% grep -c --file=/dev/fd/0 release/tools/verify-release-plan.sh
device-operand:/dev/stdin %% grep -c --exclude-from /dev/stdin x release
unmodelled-option:--not-an-option %% grep -c --not-an-option x release/tools/verify-release-plan.sh
unmodelled-option:-K %% grep -c -K x release/tools/verify-release-plan.sh
unmodelled-option:-K %% grep -cK x release/tools/verify-release-plan.sh
unmodelled-option:--context %% grep -c --context 1 x release/tools/verify-release-plan.sh
unmodelled-option:-q %% head -q release/tools/verify-release-plan.sh
unmodelled-option:-A %% cat -A release/tools/verify-release-plan.sh
unmodelled-option:--lines %% wc --lines release/tools/verify-release-plan.sh
unmodelled-option:--bytes %% head --bytes 5 release/tools/verify-release-plan.sh
EOF
)"
G12_MUST_PASS="$(cat <<'EOF'
grep -c -F "AC-" release/tools/verify-release-plan.sh
grep -m 1 x release/tools/verify-release-plan.sh
grep -c -e x release/tools/verify-release-plan.sh
grep -c -e x -e y release/tools/verify-release-plan.sh
grep -c -f patterns.txt release/tools/verify-release-plan.sh
grep -r -c x
grep -rc x
grep -R -c x
grep -c -d recurse x
grep -c -drecurse x
grep -c --directories=recurse x
grep -c --directories recurse x
grep -c --recursive x
grep
grep -c
grep -c -e
grep -c -- -x release/tools/verify-release-plan.sh
grep -c --include=*.md -r x release
grep -c --exclude-dir=ADRs -r x release
grep --count x release/tools/verify-release-plan.sh
grep -c --context=1 x release/tools/verify-release-plan.sh
grep -c --color x release/tools/verify-release-plan.sh
grep -c --color=never x release/tools/verify-release-plan.sh
grep -c -5 x release/tools/verify-release-plan.sh
grep -c -A 2 x release/tools/verify-release-plan.sh
grep -c -B2 x release/tools/verify-release-plan.sh
grep -c -i -w -v x release/tools/verify-release-plan.sh
grep -c x release/tools/verify-release-plan.sh release/tools/claim-version.sh
grep -c x dev/stdin
grep -c x release/dev-notes.md
grep -n "Author-association trust boundary" release/governance/release-process.md
grep -rn "no review comments arrive" --include="*.md" --exclude-dir=ADRs --exclude-dir=releases core/ release/
head -n 1 release/tools/verify-release-plan.sh
head -n1 release/tools/verify-release-plan.sh
head -5 release/tools/verify-release-plan.sh
head -c 10 release/tools/verify-release-plan.sh
wc -l release/tools/verify-release-plan.sh
wc -L release/tools/verify-release-plan.sh
cat release/tools/verify-release-plan.sh
cat -n release/tools/verify-release-plan.sh
test -f /dev/null
test -f release/tools/verify-release-plan.sh
ls /dev/fd
ls release/ADRs/ADR-076-*
EOF
)"
if [ "$G12_DET" -eq 1 ]; then
  G12_FN=0; G12_FMISS=0
  while IFS= read -r g12line; do
    [ -n "$g12line" ] || continue
    g12why="${g12line%% %% *}"; g12cmd="${g12line#* %% }"
    G12_FN=$((G12_FN + 1))
    if g12got="$(reads_stdin_cmd "$g12cmd")" && [ "$g12got" = "$g12why" ]; then :; else
      G12_FMISS=$((G12_FMISS + 1)); printf '       must-flag MISS: [%s] got [%s] want [%s]\n' "$g12cmd" "${g12got:-}" "$g12why"
    fi
  done <<< "$G12_MUST_FLAG"
  [ "$G12_FMISS" -eq 0 ] && [ "$G12_FN" -eq 43 ] \
    && ok "G12-13 V7531-AC1 UNIT — all $G12_FN must-flag commands are refused, each with its reason (stdin-reader / device-operand / unmodelled-option)" \
    || bad "G12-13 V7531-AC1 UNIT — $G12_FMISS of $G12_FN must-flag commands were missed or misnamed (expected 0 of 43)"
  G12_PN=0; G12_PFP=0
  while IFS= read -r g12cmd; do
    [ -n "$g12cmd" ] || continue
    G12_PN=$((G12_PN + 1))
    if g12got="$(reads_stdin_cmd "$g12cmd")"; then
      G12_PFP=$((G12_PFP + 1)); printf '       must-pass FALSE REFUSAL: [%s] -> [%s]\n' "$g12cmd" "$g12got"
    fi
  done <<< "$G12_MUST_PASS"
  [ "$G12_PFP" -eq 0 ] && [ "$G12_PN" -eq 44 ] \
    && ok "G12-14 V7531-AC1 UNIT SPECIFICITY — none of the $G12_PN must-pass commands is refused (a detector that refused everything fails here)" \
    || bad "G12-14 V7531-AC1 UNIT — $G12_PFP of $G12_PN must-pass commands were refused (expected 0 of 44)"
  [ "$(count_from_output 'grep -c -F "AC-"' '' 4 | cut -f2)" = "stdin-reader:grep" ] \
    && ok "G12-15 V7531-AC2 the single exit-status reader names status 4 as the refusal it is (stdin-reader:grep), never as matcher-exit-4" \
    || bad "G12-15 V7531-AC2 count_from_output reads status 4 as '$(count_from_output 'grep -c -F "AC-"' '' 4 | cut -f2)'"
else
  bad "G12-13 V7531-AC1 UNIT — reads_stdin_cmd is undefined; the must-flag table cannot run"
  bad "G12-14 V7531-AC1 UNIT SPECIFICITY — reads_stdin_cmd is undefined; the must-pass table cannot run"
  bad "G12-15 V7531-AC2 count_from_output's status-4 reading cannot be graded without the detector"
fi

# --- G12-R: NON-SYNTHETIC replay (V7531-AC2), graded PER CRITERION. ---
# v3.65.1 is a live plan whose AC-3, AC-5 and AC-9 each name a grep with no file;
# the first of them used to take every later row with it. The arm names those
# three criteria instead of counting refusals, so a later change to how a row's
# other limbs are graded cannot move it.
REAL7531="release/releases/plans/v3.65.1_RELEASE_PLAN.md"
if [ ! -f "$REPO_ROOT/$REAL7531" ]; then
  bad "G12-R PRECONDITION — replay target absent: $REAL7531 (relocated or renamed? the arms below cannot grade)"
else
  # DENOMINATOR FIRST: a replay of a plan that no longer carries the shape is vacuous.
  G12R_SHAPE="$(grep -c -F '`grep -n "unrequested"`' "$REPO_ROOT/$REAL7531" || true)"
  if [ "${G12R_SHAPE:-0}" -lt 1 ]; then
    bad "G12-R VACUOUS — the replay target no longer carries its operand-less grep; this arm asserts nothing"
  else
    vrp_run "$VERIFY" "$REAL7531"; J_R7531="$VRP_JSON"
    printf '       replay: %s indexed=%s emitted=%s stream-truncated=%s\n' \
      "$REAL7531" "$(rows_of "$J_R7531")" "$(acs_of "$J_R7531")" "$(strunc_of "$J_R7531")"
    [ "$(rows_of "$J_R7531")" = "11" ] && [ "$(acs_of "$J_R7531")" = "11" ] && [ "$(strunc_of "$J_R7531")" = "0" ] \
      && ok "G12-R V7531-AC2 NON-SYNTHETIC — every indexed row of a live plan emits (11 of 11), with no completeness record" \
      || bad "G12-R V7531-AC2 v3.65.1 indexed=$(rows_of "$J_R7531") emitted=$(acs_of "$J_R7531") stream-truncated=$(strunc_of "$J_R7531") (expected 11/11/0)"
    for g12id in AC-3 AC-5 AC-9; do
      if g12_refused "$J_R7531" "$g12id" "stdin-reader:grep"; then
        ok "G12-R V7531-AC2 v3.65.1 $g12id — its operand-less grep is a NAMED refusal (stdin-reader:grep)"
      else
        bad "G12-R V7531-AC2 v3.65.1 $g12id '$(verdict_of "$J_R7531" "$g12id")' / '$(observed_of "$J_R7531" "$g12id")' (expected ERROR stdin-reader:grep)"
      fi
    done
  fi
fi

# ===========================================================================
# G12-M — SEEDED FAILURES. Each reverts one FD-0 guard and names the answer its
# paired arm must move to; each first proves the mutation took.
# ===========================================================================
MUTD5="$(mktemp -d -t verify-plan-7531-mut.XXXXXX)"
m7531() {
  local name="$1"; shift
  local dst="$MUTD5/$name.sh" e
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  if cmp -s "$VERIFY" "$dst"; then
    bad "$name — MUTATION DID NOT TAKE (mutant is byte-identical); the paired arm would pass vacuously"
  else
    ok "$name — mutation applied (mutant bytes differ from the shipped tool)"
  fi
}
G12_UNREDIRECT_PI='s/\} <\/dev\/null; done <<< "\$per_issue_records"/}; done <<< "$per_issue_records"/'
G12_UNREDIRECT_CI='s/\} <\/dev\/null; done <<< "\$ciac_records"/}; done <<< "$ciac_records"/'
G12_UNREFUSE='s/if reads_stdin_cmd "\$cmd" >\/dev\/null; then return 4; fi/if false; then return 4; fi/'

# M1 — the per-issue body redirect removed: the child route drains again, and the
# TRIPWIRE must name it — a STREAM ERROR, a DEGRADED roll-up, exit 1 (not 3).
m7531 g12-m1-per-issue-body-unredirected "$G12_UNREDIRECT_PI"
g12_child "$MUT_PATH"; JM1="$VRP_JSON"; RCM1="$VRP_RC"
case "$(observed_of "$JM1" STREAM)" in *"read 1 of 4 parsed per-issue records"*) G12M1_OBS=1 ;; *) G12M1_OBS=0 ;; esac
[ "$(acs_of "$JM1")" = "1" ] && [ "$(field_by_id "$JM1" STREAM verdict)" = "ERROR" ] && [ "$G12M1_OBS" -eq 1 ] && [ "$RCM1" -eq 1 ] \
  && ok "G12-M1 V7531-AC1 mutation detected — without the body redirect the child drains the loop (1 of 4) and the tripwire names it: a STREAM ERROR reading 'read 1 of 4', exit 1 (internal) rather than a silent green" \
  || bad "G12-M1 V7531-AC1 emitted AC=$(acs_of "$JM1") STREAM '$(field_by_id "$JM1" STREAM verdict)' / '$(observed_of "$JM1" STREAM)' rc=$RCM1 (expected 1 / ERROR 'read 1 of 4' / 1)"
grep -q -F '"stream_state": "truncated"' <<<"$JM1" \
  && ok "G12-M1b V7531-AC1 the drained run's JSON roll-up reports stream_state truncated" \
  || bad "G12-M1b V7531-AC1 the drained run's JSON roll-up does not report stream_state truncated"
g12_child "$MUT_PATH" md; MDM1="$VRP_JSON"
grep -q -F '**DEGRADED:** read 1 of 4 parsed per-issue records' <<<"$MDM1" \
  && ok "G12-M1c V7531-AC1 the md roll-up carries the DEGRADED marker and 'read 1 of 4' — a partial measurement is annotated, never presented as a clean count" \
  || bad "G12-M1c V7531-AC1 the md roll-up does not carry the DEGRADED marker: '$(grep -F 'Verdict roll-up' <<<"$MDM1" || true)'"

# M2 — the refusal removed, the redirects kept: isolation alone holds (6 of 6),
# but the planted cell PASSes on the null device. That grade-on-nothing false PASS
# is what the refusal exists to close.
m7531 g12-m2-refusal-removed "$G12_UNREFUSE"
vrp_run "$MUT_PATH" "$FIX_DRAIN"; JM2="$VRP_JSON"
if mutant_ran "G12-M2"; then
  [ "$(acs_of "$JM2")" = "6" ] && [ "$(verdict_of "$JM2" AC-3)" = "PASS" ] && [ "$(observed_of "$JM2" AC-3)" = "count=0 (== 0)" ] \
    && ok "G12-M2 V7531-AC2 mutation detected — without the refusal every row still emits (6 of 6) but the planted cell PASSes 'count=0 (== 0)' on the null device" \
    || bad "G12-M2 V7531-AC2 emitted AC=$(acs_of "$JM2"), AC-3 '$(verdict_of "$JM2" AC-3)' / '$(observed_of "$JM2" AC-3)' (expected 6 and PASS 'count=0 (== 0)')"
fi

# M3 — the refusal AND both body redirects removed: the pre-fix shape. The
# tripwire is then the only guard left, and it must fire on BOTH loops.
m7531 g12-m3-refusal-and-both-redirects-removed "$G12_UNREFUSE" "$G12_UNREDIRECT_PI" "$G12_UNREDIRECT_CI"
vrp_run "$MUT_PATH" "$FIX_DRAIN"; JM3="$VRP_JSON"; RCM3="$VRP_RC"
if mutant_ran "G12-M3"; then
  [ "$(acs_of "$JM3")" = "3" ] && [ "$(ciacs_of "$JM3")" = "2" ] && [ "$(strunc_of "$JM3")" = "2" ] && [ "$RCM3" -eq 1 ] \
    && ok "G12-M3 V7531-AC2 mutation detected — in the pre-fix shape both loops lose rows again (3 of 6, 2 of 3), and the tripwire names both losses and exits 1" \
    || bad "G12-M3 V7531-AC2 emitted AC=$(acs_of "$JM3") CIAC=$(ciacs_of "$JM3") stream-truncated=$(strunc_of "$JM3") rc=$RCM3 (expected 3/2/2/1)"
fi

# M4 — the refusal's own rendering removed: the planted cell falls back to the
# matcher-outcome text, which asserts that a matcher ran. G12-2 must flip.
m7531 g12-m4-refusal-rendered-as-matcher-outcome 's/^    stdin-reader:\*\)$/    stdin-reader-unrendered:*)/'
vrp_run "$MUT_PATH" "$FIX_DRAIN"; JM4="$VRP_JSON"
if mutant_ran "G12-M4"; then
  case "$(observed_of "$JM4" AC-3)" in
    "count-unreadable:stdin-reader:grep (the matcher produced no readable result"*)
      ok "G12-M4 V7531-AC2 mutation detected — without its own rendering the refusal reads as a matcher that ran and failed, and G12-2 flips" ;;
    *) bad "G12-M4 V7531-AC2 AC-3 observed '$(observed_of "$JM4" AC-3)' under the mutant; G12-2 observes nothing" ;;
  esac
fi

# M5 — the device rule removed: a method naming /dev/stdin runs, reads the null
# device and PASSes — the same false PASS, reached through a path rather than an
# absent operand.
m7531 g12-m5-device-rule-removed 's@case "\$p" in /dev\|/dev/\*\|/proc\|/proc/\*\)@case "$p" in /no-such-device-root/*)@'
vrp_run "$MUT_PATH" "$FIX_VERBS"; JM5="$VRP_JSON"
if mutant_ran "G12-M5"; then
  [ "$(verdict_of "$JM5" AC-12)" = "PASS" ] && [ "$(observed_of "$JM5" AC-12)" = "count=0 (== 0)" ] \
    && ok "G12-M5 V7531-AC1 mutation detected — without the device rule a method reading /dev/stdin PASSes 'count=0 (== 0)' on the null device" \
    || bad "G12-M5 V7531-AC1 AC-12 '$(verdict_of "$JM5" AC-12)' / '$(observed_of "$JM5" AC-12)' under the mutant (expected PASS 'count=0 (== 0)')"
fi

rm -rf "$MUTD5" "$G12_STUB"

# ===========================================================================
# G13 — NON-RETROACTIVITY (V6236-AC4): a row this executor declines by design
#       never joins the exit-failing set.
#
# Declining is not failing. A refused tool, an identifier in the command
# position, a method with no runnable command and a declared deferral each say
# that this executor is not the runner for the row, and every historical plan
# that declined that way exits 0. A later change that renames or re-classes a
# decline (a "cannot run here" verdict, say) must keep it outside main()'s
# exit-failing set, or it turns those plans' exit 0 into 3: a fix that turns
# every prior release's QC3.5 red is worse than the gap it closes. The fixture
# carries one row per historical SKIP shape; the replay grades a live plan whose
# five CIACs all decline. Both read PER ROW that no decline is FAIL or ERROR —
# never "= SKIP", so a later verdict that stays non-failing keeps them green.
# Each seeded failure is proved to apply at exactly the sites it names, then
# must move its arm to a named answer.
# ===========================================================================
echo
echo "G13 — non-retroactivity: a declined row never fails the plan (V6236-AC4)"

FIX_HIST="release/tools/tests/fixtures/verify-plan-historical-skips.md"
G13_AC="AC-1 AC-2 AC-3 AC-4 AC-5"
G13_CIAC="CIAC-1 CIAC-2 CIAC-3 CIAC-4 CIAC-5"

# g13_records <json> — every emitted record (each carries exactly one verdict field).
# covs_of <json>     — the always-on families' coverage records.
g13_records() { grep -c '"verdict":"' <<<"$1" || true; }
covs_of()     { grep -c '"id":"[A-Z]*-COVERAGE"' <<<"$1" || true; }

# g13_verdict / g13_observed <json> <id> — one field of one record, read from the
# record's own LINE. verdict_of and observed_of isolate a record with `[^{}]*`, so
# a record whose text carries a brace is invisible to them and reads as absent:
# v4.43's CIAC-3 method quotes a set in braces. The JSON presenter writes one record
# per line and escapes every quote inside a field, so the record's line and each
# unescaped `"<field>":"` delimiter are unambiguous. A duplicated id yields its
# first record.
g13_verdict() {
  local line v
  line="$(grep -F "\"id\":\"$2\"" <<<"$1" || true)"
  v="$(sed -n 's/.*"verdict":"\([A-Z]*\)".*/\1/p' <<<"$line")"
  printf '%s' "${v%%$'\n'*}"
}
g13_observed() {
  local line v
  line="$(grep -F "\"id\":\"$2\"" <<<"$1" || true)"
  v="$(sed -n 's/.*"observed":"\([^"]*\)".*/\1/p' <<<"$line")"
  printf '%s' "${v%%$'\n'*}"
}

# g13_failing <json> <id>... — prints " id=verdict" for each named row that is
# ABSENT or reads FAIL or ERROR, and nothing when every one is present and
# non-failing. An absent row counts: a row that vanished did not stay clean.
g13_failing() {
  local json="$1" id v out=""
  shift
  for id in "$@"; do
    v="$(g13_verdict "$json" "$id")"
    case "$v" in ''|FAIL|ERROR) out="$out $id=${v:-absent}" ;; esac
  done
  printf '%s' "$out"
}

# --- G13-0: DENOMINATOR FIRST — the fixture still declares every declined row. ---
G13_ROWS="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_HIST" || true)"
G13_ENTRIES="$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_HIST" || true)"
[ "${G13_ROWS:-0}" -eq 5 ] && [ "${G13_ENTRIES:-0}" -eq 5 ] \
  && ok "G13-0 V6236-AC4 the fixture still declares its 5 declined per-issue rows and 5 declined CIACs (without them every arm below is vacuous)" \
  || bad "G13-0 V6236-AC4 the fixture declares ${G13_ROWS:-0} per-issue rows and ${G13_ENTRIES:-0} CIACs (expected 5 and 5); the arms below would grade nothing"

# --- G13-1..G13-3: the fixture on the shipped tool (V6236-AC4). ---
vrp_run "$VERIFY" "$FIX_HIST"; J_HIST="$VRP_JSON"; RC_HIST="$VRP_RC"
printf '       g13 historical-skips: records=%s (AC %s, CIAC %s, coverage %s) PASS=%s FAIL=%s ERROR=%s SKIP=%s rc=%s\n' \
  "$(g13_records "$J_HIST")" "$(acs_of "$J_HIST")" "$(ciacs_of "$J_HIST")" "$(covs_of "$J_HIST")" \
  "$(count_verdict "$J_HIST" PASS)" "$(count_verdict "$J_HIST" FAIL)" "$(count_verdict "$J_HIST" ERROR)" \
  "$(count_verdict "$J_HIST" SKIP)" "$RC_HIST"
[ "$(g13_records "$J_HIST")" = "12" ] && [ "$(acs_of "$J_HIST")" = "5" ] && [ "$(ciacs_of "$J_HIST")" = "5" ] && [ "$(covs_of "$J_HIST")" = "2" ] \
  && ok "G13-1 V6236-AC4 the fixture yields 12 records — 5 per-issue, 5 CIAC and the 2 always-on coverage records" \
  || bad "G13-1 V6236-AC4 records=$(g13_records "$J_HIST") (AC $(acs_of "$J_HIST"), CIAC $(ciacs_of "$J_HIST"), coverage $(covs_of "$J_HIST")); expected 12 (5, 5, 2)"
G13_BAD="$(g13_failing "$J_HIST" $G13_AC $G13_CIAC)"
[ -z "$G13_BAD" ] && [ "$(count_verdict "$J_HIST" FAIL)" = "0" ] && [ "$(count_verdict "$J_HIST" ERROR)" = "0" ] \
  && ok "G13-2 V6236-AC4 no declined row reads FAIL or ERROR — AC-1..AC-5 and CIAC-1..CIAC-5 each present and non-failing, and the record set carries 0 FAIL and 0 ERROR" \
  || bad "G13-2 V6236-AC4 rows absent or failing:${G13_BAD:- none}; FAIL=$(count_verdict "$J_HIST" FAIL) ERROR=$(count_verdict "$J_HIST" ERROR) (expected 0 and 0)"
[ "$RC_HIST" -eq 0 ] \
  && ok "G13-3 V6236-AC4 a plan whose every row declines by design exits 0 — a decline stays outside the exit-failing set" \
  || bad "G13-3 V6236-AC4 a plan whose every row declines exits $RC_HIST (expected 0): a decline reached the exit-failing set"

# --- G13-R: NON-SYNTHETIC replay (V6236-AC4), graded PER ROW, never by exit code. ---
# v4.43's five CIACs are the ones #6236 was filed from: three name a tool the
# executor refuses and two carry no runnable command. The arm reads each row and
# not the exit, because the plan's always-on families read the environment (the
# delivery family cannot resolve a diff outside a repository), so the plan's exit
# says nothing about its declines.
REAL6236="release/releases/plans/v4/v4.43_RELEASE_PLAN.md"
if [ ! -f "$REPO_ROOT/$REAL6236" ]; then
  bad "G13-R V6236-AC4 PRECONDITION — replay target absent: $REAL6236 (relocated or renamed? the arm cannot grade)"
else
  # DENOMINATOR FIRST: a replay of a plan that no longer declares its CIACs is vacuous.
  G13R_ENTRIES="$(grep -c -F '**CIAC-' "$REPO_ROOT/$REAL6236" || true)"
  if [ "${G13R_ENTRIES:-0}" -lt 5 ]; then
    bad "G13-R V6236-AC4 VACUOUS — the replay target declares ${G13R_ENTRIES:-0} bold CIAC entries (expected 5); this arm asserts nothing"
  else
    vrp_run "$VERIFY" "$REAL6236"; J_R6236="$VRP_JSON"
    printf '       g13 replay: %s CIAC-1..CIAC-5 = %s %s %s %s %s (rc %s, not graded)\n' "$REAL6236" \
      "$(g13_verdict "$J_R6236" CIAC-1)" "$(g13_verdict "$J_R6236" CIAC-2)" "$(g13_verdict "$J_R6236" CIAC-3)" \
      "$(g13_verdict "$J_R6236" CIAC-4)" "$(g13_verdict "$J_R6236" CIAC-5)" "$VRP_RC"
    for g13id in $G13_CIAC; do
      if [ -z "$(g13_failing "$J_R6236" "$g13id")" ]; then
        ok "G13-R V6236-AC4 NON-SYNTHETIC — v4.43 $g13id emits and declines without failing ($(g13_verdict "$J_R6236" "$g13id"))"
      else
        bad "G13-R V6236-AC4 v4.43 $g13id '$(g13_verdict "$J_R6236" "$g13id")' / '$(g13_observed "$J_R6236" "$g13id")' (expected present and neither FAIL nor ERROR)"
      fi
    done
  fi
fi

# ===========================================================================
# G13-M — SEEDED FAILURES. Each is proved to apply at EXACTLY the sites it names:
# a sed that matches nothing leaves a byte-identical copy and a vacuous green, and
# one that matches more than intended changes something else as well. Each must
# then move its arm to a named answer.
# ===========================================================================
MUTD6="$(mktemp -d -t verify-plan-6236-mut.XXXXXX)"
# m6236 <label> <stem> <sites> <sed-expr> — publish the mutant in MUT_PATH, as the
# earlier groups' helpers do, and count the lines it changed. A substitution never
# adds or removes a line, so a line-by-line comparison counts its sites.
m6236() {
  local label="$1" stem="$2" want="$3" e="$4" dst n
  dst="$MUTD6/$stem.sh"
  cp "$VERIFY" "$dst"
  sed -i.bak -E "$e" "$dst"
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    bad "$label — mutation applied at $n site(s), expected exactly $want; the paired arm would grade the wrong change"
  fi
}

# M1 — a decline joins the failing set. main()'s exit predicate names only FAIL
# and ERROR; adding SKIP is the change V6236-AC4 exists to stop, and the fixture,
# every row of which declines, must then exit 3 on the same non-failing records.
m6236 "G13-M1 V6236-AC4" g13-m1-decline-joins-failing-set 1 \
  's/\$6=="FAIL"\|\|\$6=="ERROR"\{found=1\}/$6=="FAIL"\|\|$6=="ERROR"\|\|$6=="SKIP"{found=1}/'
vrp_run "$MUT_PATH" "$FIX_HIST"; JM6236_1="$VRP_JSON"; RCM6236_1="$VRP_RC"
if mutant_ran "G13-M1 V6236-AC4"; then
  [ "$RCM6236_1" -eq 3 ] && [ "$(g13_records "$JM6236_1")" = "12" ] && [ -z "$(g13_failing "$JM6236_1" $G13_AC $G13_CIAC)" ] \
    && ok "G13-M1 V6236-AC4 mutation detected — with a decline in the exit-failing set the same 12 non-failing records exit 3, so G13-3 flips" \
    || bad "G13-M1 V6236-AC4 rc=$RCM6236_1 records=$(g13_records "$JM6236_1") failing rows:$(g13_failing "$JM6236_1" $G13_AC $G13_CIAC) (expected 3, 12 and none)"
fi

# M2 — the verb check disabled in both handlers. The refused-tool rows then reach
# eval_free_run, which runs nothing for a verb outside its set (`*) return 3`), so
# each reads ERROR as a matcher that could not run and the plan exits 3: a decline
# turned into a failure by a change to how the row is graded, not to the exit rule.
# AC-2's backticked `PORTFOLIO.md` is an identifier, which the command-shape test
# never reads as a command: the row is a method with no command and never reaches
# the verb check, so the refused-tool rows are AC-1, CIAC-1 and CIAC-2.
m6236 "G13-M2 V6236-AC4" g13-m2-verb-check-disabled 2 \
  's/  if ! is_runnable_verb "\$verb"; then/  if false; then/'
vrp_run "$MUT_PATH" "$FIX_HIST"; JM6236_2="$VRP_JSON"; RCM6236_2="$VRP_RC"
if mutant_ran "G13-M2 V6236-AC4"; then
  G13M2_HIT=0
  for g13id in AC-1 CIAC-1 CIAC-2; do
    case "$(g13_verdict "$JM6236_2" "$g13id")/$(g13_observed "$JM6236_2" "$g13id")" in
      "ERROR/count-unreadable:matcher-exit-3 (the matcher produced no readable result"*) G13M2_HIT=$((G13M2_HIT + 1)) ;;
      *) printf '       g13 %s: %s / %s\n' "$g13id" "$(g13_verdict "$JM6236_2" "$g13id")" "$(g13_observed "$JM6236_2" "$g13id")" ;;
    esac
  done
  G13M2_REST="$(g13_failing "$JM6236_2" AC-2 AC-3 AC-4 AC-5 CIAC-3 CIAC-4 CIAC-5)"
  [ "$G13M2_HIT" -eq 3 ] && [ -z "$G13M2_REST" ] && [ "$(count_verdict "$JM6236_2" ERROR)" = "3" ] && [ "$RCM6236_2" -eq 3 ] \
    && ok "G13-M2 V6236-AC4 mutation detected — with the verb check disabled the three refused-tool rows (AC-1, CIAC-1, CIAC-2) read ERROR count-unreadable:matcher-exit-3, no other row moves, and the plan exits 3, so G13-2 and G13-3 flip" \
    || bad "G13-M2 V6236-AC4 $G13M2_HIT of 3 refused-tool rows read ERROR matcher-exit-3, other rows failing:${G13M2_REST:- none}, ERROR=$(count_verdict "$JM6236_2" ERROR), rc=$RCM6236_2 (expected 3, none, 3 and 3)"
fi

# M3 — the can't-run verdict joins the failing set. UNRUNNABLE is a decline as well:
# the fixture's three refused-tool rows (AC-1, CIAC-1, CIAC-2) read it, and main()'s
# exit predicate leaves it out on purpose. Adding it is the change V6236-AC4 exists to
# stop for whatever value a decline is renamed to, so the same 12 non-failing records
# must then exit 3. It applies at the one site M1 does, and it is graded only where the
# fixture carries an UNRUNNABLE row for it to act on.
m6236 "G13-M3 V6236-AC4" g13-m3-unrunnable-joins-failing-set 1 \
  's/\$6=="FAIL"\|\|\$6=="ERROR"\{found=1\}/$6=="FAIL"\|\|$6=="ERROR"\|\|$6=="UNRUNNABLE"{found=1}/'
vrp_run "$MUT_PATH" "$FIX_HIST"; JM6236_3="$VRP_JSON"; RCM6236_3="$VRP_RC"
if mutant_ran "G13-M3 V6236-AC4"; then
  G13M3_U="$(count_verdict "$JM6236_3" UNRUNNABLE)"
  [ "${G13M3_U:-0}" -ge 1 ] && [ "$RCM6236_3" -eq 3 ] && [ "$(g13_records "$JM6236_3")" = "12" ] && [ -z "$(g13_failing "$JM6236_3" $G13_AC $G13_CIAC)" ] \
    && ok "G13-M3 V6236-AC4 mutation detected — with UNRUNNABLE in the exit-failing set the same 12 non-failing records ($G13M3_U of them UNRUNNABLE) exit 3, so G13-3 flips" \
    || bad "G13-M3 V6236-AC4 UNRUNNABLE=${G13M3_U:-0} rc=$RCM6236_3 records=$(g13_records "$JM6236_3") failing rows:$(g13_failing "$JM6236_3" $G13_AC $G13_CIAC) (expected >= 1, 3, 12 and none)"
fi

rm -rf "$MUTD6"

# ===========================================================================
# G14 — PREDICATE CLASS IS A READER ANNOTATION (V6180-AC5): a row is routed from
#       its Verification method cell alone.
#
# ADR-207 removed the
# classifier's dormant class-hint path rather than wiring it: its only caller had
# passed an empty class since the executor's first commit, so the column plans
# author never shaped a verdict. A row is routed away from the executor only by a
# declaration IN its method cell, in the one declared-deferred form (bracket or
# phrase spelling). (a) is RED on the pre-removal tool. (b) is GREEN on both
# tools, because the hint was unreachable before too — so (c) re-introduces a class
# read and must move a row: a green arm alone is not evidence.
# ===========================================================================
echo
echo "G14 — #6180: the Predicate class column is a reader annotation (V6180-AC5)"

FIX_CINERT="release/tools/tests/fixtures/verify-plan-class-inert.md"
FIX_CINERTCTL="release/tools/tests/fixtures/verify-plan-class-inert-control.md"
G14_ROWS="AC-1 AC-2 AC-3 AC-4"

# --- G14-0: DENOMINATOR FIRST — both twins still declare their four rows. ---
G14_N="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_CINERT" || true)"
G14_NC="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_CINERTCTL" || true)"
[ "${G14_N:-0}" -eq 4 ] && [ "${G14_NC:-0}" -eq 4 ] \
  && ok "G14-0 V6180-AC5b both twins still declare their 4 rows (without them every arm below is vacuous)" \
  || bad "G14-0 V6180-AC5b the twins declare ${G14_N:-0} and ${G14_NC:-0} rows (expected 4 and 4); the arms below would grade nothing"

# --- G14-1..G14-4: (a) the shipped tool carries no class-hint path. ---
PVP_BODY="$(sed -n '/^parse_verification_plan()/,/^}/p' "$VERIFY")"
PCI_BODY="$(sed -n '/^parse_ciac_forms()/,/^}/p' "$VERIFY")"
[ "$(grep -c '' <<<"$PVP_BODY")" -ge 150 ] || bad "G14 V6180-AC5a the per-issue parser body did not extract; the zero below would be vacuous"
G14_HINT="$(grep -c -F 'predicate-class hint' "$VERIFY" || true)"
[ "$G14_HINT" = "0" ] \
  && ok "G14-1 V6180-AC5a no surface of the executor claims a predicate-class hint" \
  || bad "G14-1 V6180-AC5a the executor still claims a predicate-class hint on $G14_HINT line(s)"
G14_PVP="$(grep -c -F 'col_pred' <<<"$PVP_BODY" || true)"
[ "$G14_PVP" = "0" ] \
  && ok "G14-2 V6180-AC5a the per-issue parser resolves no class value" \
  || bad "G14-2 V6180-AC5a the per-issue parser still resolves a class value ($G14_PVP col_pred line(s))"
[ "$(grep -c -F 'col_pred' <<<"$PCI_BODY" || true)" -ge 1 ] \
  && ok "G14-3 V6180-AC5a CONTROL — the CIAC parser still reads its own Predicate field (a different field, kept)" \
  || bad "G14-3 V6180-AC5a the CIAC Predicate field was removed too — over-deletion"
[ "$(grep -c -F 'if (h_method == 0 && (h_ac > 0 || h_expected > 0 || h_pred > 0)) {' "$VERIFY" || true)" = "1" ] \
  && ok "G14-4 V6180-AC5a ADR-168's discriminator is intact — the header word still counts toward the unindexable latch" \
  || bad "G14-4 V6180-AC5a ADR-168's discriminator line changed"

# --- G14-5..G14-9: (b) every row grades identically with and without the column. ---
vrp_run "$VERIFY" "$FIX_CINERT";    J_CI="$VRP_JSON"
vrp_run "$VERIFY" "$FIX_CINERTCTL"; J_CIC="$VRP_JSON"
G14_DIFF=""
for g14a in $G14_ROWS; do
  g14f="$(family_of "$J_CI" "$g14a")/$(verdict_of "$J_CI" "$g14a")"
  g14c="$(family_of "$J_CIC" "$g14a")/$(verdict_of "$J_CIC" "$g14a")"
  case "$g14f" in /*|*/) G14_DIFF="$G14_DIFF $g14a=absent"; continue ;; esac
  [ "$g14f" = "$g14c" ] || G14_DIFF="$G14_DIFF $g14a=$g14f/vs/$g14c"
done
[ -z "$G14_DIFF" ] && [ "$(rows_of "$J_CI")" = "4" ] && [ "$(rows_of "$J_CIC")" = "4" ] \
  && ok "G14-5 V6180-AC5b every row is present and grades identically with and without the class column (4 of 4 indexed in each twin)" \
  || bad "G14-5 V6180-AC5b rows absent or moved by the class column:${G14_DIFF:- none}; indexed $(rows_of "$J_CI") and $(rows_of "$J_CIC") (expected 4 and 4)"
[ "$(family_of "$J_CI" AC-1)/$(verdict_of "$J_CI" AC-1)" = "deferred/SKIP" ] \
  && ok "G14-6 V6180-AC5b AC-1 the declared-deferred form in the method cell, bracket spelling → deferred/SKIP" \
  || bad "G14-6 V6180-AC5b AC-1 got $(family_of "$J_CI" AC-1)/$(verdict_of "$J_CI" AC-1) (expected deferred/SKIP)"
[ "$(family_of "$J_CI" AC-2)/$(verdict_of "$J_CI" AC-2)" = "deferred/SKIP" ] \
  && ok "G14-7 V6180-AC5b AC-2 the declared-deferred form in the method cell, phrase spelling → deferred/SKIP" \
  || bad "G14-7 V6180-AC5b AC-2 got $(family_of "$J_CI" AC-2)/$(verdict_of "$J_CI" AC-2) (expected deferred/SKIP)"
G14_V3="$(verdict_of "$J_CI" AC-3)"
[ -n "$G14_V3" ] && [ "$G14_V3" != "PASS" ] \
  && ok "G14-8 V6180-AC5b AC-3 a class cell alone earns nothing — present and not PASS ($(family_of "$J_CI" AC-3)/$G14_V3)" \
  || bad "G14-8 V6180-AC5b AC-3 read '${G14_V3:-absent}' (expected present and not PASS)"
[ "$(family_of "$J_CI" AC-4)/$(verdict_of "$J_CI" AC-4)" = "per-issue/PASS" ] \
  && ok "G14-9 V6180-AC5b AC-4 a class never displaces a runnable probe → per-issue/PASS" \
  || bad "G14-9 V6180-AC5b AC-4 got $(family_of "$J_CI" AC-4)/$(verdict_of "$J_CI" AC-4) (expected per-issue/PASS)"

# --- G14-M: (c) SEEDED FAILURE — a class read re-introduced ahead of the keyword arms. ---
# The mutant prefixes a runtime-suite subtype token to the method of every row whose
# class cell reads runtime or behavioral, so the column routes again. It is proved to
# apply at EXACTLY one site (a substitution never adds or removes a line, so a
# line-by-line comparison counts its sites), and it must then move AC-3 between the
# twins. AC-3's control family is checked as present and different rather than
# pinned, so a later residual that re-routes a command-less row keeps the arm green.
MUTD6180="$(mktemp -d -t verify-plan-6180-mut.XXXXXX)"
MUT6180="$MUTD6180/class-read.sh"
sed -E 's@^      rec\(issue, ac, "PENDING", method, expected\)$@      rec(issue, ac, "PENDING", ((h_pred > 0 \&\& h_pred <= n \&\& tolower(F[h_pred]) ~ /runtime|behavioral/) ? "suite-skip; " : "") method, expected)@' "$VERIFY" > "$MUT6180"
chmod +x "$MUT6180"
G14_SITES="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$MUT6180")"
if [ "$G14_SITES" -ne 1 ]; then
  bad "G14-M V6180-AC5c mutation applied at $G14_SITES site(s), expected exactly 1; (b) would be graded against the wrong change, or none"
else
  ok "G14-M V6180-AC5c mutation applied at exactly 1 site: a class-cell read re-introduced ahead of the keyword arms"
  vrp_run "$MUT6180" "$FIX_CINERTCTL"; JM_CIC="$VRP_JSON"
  vrp_run "$MUT6180" "$FIX_CINERT";    JM_CI="$VRP_JSON"
  if mutant_ran "G14-M V6180-AC5c"; then
    G14_MF3="$(family_of "$JM_CI" AC-3)"; G14_MC3="$(family_of "$JM_CIC" AC-3)"
    [ "$G14_MF3" = "runtime-suite" ] && [ -n "$G14_MC3" ] && [ "$G14_MC3" != "$G14_MF3" ] \
      && ok "G14-M V6180-AC5c mutation detected — with a class read restored, AC-3 grades $G14_MF3 with the column and $G14_MC3 without it, so G14-5 flips" \
      || bad "G14-M V6180-AC5c SURVIVED — AC-3 reads '${G14_MF3:-absent}' with the column and '${G14_MC3:-absent}' without it; the class read moved nothing, so V6180-AC5b proves nothing"
  fi
fi
rm -rf "$MUTD6180"

# ===========================================================================
# G15 — A RUNNABLE PROBE IS EXECUTED, NEVER ROUTED BY PROSE (V6893-AC2/AC3/AC4,
#       V6837-AC2, V7531-AC3).
#
# classify_family hands a row whose designated command — extract_command's pick,
# a backticked span — is a probe this executor runs (an allowlisted verb, at least
# one argument, no shell operator outside quotes; span_shell_operator is the one
# quote-aware test) to the per-issue handler AHEAD of every keyword arm, and every
# declared-deferral reader reads the cell with each span led by an allowlisted verb
# blanked. So a prose word cannot hand a failing probe to the deploy oracle, a
# subtype token cannot divert a head probe, a phrase inside a probe is its pattern,
# and a quoted operator character is literal. Rows with no runnable probe keep the
# keyword fallback, could-not-read stays ERROR beside a declared SKIP, and --help
# describes the dispatch it performs.
#
# The plan is written into a temp stub root whose deploy check exits 0, so a row
# the oracle grades reads PASS there and a probe that FAILs is visibly not the
# oracle's verdict. Its tables keep the design's AC-1..AC-15 numbering; AC-16..AC-18
# are the quoted-pattern and deploy-span rows. Every record read here carries no
# brace, so the shared family_of / verdict_of / observed_of readers see each one,
# and every negated assertion first requires its record to be present. Each seeded
# failure is proved to apply at exactly the sites it names, and only a mutation
# that took is graded.
# ===========================================================================
echo
echo "G15 — #6893: a runnable probe is executed, never routed by prose (V6893-AC2/AC3/AC4, V6837-AC2, V7531-AC3)"
G15STUB="$(mktemp -d -t verify-plan-6893-stub.XXXXXX)"; MUTD6893="$(mktemp -d -t verify-plan-6893-mut.XXXXXX)"
mkdir -p "$G15STUB/core/deploy" "$G15STUB/release/tools" "$G15STUB/plan"
cp "$VERIFY" "$G15STUB/release/tools/"
printf '#!/usr/bin/env bash\nexit 0\n' > "$G15STUB/core/deploy/deploy.sh"; chmod +x "$G15STUB/core/deploy/deploy.sh"
cat > "$G15STUB/plan/p.md" <<'EOF'
# vTEST Release Plan — a runnable probe is executed, never routed by prose (G15)

## Verification Plan

**#960 — a runnable probe is never displaced by prose**

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `grep -c -F 'zz-absent-probe-token' release/tools/verify-release-plan.sh` at least 1; the design around it stands unchanged | FAIL: the probe runs and finds nothing |
| AC-2 | `grep -c -F 'RUNNABLE_VERBS=' release/tools/verify-release-plan.sh` at least 1, then a byte-diff via deploy.sh --check | PASS: the probe runs |
| AC-3 | `head -n 1 release/tools/verify-release-plan.sh` at least 1; the declared outcome of the suite run is suite-skip | PASS: the probe runs |
| AC-4 | `grep -c -F 'deferred to #' plan/p.md` at least 1 | PASS: a phrase inside the probe is its pattern |
| AC-5 | `grep -c -F 'RUNNABLE_VERBS=' release/tools/verify-release-plan.sh` at least 1; recorded for the cross-issue integration read | PASS, family per-issue |
| AC-6 | [DEFERRED — graded by the Stage 8 reader] `grep -c -F 'zz-absent-probe-token' release/tools/verify-release-plan.sh` at least 1 | SKIP: a declaration outside the probe still wins |
| AC-7 | `grep` the deploy log for drift, recorded for the cross-issue integration read | not per-issue: a bare verb is not a probe |
| AC-8 | `ls release/tools \| wc -l` at least 1, recorded for the cross-issue integration read | not per-issue: a pipeline is not a probe this executor runs |

**#961 — rows with no runnable probe keep the keyword fallback**

| AC | Verification method | Expected result |
|---|---|---|
| AC-9 | source-to-deployed sync via `deploy.sh --check` | sync |
| AC-10 | `deploy.sh --check`: the other arms stay byte-identical, unchanged | regression |
| AC-11 | cross-issue integration read of the recorded decision | integration, documented-decision SKIP |
| AC-12 | the declared outcome of this suite run is suite-skip | runtime-suite SKIP |

**#962 — could not evaluate, beside not this runner's job**

| AC | Verification method | Expected result |
|---|---|---|
| AC-13 | declared, verification deferred to the Stage 8 named read of the decision record | SKIP: declared in the method cell |
| AC-14 | `grep -c -F 'x' release/tools/tests/fixtures/verify-plan-no-such-fixture.md` expect 0 | ERROR: the probe input could not be read |
| AC-15 |  | ERROR: an empty method cell |

**#963 — a quoted pattern is literal, and a probe outranks the deploy-check span**

| AC | Verification method | Expected result |
|---|---|---|
| AC-16 | `grep -c -F '<!-- zz-marker-a' plan/p.md` expect 0; the hook arms stay unchanged | FAIL: a quoted operator character is literal, so the probe runs |
| AC-17 | `grep -c -F '<!-- zz-marker-b deferred to #' plan/p.md` at least 1 | PASS: a phrase inside a quoted-marker probe is its pattern |
| AC-18 | `bash core/deploy/deploy.sh --check` exits 0, and `grep -c -F 'RUNNABLE_VERBS=' release/tools/verify-release-plan.sh` at least 1 | the can't-run slot: the probe grades the row, and the deploy check is named as a command that did not run |
EOF
# g15_run <tool> — sets VRP_JSON + VRP_RC in the CURRENT shell (vrp_run's contract).
g15_run() { set +e; VRP_JSON="$("$1" --format=json --root "$G15STUB" "$G15STUB/plan/p.md" 2>/dev/null)"; VRP_RC=$?; set -e; }
# fv15 <json> <id> — "family/verdict"; reads "/" for an absent record, which no arm expects.
fv15() { printf '%s/%s' "$(family_of "$1" "$2")" "$(verdict_of "$1" "$2")"; }
# g15_present_not <json> <id> <family> — TRUE only when the record is PRESENT and its
# family is not <family>: an absent record never passes a negated assertion.
g15_present_not() { local f; f="$(family_of "$1" "$2")"; [ -n "$f" ] && [ "$f" != "$3" ]; }
# m15 <label> <stem> <sites> <sed-expr> — publish the mutant in MUT_PATH, count the
# lines it changed (a substitution never adds or removes a line), and set MUT_TOOK
# only when it applied at exactly <sites> lines. An arm whose mutation did not take
# is not graded: its answer would be the shipped tool's, a vacuous detection.
MUT_TOOK=0
m15() {
  local label="$1" stem="$2" want="$3" e="$4" dst n
  dst="$MUTD6893/$stem.sh"
  cp "$VERIFY" "$dst"
  sed -i.bak -E "$e" "$dst"
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

g15_run "$VERIFY"; J15="$VRP_JSON"; RC15="$VRP_RC"
# --- G15-0: DENOMINATOR FIRST — every stub-plan row emits. ---
[ "$(grep -c '"id":"AC-' <<<"$J15" || true)" -eq 18 ] \
  && ok "G15-0 SENSITIVITY — all 18 stub-plan rows emit (the arms below grade real records)" \
  || bad "G15-0 expected 18 AC records, got $(grep -c '"id":"AC-' <<<"$J15" || true)"

# --- V6893-AC2: no prose displaces a runnable probe; a declaration outside it still wins. ---
[ "$(fv15 "$J15" AC-1)" = "per-issue/FAIL" ] && [ "$(observed_of "$J15" AC-1)" = "count=0 (wanted >= 1)" ] \
  && ok "V6893-AC2 a — 'unchanged' no longer sends a failing probe to the deploy oracle: it runs and FAILs" \
  || bad "V6893-AC2 a — AC-1 got $(fv15 "$J15" AC-1) '$(observed_of "$J15" AC-1)'"
[ "$(fv15 "$J15" AC-2)" = "per-issue/PASS" ] \
  && ok "V6893-AC2 b — byte-diff and deploy.sh --check prose do not displace the probe" \
  || bad "V6893-AC2 b — AC-2 got $(fv15 "$J15" AC-2)"
[ "$(fv15 "$J15" AC-3)" = "per-issue/PASS" ] \
  && ok "V6893-AC2 c — a subtype token does not displace a head probe" \
  || bad "V6893-AC2 c — AC-3 got $(fv15 "$J15" AC-3)"
[ "$(fv15 "$J15" AC-4)" = "per-issue/PASS" ] \
  && ok "V6893-AC2 d — a deferral phrase inside the probe is its pattern" \
  || bad "V6893-AC2 d — AC-4 got $(fv15 "$J15" AC-4)"
[ "$(fv15 "$J15" AC-5)" = "per-issue/PASS" ] \
  && ok "V6893-AC2 e — an 'integration' word no longer relabels a probe" \
  || bad "V6893-AC2 e — AC-5 got $(fv15 "$J15" AC-5)"
[ "$(fv15 "$J15" AC-6)" = "deferred/SKIP" ] \
  && ok "V6893-AC2 f CONTROL — a declaration outside the probe still wins" \
  || bad "V6893-AC2 f — AC-6 got $(fv15 "$J15" AC-6)"
g15_present_not "$J15" AC-7 per-issue && g15_present_not "$J15" AC-8 per-issue \
  && ok "V6893-AC2 g BOUNDARY — a bare verb and a pipeline are not probes (AC-7 $(fv15 "$J15" AC-7), AC-8 $(fv15 "$J15" AC-8))" \
  || bad "V6893-AC2 g — AC-7 $(fv15 "$J15" AC-7) / AC-8 $(fv15 "$J15" AC-8): absent, or claimed as probes"
[ "$(fv15 "$J15" AC-16)" = "per-issue/FAIL" ] && [ "$(observed_of "$J15" AC-16)" = "count=1 (wanted == 0)" ] \
  && ok "V6893-AC2 h — a quoted marker is a pattern, not an operator: the failing probe beside 'unchanged' runs and FAILs" \
  || bad "V6893-AC2 h — AC-16 got $(fv15 "$J15" AC-16) '$(observed_of "$J15" AC-16)'"
[ "$(fv15 "$J15" AC-17)" = "per-issue/PASS" ] \
  && ok "V6893-AC2 i — a deferral phrase inside a quoted-marker probe is its pattern, not a declaration" \
  || bad "V6893-AC2 i — AC-17 got $(fv15 "$J15" AC-17)"
# Once the tool catalog names the deploy-check span a command (its bash is an
# interpreter with arguments), the row names two commands: the probe is designated
# and runs, and the deploy check is named as a command that did not run, so the row
# reads the can't-run slot rather than PASS. The slot's value is derived from its one
# binding line in the executor, as G16's arms derive it.
G15_SLOT="$(sed -n 's/^readonly VERDICT_PARTIAL_SLOT="\$VERDICT_\([A-Z]*\)".*/\1/p' "$VERIFY")"
case "$(observed_of "$J15" AC-18)" in
  *"limb 1 bash did not run (outside the verb set); limb 2 grep PASS count="*) G15_P18=1 ;;
  *) G15_P18=0 ;;
esac
[ -n "$G15_SLOT" ] && [ "$G15_SLOT" != PASS ] && [ "$(fv15 "$J15" AC-18)" = "per-issue/$G15_SLOT" ] && [ "$G15_P18" = 1 ] \
  && ok "V6893-AC2 j — a probe beside the deploy.sh --check span grades the row, and the deploy check does not run: it is named as a command that did not run, so the row reads the can't-run slot ($G15_SLOT)" \
  || bad "V6893-AC2 j — AC-18 got $(fv15 "$J15" AC-18) '$(observed_of "$J15" AC-18)' (slot '$G15_SLOT')"

# --- V6893-AC3: rows with no runnable probe keep the keyword fallback (each control carries a routing keyword). ---
if [ "$(fv15 "$J15" AC-9)" = "sync/PASS" ] && [ "$(fv15 "$J15" AC-10)" = "regression/PASS" ] \
   && [ "$(fv15 "$J15" AC-11)" = "integration/SKIP" ] && [ "$(fv15 "$J15" AC-12)" = "runtime-suite/SKIP" ]; then
  ok "V6893-AC3 — rows with no runnable probe keep their declared route or keyword arm: sync and regression by the declared deploy check, integration and runtime-suite by keyword"
else
  bad "V6893-AC3 — the keyword fallback moved for a row with no runnable probe: $(fv15 "$J15" AC-9) $(fv15 "$J15" AC-10) $(fv15 "$J15" AC-11) $(fv15 "$J15" AC-12)"
fi

# --- V6837-AC2: could not evaluate stays ERROR, beside a declared SKIP. ---
[ "$(fv15 "$J15" AC-13)" = "deferred/SKIP" ] \
  && ok "V6837-AC2 a — a prose row declared in its method cell is a named SKIP" \
  || bad "V6837-AC2 a — AC-13 got $(fv15 "$J15" AC-13)"
case "$(observed_of "$J15" AC-14)" in
  *count-unreadable:matcher-exit-2*)
    [ "$(verdict_of "$J15" AC-14)" = ERROR ] \
      && ok "V6837-AC2 b — a probe whose input cannot be read is still ERROR" \
      || bad "V6837-AC2 b — AC-14 names the unreadable input but reads $(verdict_of "$J15" AC-14)" ;;
  *) bad "V6837-AC2 b — AC-14 observed '$(observed_of "$J15" AC-14)'" ;;
esac
[ "$(fv15 "$J15" AC-15)" = "method-cell-empty/ERROR" ] && [ "$RC15" -eq 3 ] \
  && ok "V6837-AC2 c — an empty method cell is ERROR; rc 3" \
  || bad "V6837-AC2 c — AC-15 $(fv15 "$J15" AC-15), rc $RC15"

# --- V7531-AC3: --help describes the dispatch the classifier performs. ---
H15="$("$VERIFY" --help 2>&1 || true)"
[ "$(grep -c -F 'CHECK FAMILIES' <<<"$H15" || true)" -eq 1 ] \
  && ok "V7531-AC3 SENSITIVITY — the help carries its CHECK FAMILIES line" \
  || bad "V7531-AC3 — no CHECK FAMILIES line in --help"
[ "$(grep -c -i -E 'predicate[- ]class|class hint|class column' <<<"$H15" || true)" -eq 0 ] \
  && ok "V7531-AC3 — --help makes no predicate-class claim" \
  || bad "V7531-AC3 — --help claims predicate-class dispatch"
[ "$(grep -c -F 'method cell' <<<"$H15" || true)" -ge 1 ] && [ "$(grep -c -F 'runnable probe' <<<"$H15" || true)" -ge 1 ] \
  && ok "V7531-AC3 — --help names the dispatch the classifier performs (the method cell; a runnable probe)" \
  || bad "V7531-AC3 — --help does not describe the dispatch (method cell / runnable probe)"

# --- V6893-AC4: SEEDED FAILURES. Each reverts one limb and names the answer it must move. ---
m15 "V6893-AC4 M1" g15-m1-no-probe-step 1 's/^  if \[ -n "\$probe" \]; then echo "per-issue"; return; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  g15_run "$MUT_PATH"; JM15_1="$VRP_JSON"
  if mutant_ran "V6893-AC4 M1"; then
    [ "$(fv15 "$JM15_1" AC-5)" = "integration/PASS" ] && [ "$(fv15 "$JM15_1" AC-3)" = "runtime-suite/SKIP" ] \
      && ok "V6893-AC4 M1 detected — without the probe step, the integration and runtime-suite keywords steal a probe again" \
      || bad "V6893-AC4 M1 SURVIVED — AC-5 $(fv15 "$JM15_1" AC-5), AC-3 $(fv15 "$JM15_1" AC-3)"
    [ "$(family_of "$JM15_1" AC-1)" = per-issue ] \
      && ok "V6893-AC4 M1 — the deploy route is closed a second way: without the probe step, 'unchanged' still does not reach the oracle, because the oracle is reached by declaration only" \
      || bad "V6893-AC4 M1 — without the probe step AC-1 reached $(fv15 "$JM15_1" AC-1)"
    G15_SAME=1
    for g15a in AC-9 AC-10 AC-11 AC-12; do [ "$(fv15 "$JM15_1" "$g15a")" = "$(fv15 "$J15" "$g15a")" ] || G15_SAME=0; done
    [ "$G15_SAME" = 1 ] \
      && ok "V6893-AC4 M1 CONTROL — the step touches only rows with a runnable probe" \
      || bad "V6893-AC4 M1 CONTROL — a command-less row moved"
  fi
fi
m15 "V6893-AC4 M2" g15-m2-step0-raw 1 's/^  prose="\$\(method_outside_verb_spans .*$/  prose="$method"/'
if [ "$MUT_TOOK" = 1 ]; then
  g15_run "$MUT_PATH"; JM15_2="$VRP_JSON"
  if mutant_ran "V6893-AC4 M2"; then
    [ "$(fv15 "$JM15_2" AC-4)" = "deferred/SKIP" ] && [ "$(fv15 "$JM15_2" AC-17)" = "deferred/SKIP" ] \
      && ok "V6893-AC4 M2 detected — step 0 on the raw cell lets an in-probe phrase displace the probe again" \
      || bad "V6893-AC4 M2 SURVIVED — AC-4 $(fv15 "$JM15_2" AC-4), AC-17 $(fv15 "$JM15_2" AC-17)"
  fi
fi
m15 "V6893-AC4 M3" g15-m3-guard-raw 2 's/case "\$\(method_outside_verb_spans "\$method"\)" in/case "$method" in/'
if [ "$MUT_TOOK" = 1 ]; then
  g15_run "$MUT_PATH"; JM15_3="$VRP_JSON"
  if mutant_ran "V6893-AC4 M3"; then
    [ "$(fv15 "$JM15_3" AC-4)" = "per-issue/SKIP" ] && [ "$(observed_of "$JM15_3" AC-4)" = "declared-deferred" ] \
      && ok "V6893-AC4 M3 detected — a raw-cell handler guard skips the routed probe again" \
      || bad "V6893-AC4 M3 SURVIVED — AC-4 $(fv15 "$JM15_3" AC-4) '$(observed_of "$JM15_3" AC-4)'"
  fi
fi
m15 "V7531-AC3 M4" g15-m4-help-claim 1 's/CHECK FAMILIES \(dispatched from the Verification method cell alone[^)]*\)/CHECK FAMILIES (dispatched by predicate-class hint, else method keyword)/'
if [ "$MUT_TOOK" = 1 ]; then
  HM15_4="$("$MUT_PATH" --help 2>&1 || true)"
  if [ "$(grep -c -F 'CHECK FAMILIES' <<<"$HM15_4" || true)" -eq 1 ]; then
    [ "$(grep -c -i -E 'predicate[- ]class|class hint|class column' <<<"$HM15_4" || true)" -eq 1 ] \
      && ok "V7531-AC3 M4 detected — the old wording restored reads 1" \
      || bad "V7531-AC3 M4 SURVIVED — the restored claim reads $(grep -c -i -E 'predicate[- ]class|class hint|class column' <<<"$HM15_4" || true)"
  else
    bad "V7531-AC3 M4 NOT GRADEABLE — the mutant printed no CHECK FAMILIES line"
  fi
fi
m15 "V6893-AC2 M5" g15-m5-quote-blind 1 's/ q="\$ch" ;;$/ : ;;/'
if [ "$MUT_TOOK" = 1 ]; then
  g15_run "$MUT_PATH"; JM15_5="$VRP_JSON"
  if mutant_ran "V6893-AC2 M5"; then
    [ "$(fv15 "$JM15_5" AC-16)" = "per-issue/UNRUNNABLE" ] && [ "$(observed_of "$JM15_5" AC-16)" != "count=1 (wanted == 0)" ] \
      && ok "V6893-AC2 M5 detected — a quote-blind operator scan reads the quoted marker as an operator: the failing probe no longer runs, and the handler refuses it as shell syntax" \
      || bad "V6893-AC2 M5 SURVIVED — AC-16 $(fv15 "$JM15_5" AC-16) '$(observed_of "$JM15_5" AC-16)'"
  fi
fi
rm -rf "$G15STUB" "$MUTD6893"

# ===========================================================================
# G16 — A METHOD NAMING SEVERAL COMMANDS IS GRADED ON ITS DESIGNATED COMMAND
#       (V6837-AC4, V7531-CIAC6).
#
# The per-issue and integration handlers run the designated command — the first
# allowlisted verb that carries an argument — against the comparator stated after
# it, and name every other command the method carries as "did not run (<reason>)".
# A row with a command that did not run never reads PASS: a FAIL or ERROR from the
# designated command stands, and a designated PASS takes the can't-run slot the
# executor binds as VERDICT_PARTIAL_SLOT. Every arm here DERIVES the slot's value
# from that one line rather than pinning it, so a re-binding of the slot keeps the
# arms meaningful. A bare verb is prose. The shared comparator
# vocabulary reads markdown emphasis around N and nothing wider. An operand-less
# further command is never run, so no row after it is lost.
#
# The fixture's counts come from its own data section. Every arm first requires
# the record it grades to be present, and every record read here carries no brace,
# so the shared readers see each one. Each seeded failure is proved to apply at
# exactly the sites it names, and only a mutation that took is graded.
# ===========================================================================
echo
echo "G16 — #6837: a method naming several commands is graded on its designated command (V6837-AC4, V7531-CIAC6)"
MUTD6837="$(mktemp -d -t verify-plan-6837-mut.XXXXXX)"
FIX_LIMB="release/tools/tests/fixtures/verify-plan-multi-limb.md"
eval "$(sed -n '/^comparator_phrases()/,/^}/p' "$VERIFY")"
eval "$(sed -n '/^limb_comparator()/,/^}/p'    "$VERIFY")"
# The slot's value, derived from its one binding line: the name after $VERDICT_.
PARTIAL_SLOT="$(sed -n 's/^readonly VERDICT_PARTIAL_SLOT="\$VERDICT_\([A-Z]*\)".*/\1/p' "$VERIFY")"
# fv16 <json> <id> — "family/verdict"; reads "/" for an absent record, which no arm expects.
fv16() { printf '%s/%s' "$(family_of "$1" "$2")" "$(verdict_of "$1" "$2")"; }
# g16_slot <json> <id> — TRUE only when the slot is derived and the record reads it.
g16_slot() { [ -n "$PARTIAL_SLOT" ] && [ "$(verdict_of "$1" "$2")" = "$PARTIAL_SLOT" ]; }
# g16_has <json> <id> <text> — TRUE only when the record's observed text carries <text>.
g16_has() { case "$(observed_of "$1" "$2")" in *"$3"*) return 0 ;; *) return 1 ;; esac; }
# g16_partial <json> <id> — the slot, with the observed text leading "partial-execution:".
g16_partial() { g16_slot "$1" "$2" && case "$(observed_of "$1" "$2")" in "partial-execution: limbs run 1 of "*) return 0 ;; *) return 1 ;; esac; }
# m16 <label> <stem> <sites> <sed-expr>... — publish the mutant in MUT_PATH, count the
# lines it changed (a substitution never adds or removes a line), and set MUT_TOOK
# only when it applied at exactly <sites> lines. An arm whose mutation did not take
# is not graded: its answer would be the shipped tool's, a vacuous detection.
m16() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD6837/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

vrp_run "$VERIFY" "$FIX_LIMB"; J16="$VRP_JSON"; RC16="$VRP_RC"
# --- G16-0: DENOMINATOR FIRST — the fixture still plants, and every row emits. ---
G16_PAIRED="$(grep -c -F 'paired arm' "$REPO_ROOT/$FIX_LIMB" || true)"
[ "${G16_PAIRED:-0}" -ge 3 ] && [ "$(acs_of "$J16")" = "14" ] && [ "$(ciacs_of "$J16")" = "5" ] \
  && ok "G16-0 SENSITIVITY — the fixture plants its multi-command rows ($G16_PAIRED 'paired arm' lines) and all 14 rows and 5 CIACs emit" \
  || bad "G16-0 fixture 'paired arm' lines=$G16_PAIRED, emitted AC=$(acs_of "$J16") CIAC=$(ciacs_of "$J16") (expected >= 3, 14 and 5)"

# --- V6837-AC4: the designated command is graded on its own comparator; the rest are named, never passed. ---
if [ -n "$PARTIAL_SLOT" ] && [ "$PARTIAL_SLOT" != PASS ] \
   && [ "$(grep -c -E "^readonly VERDICT_${PARTIAL_SLOT}=" "$VERIFY" || true)" = "1" ]; then
  ok "V6837-AC4 — the can't-run slot is bound once, to a verdict the file declares that is not PASS ($PARTIAL_SLOT)"
else
  bad "V6837-AC4 — VERDICT_PARTIAL_SLOT is unbound, bound to PASS, or bound to an undeclared verdict ('$PARTIAL_SLOT')"
fi
g16_partial "$J16" AC-1 && g16_has "$J16" AC-1 "limb 1 grep PASS count=2 (== 2); limb 2 grep did not run (only the designated command runs)" \
  && ok "V6837-AC4 a — two commands, the designated one holds: the slot, naming the command that ran and the one that did not" \
  || bad "V6837-AC4 a — AC-1 $(fv16 "$J16" AC-1) '$(observed_of "$J16" AC-1)'"
G16_V2="$(verdict_of "$J16" AC-2)"; G16_C2="$(verdict_of "$J16" CIAC-2)"
[ -n "$G16_V2" ] && [ "$G16_V2" != PASS ] && [ -n "$G16_C2" ] && [ "$G16_C2" != PASS ] \
   && g16_has "$J16" AC-2 "limb 2 grep did not run" && g16_has "$J16" CIAC-2 "limb 2 grep did not run" \
  && ok "V6837-AC4 b — a false value in a NON-FIRST command: the row does not read PASS, in either loop, and names that command as not run" \
  || bad "V6837-AC4 b — AC-2 '$G16_V2' / CIAC-2 '$G16_C2' '$(observed_of "$J16" AC-2)'"
[ "$(fv16 "$J16" AC-3)" = "per-issue/FAIL" ] \
  && ok "V6837-AC4 c CONTROL — the same false value in the FIRST command already FAILs" \
  || bad "V6837-AC4 c — AC-3 $(fv16 "$J16" AC-3)"
g16_has "$J16" AC-3 "limbs run 1 of 2: limb 1 grep FAIL count=2 (wanted == 3); limb 2 grep did not run" \
  && ok "V6837-AC4 d — a comparator binds to the command it follows: AC-3's designated command is graded against its own 'expect 3', not the next command's" \
  || bad "V6837-AC4 d — AC-3 '$(observed_of "$J16" AC-3)'"
g16_partial "$J16" AC-4 && g16_has "$J16" AC-4 "limb 2 grep did not run (only the designated command runs)" \
  && ok "V6837-AC4 e — a second command with no comparator the vocabulary reads is named as not run, never passed" \
  || bad "V6837-AC4 e — AC-4 $(fv16 "$J16" AC-4) '$(observed_of "$J16" AC-4)'"
g16_partial "$J16" AC-7 && g16_has "$J16" AC-7 "limb 1 grep PASS count=0 (== 0)" \
   && [ "$(fv16 "$J16" AC-8)" = "per-issue/FAIL" ] && g16_has "$J16" AC-8 "limb 1 grep FAIL count=2 (wanted == 0)" \
  && ok "V6837-AC4 f — a null is graded on its own 'expect 0': AC-7's holds (the control did not run), and AC-8's violated null FAILs where the whole-cell reading passed it" \
  || bad "V6837-AC4 f — AC-7 $(fv16 "$J16" AC-7) '$(observed_of "$J16" AC-7)'; AC-8 $(fv16 "$J16" AC-8) '$(observed_of "$J16" AC-8)'"
[ "$(fv16 "$J16" AC-10)" = "per-issue/PASS" ] && [ "$(observed_of "$J16" AC-10)" = "count=2 (== 2)" ] \
   && [ "$(observed_of "$J16" AC-9)" = "command-succeeded" ] && [ "$(observed_of "$J16" CIAC-5)" = "integration-method-succeeded" ] \
  && ok "V6837-AC4 g CONTROL — a method naming one command is graded exactly as before (AC-9, AC-10, CIAC-5)" \
  || bad "V6837-AC4 g — AC-10 $(fv16 "$J16" AC-10) '$(observed_of "$J16" AC-10)'; AC-9 '$(observed_of "$J16" AC-9)'; CIAC-5 '$(observed_of "$J16" CIAC-5)'"
g16_partial "$J16" CIAC-1 && g16_has "$J16" CIAC-1 "limb 2 grep did not run (only the designated command runs)" \
  && ok "V6837-AC4 h — the cross-issue handler takes the same path: CIAC-1 reads the slot and names its unrun command" \
  || bad "V6837-AC4 h — CIAC-1 $(fv16 "$J16" CIAC-1) '$(observed_of "$J16" CIAC-1)'"
[ "$(fv16 "$J16" AC-13)" = "per-issue/PASS" ] && [ "$(observed_of "$J16" AC-13)" = "count=1 (== 1)" ] \
  && ok "V6837-AC4 i — a bare verb is prose: AC-13's leading bare grep is skipped and its probe is the designated command" \
  || bad "V6837-AC4 i — AC-13 $(fv16 "$J16" AC-13) '$(observed_of "$J16" AC-13)'"
g16_partial "$J16" AC-14 && g16_has "$J16" AC-14 "limb 1 python3 did not run (outside the verb set); limb 2 grep PASS count=1 (== 1)" \
  && ok "V6837-AC4 j — a tool span the catalog names is a command that did not run: AC-14 reads the slot, naming python3 'did not run (outside the verb set)' beside the probe that ran" \
  || bad "V6837-AC4 j — AC-14 $(fv16 "$J16" AC-14) '$(observed_of "$J16" AC-14)'"

# --- The shared comparator vocabulary: emphasis around N is read, and nothing wider. ---
[ "$(fv16 "$J16" AC-11)" = "per-issue/PASS" ] && [ "$(observed_of "$J16" AC-11)" = "count=0 (== 0)" ] \
  && ok "V6837-AC4 k — a comparator whose N carries markdown emphasis is read: 'expect **0**' grades count=0 (== 0)" \
  || bad "V6837-AC4 k — AC-11 $(fv16 "$J16" AC-11) '$(observed_of "$J16" AC-11)'"
[ "$(fv16 "$J16" AC-12)" = "per-issue/ERROR" ] && [ "$(observed_of "$J16" AC-12)" = "count-without-comparator:grep (ran: count=0, but not graded — no comparator was read: the method states none in the comparator vocabulary and the Expected cell opens with no value; the exit status of a search says only whether it matched)" ] \
  && ok "V6837-AC4 l CONTROL — 'returns 0' is not a comparator, and an Expected cell of prose states none, so the zero count is an ERROR and is not graded" \
  || bad "V6837-AC4 l — AC-12 $(fv16 "$J16" AC-12) '$(observed_of "$J16" AC-12)'"

# --- V7531-CIAC6: an operand-less further command never runs, so no later row is lost. ---
g16_partial "$J16" AC-5 && g16_partial "$J16" CIAC-3 \
   && g16_has "$J16" AC-5 "limb 2 grep did not run (names no input)" && g16_has "$J16" CIAC-3 "limb 2 grep did not run (names no input)" \
  && ok "V7531-CIAC6 a — a further command naming no input is named 'did not run (names no input)', never passed, in both loops" \
  || bad "V7531-CIAC6 a — AC-5 $(fv16 "$J16" AC-5) '$(observed_of "$J16" AC-5)'; CIAC-3 $(fv16 "$J16" CIAC-3)"
g16_partial "$J16" AC-6 && g16_partial "$J16" CIAC-4 \
   && g16_has "$J16" AC-6 "limb 2 grep did not run (names no input)" && g16_has "$J16" CIAC-4 "limb 2 grep did not run (names no input)" \
  && ok "V7531-CIAC6 b — one with a comparator of its own is not run either: it names no input, so nothing reads stdin" \
  || bad "V7531-CIAC6 b — AC-6 $(fv16 "$J16" AC-6) '$(observed_of "$J16" AC-6)'; CIAC-4 $(fv16 "$J16" CIAC-4)"
G16_LATE=0
for g16id in AC-7 AC-8 AC-9 AC-10 AC-11 AC-12 AC-13 AC-14 CIAC-5; do
  [ -n "$(verdict_of "$J16" "$g16id")" ] && G16_LATE=$((G16_LATE + 1))
done
[ "$G16_LATE" -eq 9 ] && [ "$(verdict_of "$J16" AC-9)" = PASS ] && [ "$(verdict_of "$J16" CIAC-5)" = PASS ] \
   && [ "$(strunc_of "$J16")" = "0" ] && grep -q -F '"stream_state": "fetched"' <<<"$J16" && [ "$RC16" -eq 3 ] \
  && ok "V7531-CIAC6 c — every limb that runs goes through the stdin-isolated dispatch, so no row after the planted cells is lost: 9 of 9 emit, the controls after them PASS, and the stream reads fetched; exit 3" \
  || bad "V7531-CIAC6 c — later rows present=$G16_LATE of 9, AC-9 '$(verdict_of "$J16" AC-9)', CIAC-5 '$(verdict_of "$J16" CIAC-5)', stream-truncated=$(strunc_of "$J16"), rc=$RC16"

# --- V6837-AC4: the one splitter, the one vocabulary, and the bare-verb rule, unit by unit. ---
EC16_OK=1
t_ec16() { [ "$(extract_command "$1")" = "$2" ] || { EC16_OK=0; printf '       extract_command mismatch: [%s] -> [%s], wanted [%s]\n' "$1" "$(extract_command "$1")" "$2"; }; }
t_ec16 'run `--self-test` (expect exit 0); then `grep -c -E "X" some/file.md` — expect exactly 3' 'grep -c -E "X" some/file.md'
t_ec16 '`grep -c x f` then `grep -c y f`' 'grep -c x f'
t_ec16 '``grep -c x f``' ''
t_ec16 'prose only, no spans' ''
t_ec16 'grep -c bare f' 'grep -c bare f'
t_ec16 '`python3 tools/x.py` and `awk 1 f`' 'python3 tools/x.py'
t_ec16 '`PARSE-07` then `release/x.sh`' ''
t_ec16 '`grep`' ''
t_ec16 '`grep` the register, then `grep -c x f` expect 1' 'grep -c x f'
t_ec16 'trailing `' ''
t_ec16 '`  grep -c spaced f`' '  grep -c spaced f'
[ "$EC16_OK" = 1 ] \
  && ok "V6837-AC4 m — extract_command reads spans through the one splitter and skips a bare verb (11 pinned cases)" \
  || bad "V6837-AC4 m — extract_command departs from a pinned case (above)"
if type comparator_phrases >/dev/null 2>&1 && type limb_comparator >/dev/null 2>&1; then
  G16_CP="$(comparator_phrases 'at least 2, ≤ 3, expect zero, exactly 4' | tr '\t\n' ' |')"
  G16_EM="$(comparator_phrases 'expect **0**; at least __3__; ≥ *5*' | tr '\t\n' ' |')"
  G16_NW="$(comparator_phrases 'returns 0 and = 2 and → 4 and expects 1' | tr '\t\n' ' |')"
  [ "$G16_CP" = ">= 2|<= 3|== 0|== 4|" ] && [ "$G16_EM" = "== 0|>= 3|>= 5|" ] && [ -z "$G16_NW" ] \
    && ok "V6837-AC4 n — comparator_phrases reads every phrase in order, emphasis around N included, and no wider form" \
    || bad "V6837-AC4 n — comparator_phrases read [$G16_CP] [$G16_EM] [$G16_NW]"
  [ "$(limb_comparator 'at least 3; again at least 3' | tr '\t' ' ')" = ">= 3" ] && [ "$(limb_comparator 'expect 0 (at most 3 others)')" = "ambiguous" ] \
    && ok "V6837-AC4 o — limb_comparator counts a repeat once and reads two that disagree as ambiguous" \
    || bad "V6837-AC4 o — limb_comparator read '$(limb_comparator 'at least 3; again at least 3')' / '$(limb_comparator 'expect 0 (at most 3 others)')'"
else
  bad "V6837-AC4 n — comparator_phrases or limb_comparator is not defined in the executor"
  bad "V6837-AC4 o — limb_comparator is not defined in the executor"
fi
G16_ET="$(sed -n '/^extract_threshold()/,/^}/p' "$VERIFY")"; G16_PH="$(sed -n '/^comparator_phrases()/,/^}/p' "$VERIFY")"
G16_ETN="$(grep -o -E 'CMP_(GE|LE|EQ|EMPH)_ALT' <<<"$G16_ET" | sort -u | grep -c . || true)"
G16_PHN="$(grep -o -E 'CMP_(GE|LE|EQ|EMPH)_ALT' <<<"$G16_PH" | sort -u | grep -c . || true)"
[ "$G16_ETN" = "4" ] && [ "$G16_PHN" = "4" ] \
   && [ "$(grep -c -F 'at least' <<<"$G16_ET" || true)" = "0" ] && [ "$(grep -c -F 'at least' <<<"$G16_PH" || true)" = "0" ] \
  && ok "V6837-AC4 p — one vocabulary: extract_threshold and comparator_phrases each read all four CMP_*_ALT constants and carry no comparator literal of their own" \
  || bad "V6837-AC4 p — constants read: extract_threshold $G16_ETN of 4, comparator_phrases $G16_PHN of 4 (or a body still carries its own 'at least')"
H16="$("$VERIFY" --help 2>&1 || true)"
[ "$(grep -c -F 'MULTI-COMMAND METHODS' <<<"$H16" || true)" = "1" ] && [ "$(grep -c -F 'did not run' <<<"$H16" || true)" -ge 1 ] \
   && [ "$(grep -c -F 'designated command' <<<"$H16" || true)" -ge 1 ] \
  && ok "V6837-AC4 q — --help states how a multi-command method is graded (the designated command; the rest did not run)" \
  || bad "V6837-AC4 q — --help carries no MULTI-COMMAND METHODS section naming the designated command and 'did not run'"

# --- SEEDED FAILURES. Each reverts one limb and names the answer it must move to. ---
# M1's detection reads the false second command only. The violated null AC-8 has a second
# defence since the one-command path reads the comparator written after its command
# (designated_threshold): unhooked, AC-8 FAILs on its own 'expect 0'. G22 pins that
# defence (V6837-AC4r k and M8), so it is not asserted twice.
m16 "V6837-AC4 M1" g16-m1-unhooked 2 's/^  if limbs_are_multi "\$limbs"; then grade_limbs "\$limbs"( "\$expected")?; return; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_LIMB"; JM16_1="$VRP_JSON"
  if mutant_ran "V6837-AC4 M1"; then
    [ "$(verdict_of "$JM16_1" AC-2)" = PASS ] && [ "$(verdict_of "$JM16_1" CIAC-2)" = PASS ] \
      && ok "V6837-AC4 M1 detected — without the multi-command path the false second command PASSes again, in both loops (AC-2, CIAC-2)" \
      || bad "V6837-AC4 M1 SURVIVED — AC-2 $(fv16 "$JM16_1" AC-2), CIAC-2 $(fv16 "$JM16_1" CIAC-2)"
  fi
fi
m16 "V6837-AC4 M2" g16-m2-whole-cell 1 's/cmp="\$\(limb_comparator "\$\{L_prose\[\$i\]\}"\)"/cmp="$(limb_comparator "$method")"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_LIMB"; JM16_2="$VRP_JSON"
  if mutant_ran "V6837-AC4 M2"; then
    [ "$(verdict_of "$JM16_2" AC-8)" = ERROR ] && g16_has "$JM16_2" AC-8 "comparator-ambiguous" \
      && ok "V6837-AC4 M2 detected — read from the whole cell, the designated command meets two comparators and AC-8 cannot be graded on its own null" \
      || bad "V6837-AC4 M2 SURVIVED — AC-8 $(fv16 "$JM16_2" AC-8) '$(observed_of "$JM16_2" AC-8)'"
  fi
fi
m16 "V7531-CIAC6 M3" g16-m3-further-runs-unisolated 3 \
  's/^      stdin\)$/      stdin) eval_free_run "$span" >\/dev\/null 2>\&1 || true/' \
  's/if reads_stdin_cmd "\$cmd" >\/dev\/null; then return 4; fi/if false; then return 4; fi/' \
  's/\} <\/dev\/null; done <<< "\$per_issue_records"/}; done <<< "$per_issue_records"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_LIMB"; JM16_3="$VRP_JSON"; RCM16_3="$VRP_RC"
  if mutant_ran "V7531-CIAC6 M3"; then
    [ "$(acs_of "$JM16_3")" -lt 14 ] && [ "$(strunc_of "$JM16_3")" -ge 1 ] && [ "$(ciacs_of "$JM16_3")" = "5" ] && [ "$RCM16_3" -eq 1 ] \
      && ok "V7531-CIAC6 M3 detected — a further command run outside the stdin-isolated dispatch drains the per-issue loop ($(acs_of "$JM16_3") of 14 rows; the CIAC loop, still isolated, keeps 5 of 5) and the tripwire exits 1" \
      || bad "V7531-CIAC6 M3 SURVIVED — AC=$(acs_of "$JM16_3") CIAC=$(ciacs_of "$JM16_3") stream-truncated=$(strunc_of "$JM16_3") rc=$RCM16_3"
  fi
fi
m16 "V6837-AC4 M4" g16-m4-bare-verb-is-a-command 1 's/ bare-verb\) continue ;; esac$/ bare-verb) printf "%s" "$span"; return ;; esac/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_LIMB"; JM16_4="$VRP_JSON"
  if mutant_ran "V6837-AC4 M4"; then
    G16_M4="$(verdict_of "$JM16_4" AC-13)"
    [ -n "$G16_M4" ] && [ "$G16_M4" != PASS ] \
      && ok "V6837-AC4 M4 detected — with a bare verb taken as the command, AC-13 runs 'grep' with no argument and no longer PASSes ($G16_M4)" \
      || bad "V6837-AC4 M4 SURVIVED — AC-13 $(fv16 "$JM16_4" AC-13) '$(observed_of "$JM16_4" AC-13)'"
  fi
fi
# M5 — the tool catalog removed: span_invokes_tool returns before its body, so it
# names no tool, as the stub it replaced did. The tool span is prose again and AC-14
# grades as one command, which proves arm j reads the catalog and not something else.
m16 "V6837-AC4 M5" g16-m5-no-tool-catalog 1 's/^span_invokes_tool\(\) \{$/span_invokes_tool() { return 0/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_LIMB"; JM16_5="$VRP_JSON"
  if mutant_ran "V6837-AC4 M5"; then
    [ "$(fv16 "$JM16_5" AC-14)" = "per-issue/PASS" ] && [ "$(observed_of "$JM16_5" AC-14)" = "count=1 (== 1)" ] \
      && ok "V6837-AC4 M5 detected — without the tool catalog the tool span is prose again and AC-14 PASSes on its probe alone: the catalog is the one seam that makes it a command" \
      || bad "V6837-AC4 M5 SURVIVED — AC-14 without the catalog $(fv16 "$JM16_5" AC-14) '$(observed_of "$JM16_5" AC-14)'"
  fi
fi
rm -rf "$MUTD6837"

# ===========================================================================
# G17 — A METHOD THIS EXECUTOR CANNOT RUN IS REPORTED UNRUNNABLE, AND A SCOPE
#       ASSERTION RUNS NATIVELY (V6848-AC1, V6848-AC2, V6848-AC3, V6848-AC4).
#
# UNRUNNABLE is the fifth verdict, can't-run-here: the row was read, and a command
# it names cannot run in this executor. It is never PASS and it stays outside
# main()'s exit predicate, so a plan whose rows only decline still exits 0. A tool
# is named only from an invocation-shaped span (span_invokes_tool), so a label, a
# file name or a word the method merely mentions is never named, and a mention-only
# row never reads UNRUNNABLE. A method naming a runnable probe and a tool reads the
# can't-run slot and names both. A `git diff` scope assertion runs natively: its
# pathspecs are data, matched in-process against the release diff a test seam
# supplies, and every vacuous or mis-bound input reads UNRUNNABLE rather than PASS.
# RUNNABLE_VERBS is unchanged, proved armed-red-then-revert.
#
# The unrunnable fixture's awk rows carry a brace, which hides a record from the
# shared readers, so every record here is read from its own line (g17_family with
# G13's g13_verdict and g13_observed). Every arm first requires the record it grades
# to be present. Each seeded failure is proved to apply at exactly the sites it
# names, and only a mutation that took is graded.
# ===========================================================================
echo
echo "G17 — #6848: a method this executor cannot run is UNRUNNABLE, and a scope assertion runs natively (V6848-AC1/AC2/AC3/AC4)"
MUTD6848="$(mktemp -d -t verify-plan-6848-mut.XXXXXX)"
SEAMD6848="$(mktemp -d -t verify-plan-6848-seam.XXXXXX)"
FIX_SCOPE="release/tools/tests/fixtures/verify-plan-scope.md"
FIX_UNRUN="release/tools/tests/fixtures/verify-plan-unrunnable.md"
printf 'M\trelease/tools/verify-release-plan.sh\nM\trelease/tools/tests/test_verify_release_plan.sh\nM\trelease/references/pipeline/stage-04-planning.md\n' > "$SEAMD6848/mixed.tsv"
printf 'M\trelease/tools/verify-release-plan.sh\nM\trelease/tools/tests/test_verify_release_plan.sh\n' > "$SEAMD6848/clean.tsv"
: > "$SEAMD6848/empty.tsv"
# g17_seam <tool> <fixture> <seam> — vrp_run's contract (VRP_JSON + VRP_RC in the
# CURRENT shell), with the delivered set read from a test seam instead of git.
g17_seam() {
  set +e
  VRP_JSON="$("$1" --format=json --root "$REPO_ROOT" --fcm-diff-file "$3" "$REPO_ROOT/$2" 2>/dev/null)"
  VRP_RC=$?
  set -e
}
# g17_family <json> <id> — the family of one record, read from the record's own line.
g17_family() {
  local line v
  line="$(grep -F "\"id\":\"$2\"" <<<"$1" || true)"
  v="$(sed -n 's/.*"family":"\([a-z-]*\)".*/\1/p' <<<"$line")"
  printf '%s' "${v%%$'\n'*}"
}
# fv17 <json> <id> — "family/verdict"; reads "/" for an absent record, which no arm expects.
fv17() { printf '%s/%s' "$(g17_family "$1" "$2")" "$(g13_verdict "$1" "$2")"; }
# g17_has <json> <id> <text> — TRUE only when the record's observed text carries <text>.
g17_has() { case "$(g13_observed "$1" "$2")" in *"$3"*) return 0 ;; *) return 1 ;; esac; }
# g17_names <json> <id> <word>... — TRUE when the record's observed text carries any <word>.
g17_names() { local j="$1" i="$2" w; shift 2; for w in "$@"; do g17_has "$j" "$i" "$w" && return 0; done; return 1; }
# m17 <label> <stem> <sites> <sed-expr>... — publish the mutant in MUT_PATH, count the
# lines it changed (a substitution never adds or removes a line), and set MUT_TOOK
# only when it applied at exactly <sites> lines.
m17() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD6848/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

g17_seam "$VERIFY" "$FIX_SCOPE" "$SEAMD6848/mixed.tsv"; J17M="$VRP_JSON"; RC17M="$VRP_RC"
vrp_run "$VERIFY" "$FIX_UNRUN"; J17U="$VRP_JSON"; RC17U="$VRP_RC"
E17U="$("$VERIFY" --format=json --root "$REPO_ROOT" "$REPO_ROOT/$FIX_UNRUN" 2>&1 >/dev/null || true)"

# --- G17-0: DENOMINATOR FIRST — both fixtures still declare their rows, and every one emits. ---
G17_SROWS="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_SCOPE" || true)"
G17_UROWS="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_UNRUN" || true)"
G17_UCIAC="$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_UNRUN" || true)"
[ "${G17_SROWS:-0}" -eq 13 ] && [ "${G17_UROWS:-0}" -eq 10 ] && [ "${G17_UCIAC:-0}" -eq 4 ] \
   && [ "$(acs_of "$J17M")" = "13" ] && [ "$(acs_of "$J17U")" = "10" ] && [ "$(ciacs_of "$J17U")" = "4" ] \
  && ok "G17-0 SENSITIVITY — the scope fixture declares and emits 13 rows, and the unrunnable fixture 10 rows and 4 CIACs (the arms below grade real records)" \
  || bad "G17-0 declared scope=${G17_SROWS:-0} unrunnable=${G17_UROWS:-0}+${G17_UCIAC:-0}, emitted $(acs_of "$J17M") and $(acs_of "$J17U")+$(ciacs_of "$J17U") (expected 13 and 10+4)"

# --- V6848-AC1: a scope assertion dispatches to its own family and executes; a failing one FAILs. ---
G17_A=1
for g17a in AC-1 AC-2 AC-5; do
  { [ "$(fv17 "$J17M" "$g17a")" = scope/PASS ] && [ "$(g13_observed "$J17M" "$g17a")" = "scope count=0 (== 0) over 3 changed path(s) in the release diff" ]; } || G17_A=0
done
[ "$G17_A" = 1 ] \
  && ok "V6848-AC1 a — a scope assertion dispatches to the scope family and executes: AC-1, AC-2 (an exclusion) and AC-5 (a glob) read count=0 (== 0) over the 3 changed paths" \
  || bad "V6848-AC1 a — AC-1 $(fv17 "$J17M" AC-1) '$(g13_observed "$J17M" AC-1)'; AC-2 $(fv17 "$J17M" AC-2); AC-5 $(fv17 "$J17M" AC-5)"
[ "$(fv17 "$J17M" AC-3)" = scope/PASS ] && g17_has "$J17M" AC-3 "scope count=2 (== 2) over 3 changed path(s)" \
  && ok "V6848-AC1 b CONTROL — the same instrument reaches the changed paths: AC-3 reads count=2 (== 2)" \
  || bad "V6848-AC1 b — AC-3 $(fv17 "$J17M" AC-3) '$(g13_observed "$J17M" AC-3)'"
[ "$(fv17 "$J17M" AC-4)" = scope/FAIL ] && g17_has "$J17M" AC-4 "scope count=1 (wanted == 0)" \
   && g17_has "$J17M" AC-4 "release/references/pipeline/stage-04-planning.md" && [ "$RC17M" -eq 3 ] \
  && ok "V6848-AC1 c CONTROL — a violated scope assertion FAILs, naming the path that broke it, and the plan exits 3: the family is not inert" \
  || bad "V6848-AC1 c — AC-4 $(fv17 "$J17M" AC-4) '$(g13_observed "$J17M" AC-4)', rc $RC17M"
G17_D=1
for g17a in AC-6 AC-7 AC-8; do
  { [ "$(g13_verdict "$J17M" "$g17a")" = UNRUNNABLE ] && g17_has "$J17M" "$g17a" "tool-invocation-outside-executor-allowlist:git "; } || G17_D=0
done
[ "$G17_D" = 1 ] \
  && ok "V6848-AC1 d — a pipeline, a pinned range and a comparator-less git diff are outside the grammar: each reads UNRUNNABLE naming git, never PASS" \
  || bad "V6848-AC1 d — AC-6 $(fv17 "$J17M" AC-6), AC-7 $(fv17 "$J17M" AC-7), AC-8 $(fv17 "$J17M" AC-8)"
g17_seam "$VERIFY" "$FIX_SCOPE" "$SEAMD6848/empty.tsv"; J17E="$VRP_JSON"
G17_E=1
for g17a in AC-1 AC-2 AC-3 AC-4 AC-5; do
  { [ "$(fv17 "$J17E" "$g17a")" = scope/UNRUNNABLE ] && g17_has "$J17E" "$g17a" "scope-diff-empty"; } || G17_E=0
done
[ "$G17_E" = 1 ] && [ "$(grep -c '"family":"scope".*"verdict":"PASS"' <<<"$J17E" || true)" = "0" ] \
  && ok "V6848-AC1 e — an empty release diff is vacuous, never a pass: AC-1..AC-5 read UNRUNNABLE scope-diff-empty, and no scope row PASSes" \
  || bad "V6848-AC1 e — AC-1 $(fv17 "$J17E" AC-1) '$(g13_observed "$J17E" AC-1)'; scope PASS records: $(grep -c '"family":"scope".*"verdict":"PASS"' <<<"$J17E" || true)"
mkdir -p "$SEAMD6848/live/release/releases/plans"
cp "$REPO_ROOT/$FIX_SCOPE" "$SEAMD6848/live/release/releases/plans/p.md"
set +e
J17L="$("$VERIFY" --format=json --root "$REPO_ROOT" --fcm-diff-file "$SEAMD6848/mixed.tsv" "$SEAMD6848/live/release/releases/plans/p.md" 2>/dev/null)"
set -e
[ "$(fv17 "$J17L" AC-1)" = scope/ERROR ] && g17_has "$J17L" AC-1 "scope-fixture-mode-on-live-plan" \
  && ok "V6848-AC1 f — the test seam is refused against a plan under release/releases/plans/: a real release is never graded on an authored diff (ERROR)" \
  || bad "V6848-AC1 f — AC-1 on a live-plan path with the seam: $(fv17 "$J17L" AC-1) '$(g13_observed "$J17L" AC-1)'"

# --- V6848-AC1 g: NON-SYNTHETIC — a real commit's diff, through the same fixed git call. ---
# 6fea3536 changed 4 paths: the executor, the suite and two new fixtures. The arm reads
# the delivered set git reports for that one commit, so it grades the family's git path
# rather than the seam. An unreachable commit (a shallow clone, or a tree that is not a
# repository) degrades to a stated skip plus the honest reading, never a false pass.
cat > "$SEAMD6848/real.md" <<'EOF'
# vTEST Release Plan — a scope assertion over a real commit's diff (G17)

## Verification Plan

**#983 — the scope family on a real diff**

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `git diff --name-only origin/main...HEAD -- release/tools/verify-release-plan.sh` expect 1 | PASS: the commit changed the executor |
| AC-2 | `git diff --name-only origin/main...HEAD -- release/tools/tests/` expect 0 | FAIL: the commit changed 3 paths under tests/ |
EOF
set +e
J17G="$("$VERIFY" --format=json --root "$REPO_ROOT" --merge-base '6fea3536^' --head 6fea3536 "$SEAMD6848/real.md" 2>/dev/null)"
set -e
if git -C "$REPO_ROOT" cat-file -e '6fea3536^{commit}' 2>/dev/null; then
  [ "$(fv17 "$J17G" AC-1)" = scope/PASS ] && g17_has "$J17G" AC-1 "scope count=1 (== 1) over 4 changed path(s)" \
     && [ "$(fv17 "$J17G" AC-2)" = scope/FAIL ] && g17_has "$J17G" AC-2 "scope count=3 (wanted == 0) over 4 changed path(s)" \
    && ok "V6848-AC1 g NON-SYNTHETIC — over a real commit's diff the family reads count=1 (== 1) and FAILs count=3 (wanted == 0), through the fixed git call" \
    || bad "V6848-AC1 g — AC-1 $(fv17 "$J17G" AC-1) '$(g13_observed "$J17G" AC-1)'; AC-2 $(fv17 "$J17G" AC-2) '$(g13_observed "$J17G" AC-2)'"
else
  [ "$(fv17 "$J17G" AC-1)" = scope/UNRUNNABLE ] && g17_has "$J17G" AC-1 "scope-diff-unresolvable" \
     && [ "$(fv17 "$J17G" AC-2)" = scope/UNRUNNABLE ] \
    && ok "V6848-AC1 g SKIP — historical-commit-unreachable (a shallow clone, or not a repository): both rows read UNRUNNABLE scope-diff-unresolvable, degraded honestly, not passed" \
    || bad "V6848-AC1 g — the commit is unreachable, yet AC-1 $(fv17 "$J17G" AC-1) '$(g13_observed "$J17G" AC-1)'; AC-2 $(fv17 "$J17G" AC-2)"
fi

# --- V6848-AC1 h: the three guards, each on its own row (D23); the third is scoped to == and <=. ---
[ "$(fv17 "$J17M" AC-9)" = scope/UNRUNNABLE ] && g17_has "$J17M" AC-9 "scope-comparator-ambiguous" \
  && ok "V6848-AC1 h1 — two comparators that disagree grade the assertion on neither: UNRUNNABLE scope-comparator-ambiguous" \
  || bad "V6848-AC1 h1 — AC-9 $(fv17 "$J17M" AC-9) '$(g13_observed "$J17M" AC-9)'"
[ "$(fv17 "$J17M" AC-10)" = scope/UNRUNNABLE ] && g17_has "$J17M" AC-10 "scope-pathspec-placeholder:<skill-dir>" \
  && ok "V6848-AC1 h2 — a placeholder pathspec names no path: UNRUNNABLE scope-pathspec-placeholder" \
  || bad "V6848-AC1 h2 — AC-10 $(fv17 "$J17M" AC-10) '$(g13_observed "$J17M" AC-10)'"
[ "$(fv17 "$J17M" AC-11)" = scope/UNRUNNABLE ] && g17_has "$J17M" AC-11 "scope-pathspec-selects-nothing:core/skils/" \
  && ok "V6848-AC1 h3 — an expect-0 pathspec that selects no existing and no delivered path is vacuous: UNRUNNABLE scope-pathspec-selects-nothing" \
  || bad "V6848-AC1 h3 — AC-11 $(fv17 "$J17M" AC-11) '$(g13_observed "$J17M" AC-11)'"
[ "$(fv17 "$J17M" AC-12)" = scope/PASS ] && g17_has "$J17M" AC-12 "scope count=0 (>= 0)" \
  && ok "V6848-AC1 h4 CONTROL — the selects-nothing guard reads only an == or <= assertion: the same pathspec under at least 0 is graded" \
  || bad "V6848-AC1 h4 — AC-12 $(fv17 "$J17M" AC-12) '$(g13_observed "$J17M" AC-12)'"
# --- V6848-AC1 i: the partition's partial rule reaches the scope family too (D37). ---
[ -n "$PARTIAL_SLOT" ] && [ "$(g13_verdict "$J17M" AC-13)" = "$PARTIAL_SLOT" ] && [ "$PARTIAL_SLOT" != PASS ] \
   && g17_has "$J17M" AC-13 "limb 1 git PASS scope count=0 (== 0)" && g17_has "$J17M" AC-13 "limb 2 python3 did not run (outside the verb set)" \
  && ok "V6848-AC1 i — a scope assertion beside a command that did not run reads the can't-run slot ($PARTIAL_SLOT), naming the command that ran and the one that did not" \
  || bad "V6848-AC1 i — AC-13 $(fv17 "$J17M" AC-13) '$(g13_observed "$J17M" AC-13)'"

# --- V6848-AC2: a method this executor cannot run is UNRUNNABLE, naming a tool it invokes. ---
[ "$(fv17 "$J17U" AC-1)" = unrunnable/UNRUNNABLE ] && g17_has "$J17U" AC-1 "tool-invocation-outside-executor-allowlist:awk " \
  && ok "V6848-AC2 a — an awk method with no family keyword reaches the residual step and reads UNRUNNABLE naming awk, never PASS" \
  || bad "V6848-AC2 a — AC-1 $(fv17 "$J17U" AC-1) '$(g13_observed "$J17U" AC-1)'"
{ [ "$(fv17 "$J17U" AC-2)" = per-issue/UNRUNNABLE ] && g17_has "$J17U" AC-2 "allowlist:awk " \
  && [ "$(g13_verdict "$J17U" AC-3)" = UNRUNNABLE ] && g17_has "$J17U" AC-3 "allowlist:python3 " \
  && [ "$(fv17 "$J17U" CIAC-1)" = integration/UNRUNNABLE ] && g17_has "$J17U" CIAC-1 "allowlist:python3 " \
  && [ "$(fv17 "$J17U" AC-5)" = per-issue/UNRUNNABLE ] && g17_has "$J17U" AC-5 "allowlist:bash "; } \
  && ok "V6848-AC2 b — every route declines at the one decline point: awk with a keyword, an interpreter, the cross-issue handler, and the tool after an identifier (bash, not G-CL)" \
  || bad "V6848-AC2 b — AC-2 $(fv17 "$J17U" AC-2); AC-3 $(fv17 "$J17U" AC-3) '$(g13_observed "$J17U" AC-3)'; CIAC-1 $(fv17 "$J17U" CIAC-1); AC-5 $(fv17 "$J17U" AC-5) '$(g13_observed "$J17U" AC-5)'"
[ "$(fv17 "$J17U" AC-4)" = per-issue/SKIP ] && [ "$(g13_observed "$J17U" AC-4)" = "no-executable-command-in-method" ] \
   && ! g17_names "$J17U" AC-4 PARSE-07 PARSE-12a PARSE-14a PMO_SCOPE_GUARD_ROOT G-CL _pmo status \
  && ok "V6848-AC2 c — identifiers are never named as a tool: a method made only of labels is a method with no command" \
  || bad "V6848-AC2 c — AC-4 $(fv17 "$J17U" AC-4) '$(g13_observed "$J17U" AC-4)'"
[ "$(fv17 "$J17U" CIAC-2)" = integration/SKIP ] && [ "$(g13_observed "$J17U" CIAC-2)" = "documented-decision-method (no runnable command)" ] \
  && ok "V6848-AC2 d — prose around an identifier is never run as a bare command: CIAC-2 is a documented decision, not executed" \
  || bad "V6848-AC2 d — CIAC-2 $(fv17 "$J17U" CIAC-2) '$(g13_observed "$J17U" CIAC-2)'"
[ "$(fv17 "$J17U" AC-6)" = per-issue/PASS ] && [ "$(fv17 "$J17U" CIAC-3)" = integration/PASS ] \
  && ok "V6848-AC2 e CONTROL — a runnable probe still executes in both loops (AC-6, CIAC-3)" \
  || bad "V6848-AC2 e — AC-6 $(fv17 "$J17U" AC-6), CIAC-3 $(fv17 "$J17U" CIAC-3)"
# f — THE COMMAND-SHAPE TEST, unit by unit: a tool is named only from an invocation-shaped span.
G17_F=1
t_sit17() { [ "$(span_invokes_tool "$1" "${3:-}" 2>/dev/null || true)" = "$2" ] || { G17_F=0; printf '       span_invokes_tool mismatch: [%s] -> [%s], wanted [%s]\n' "$1" "$(span_invokes_tool "$1" "${3:-}" 2>/dev/null || true)" "$2"; }; }
for g17s in PARSE-07 PARSE-12a PARSE-14a PMO_SCOPE_GUARD_ROOT G-CL _pmo status PORTFOLIO.md 539c4440 resolve_check_mode main warn '../x.sh' case source set 'core/hooks/block-destructive.sh' 'grep -c x f'; do
  t_sit17 "$g17s" ''
done
t_sit17 "awk 'END{print NR}' core/CLAUDE.md.template" awk
t_sit17 'python3' python3
t_sit17 'python3 release/tools/check-adr-numbers.py' python3
t_sit17 'release/tools/automated-closeout.sh --self-test' automated-closeout.sh
t_sit17 './qa.sh --quick' qa.sh
t_sit17 'set -u' set
t_sit17 'case' '' whole
t_sit17 'release/tools/x.sh' x.sh whole
[ "$G17_F" = 1 ] \
  && ok "V6848-AC2 f — the command-shape test: 19 identifiers and mentions name nothing (labels, a file name, a hash, a keyword or builtin with no argument, a script path mentioned in prose, an allowlisted command); 7 invocation-shaped spans name their tool" \
  || bad "V6848-AC2 f — span_invokes_tool departs from a pinned case (above)"
# g — the roll-up counts UNRUNNABLE in both presenters, and the five counters sum to the records.
G17_MD="$("$VERIFY" --format=md --root "$REPO_ROOT" "$REPO_ROOT/$FIX_UNRUN" 2>/dev/null || true)"
G17_RP="$(sed -n 's/.*"rollup": {"pass": \([0-9]*\), "fail": \([0-9]*\), "skip": \([0-9]*\), "unrunnable": \([0-9]*\), "error": \([0-9]*\).*/\1 \2 \3 \4 \5/p' <<<"$J17U")"
G17_U="$(count_verdict "$J17U" UNRUNNABLE)"
G17_SUM="$(awk '{ print $1 + $2 + $3 + $4 + $5 }' <<<"${G17_RP:-x}")"
[ "$G17_U" = "8" ] && [ "$(awk '{ print $4 }' <<<"${G17_RP:-x}")" = "8" ] && [ "$G17_SUM" = "$(g13_records "$J17U")" ] \
   && [ "$(grep -c -F '/ 8 UNRUNNABLE /' <<<"$G17_MD" || true)" = "1" ] \
  && ok "V6848-AC2 g — UNRUNNABLE has its own counter: 8 records, 'unrunnable': 8 in JSON, '8 UNRUNNABLE' in the markdown roll-up, and the five counters sum to the $G17_SUM records emitted" \
  || bad "V6848-AC2 g — UNRUNNABLE records=$G17_U, JSON rollup [${G17_RP:-absent}] (sum $G17_SUM of $(g13_records "$J17U") records), md line: $(grep -F 'Verdict roll-up' <<<"$G17_MD" || true)"
[ "$RC17U" -eq 0 ] && grep -q -F 'UNRUNNABLE' <<<"$E17U" \
  && ok "V6848-AC2 h — UNRUNNABLE does not fail the run (exit 0) and is noted on stderr, so a clean exit is not read as every check having run" \
  || bad "V6848-AC2 h — rc $RC17U; stderr '${E17U:-<empty>}'"
{ [ -n "$(g13_verdict "$J17U" AC-7)" ] && [ "$(g13_verdict "$J17U" AC-7)" != UNRUNNABLE ] && ! g17_names "$J17U" AC-7 case source \
  && [ -n "$(g13_verdict "$J17U" AC-8)" ] && [ "$(g13_verdict "$J17U" AC-8)" != UNRUNNABLE ] && ! g17_names "$J17U" AC-8 block-destructive; } \
  && ok "V6848-AC2 i SPECIFICITY — a mention-only span never grades UNRUNNABLE: a keyword or field name with no argument, and a script path mentioned in prose, are not commands" \
  || bad "V6848-AC2 i — AC-7 $(fv17 "$J17U" AC-7) '$(g13_observed "$J17U" AC-7)'; AC-8 $(fv17 "$J17U" AC-8) '$(g13_observed "$J17U" AC-8)'"
# j — the RESIDUAL step keys on the same test: a mention-only row with no keyword is not
# UNRUNNABLE; a tool row with no keyword is (its control).
cat > "$SEAMD6848/resid.md" <<'EOF'
# vTEST Release Plan — the residual step keys on the command-shape test (G17)

## Verification Plan

**#984 — rows no keyword arm claims**

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | the hand-maintained `case` arms and the `core/hooks/block-destructive.sh` control stay in place | mentions only: not a command |
| AC-2 | `awk 'END{print NR}' core/CLAUDE.md.template` expect 4 | control: a tool the residual step names |
EOF
set +e
J17R="$("$VERIFY" --format=json --root "$REPO_ROOT" "$SEAMD6848/resid.md" 2>/dev/null)"
set -e
{ [ -n "$(g13_verdict "$J17R" AC-1)" ] && [ "$(g13_verdict "$J17R" AC-1)" != UNRUNNABLE ] && [ "$(g17_family "$J17R" AC-1)" != unrunnable ] \
  && [ "$(fv17 "$J17R" AC-2)" = unrunnable/UNRUNNABLE ]; } \
  && ok "V6848-AC2 j SPECIFICITY — the residual step keys on the command-shape test: a mention-only row no keyword claims is not UNRUNNABLE ($(fv17 "$J17R" AC-1)), and a tool row is (AC-2)" \
  || bad "V6848-AC2 j — AC-1 $(fv17 "$J17R" AC-1) '$(g13_observed "$J17R" AC-1)'; AC-2 $(fv17 "$J17R" AC-2)"
# k — INT-4: a runnable probe beside a tool, in either order and in either loop, reads the
# can't-run slot and names both commands; it is never PASS.
{ [ -n "$PARTIAL_SLOT" ] && [ "$PARTIAL_SLOT" != PASS ] \
  && [ "$(g13_verdict "$J17U" AC-9)" = "$PARTIAL_SLOT" ] && g17_has "$J17U" AC-9 "limb 1 grep PASS count=" && g17_has "$J17U" AC-9 "limb 2 awk did not run (outside the verb set)" \
  && [ "$(g13_verdict "$J17U" AC-10)" = "$PARTIAL_SLOT" ] && g17_has "$J17U" AC-10 "limb 1 awk did not run (outside the verb set); limb 2 grep PASS count=" \
  && [ "$(g13_verdict "$J17U" CIAC-4)" = "$PARTIAL_SLOT" ] && g17_has "$J17U" CIAC-4 "limb 2 awk did not run (outside the verb set)"; } \
  && ok "V6848-AC2 k — INT-4: a grep and an awk in one method read the can't-run slot ($PARTIAL_SLOT) in both orders and both loops, naming both commands; never PASS" \
  || bad "V6848-AC2 k — AC-9 $(fv17 "$J17U" AC-9) '$(g13_observed "$J17U" AC-9)'; AC-10 $(fv17 "$J17U" AC-10); CIAC-4 $(fv17 "$J17U" CIAC-4)"

# --- V6848-AC3: RUNNABLE_VERBS is unchanged — the plan row's literal, proved armed-red-then-revert. ---
G17_LIT="RUNNABLE_VERBS='grep test ls head wc cat'"
G17_L0="$(grep -c -F "$G17_LIT" "$VERIFY" || true)"
m17 "V6848-AC3 armed red" g17-ac3-verb-set-widened 1 "s/^RUNNABLE_VERBS='grep test ls head wc cat'\$/RUNNABLE_VERBS='grep test ls head wc cat awk git'/"
G17_L1="$(grep -c -F "$G17_LIT" "$MUT_PATH" || true)"
[ "$G17_L0" = "1" ] && [ "$MUT_TOOK" = 1 ] && [ "$G17_L1" = "0" ] \
  && ok "V6848-AC3 — RUNNABLE_VERBS is unchanged: the plan row's literal counts 1 in the shipped tool and 0 in a copy whose verb set is widened (armed red; the shipped tool is untouched)" \
  || bad "V6848-AC3 — the literal counts $G17_L0 in the shipped tool and ${G17_L1:-?} in the widened copy (expected 1 and 0)"

# --- V6848-AC4: a plan whose rows assert scope reaches a clean exit. ---
g17_seam "$VERIFY" "$FIX_SCOPE" "$SEAMD6848/clean.tsv"; J17C="$VRP_JSON"; RC17C="$VRP_RC"
G17_C=1
for g17a in AC-1 AC-2 AC-3 AC-4 AC-5; do [ "$(fv17 "$J17C" "$g17a")" = scope/PASS ] || G17_C=0; done
[ "$G17_C" = 1 ] && [ "$RC17C" -eq 0 ] && [ "$RC17M" -eq 3 ] \
  && ok "V6848-AC4 — on a release diff that honours every scope row the plan exits 0 (AC-1..AC-5 PASS); control: the mixed diff exits 3" \
  || bad "V6848-AC4 — clean rc $RC17C (AC-4 $(fv17 "$J17C" AC-4)); mixed rc $RC17M (expected 0 and 3)"

# --- SEEDED FAILURES. Each removes one observing step and names the answer it must move to. ---
m17 "V6848-AC2 M1" g17-m1-no-residual-step 1 's/^  if \[ -n "\$lead" \] && ! is_runnable_verb "\$lead"; then echo "unrunnable"; return; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_UNRUN"; JM17_1="$VRP_JSON"
  if mutant_ran "V6848-AC2 M1"; then
    [ "$(fv17 "$JM17_1" AC-1)" = per-issue/UNRUNNABLE ] && g17_has "$JM17_1" AC-1 "tool-invocation-outside-executor-allowlist:awk" \
      && ok "V6848-AC2 M1 detected — without the residual step an awk method with no keyword is no longer the unrunnable family's: it falls to the per-issue residual, whose handler declines the same tool (per-issue/UNRUNNABLE)" \
      || bad "V6848-AC2 M1 SURVIVED — AC-1 $(fv17 "$JM17_1" AC-1)"
  fi
fi
m17 "V6848-AC2 M2" g17-m2-decline-skips 1 's/"\$VERDICT_UNRUNNABLE" "tool-invocation-outside-executor-allowlist:\$tool/"$VERDICT_SKIP" "tool-invocation-outside-executor-allowlist:$tool/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_UNRUN"; JM17_2="$VRP_JSON"
  if mutant_ran "V6848-AC2 M2"; then
    [ "$(g13_verdict "$JM17_2" AC-1)" = SKIP ] && [ "$(g13_verdict "$JM17_2" CIAC-1)" = SKIP ] \
      && ok "V6848-AC2 M2 detected — a decline that reads SKIP is indistinguishable from a declared deferral again (AC-1, CIAC-1)" \
      || bad "V6848-AC2 M2 SURVIVED — AC-1 $(fv17 "$JM17_2" AC-1), CIAC-1 $(fv17 "$JM17_2" CIAC-1)"
  fi
fi
m17 "V6848-AC2 M3" g17-m3-no-identifier-guard 1 's/^  if \[ "\$identifier" -eq 1 \]; then return; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_UNRUN"; JM17_3="$VRP_JSON"
  if mutant_ran "V6848-AC2 M3"; then
    # The prose is then taken as a bare command: the handlers' refusal reads its
    # backticks as shell syntax (a substitution), and before that refusal the verb ran
    # and could not be read. Either way the documented decision is lost.
    case "$(g13_observed "$JM17_3" CIAC-2)" in "shell-operator:"*|*"matcher-exit-"*) G17_M3=1 ;; *) G17_M3=0 ;; esac
    [ "$G17_M3" = 1 ] && [ "$(g13_verdict "$JM17_3" CIAC-2)" != SKIP ] \
      && ok "V6848-AC2 M3 detected — without the identifier guard the prose that opens with 'grep' is taken as a bare command, not a documented decision ($(fv17 "$JM17_3" CIAC-2))" \
      || bad "V6848-AC2 M3 SURVIVED — CIAC-2 $(fv17 "$JM17_3" CIAC-2) '$(g13_observed "$JM17_3" CIAC-2)'"
  fi
fi
m17 "V6848-AC1 M5" g17-m5-no-exclusion 1 's/^      -\*\) if scope_pattern_matches "\$path" "\$\{s#-\}"; then return 1; fi ;;$/      -*) : ;;/'
if [ "$MUT_TOOK" = 1 ]; then
  g17_seam "$MUT_PATH" "$FIX_SCOPE" "$SEAMD6848/mixed.tsv"; JM17_5="$VRP_JSON"
  if mutant_ran "V6848-AC1 M5"; then
    [ "$(fv17 "$JM17_5" AC-2)" = scope/FAIL ] && g17_has "$JM17_5" AC-2 "scope count=3 (wanted == 0)" \
      && ok "V6848-AC1 M5 detected — with the exclusion a no-op, AC-2 counts every path and FAILs: the exclusion is observed" \
      || bad "V6848-AC1 M5 SURVIVED — AC-2 $(fv17 "$JM17_5" AC-2) '$(g13_observed "$JM17_5" AC-2)'"
  fi
fi
m17 "V6848-AC1 M6" g17-m6-empty-diff-passes 1 's/"\$VERDICT_UNRUNNABLE" "scope-diff-empty/"$VERDICT_PASS" "scope-diff-empty/'
if [ "$MUT_TOOK" = 1 ]; then
  g17_seam "$MUT_PATH" "$FIX_SCOPE" "$SEAMD6848/empty.tsv"; JM17_6="$VRP_JSON"
  if mutant_ran "V6848-AC1 M6"; then
    [ "$(fv17 "$JM17_6" AC-1)" = scope/PASS ] \
      && ok "V6848-AC1 M6 detected — an empty diff that reads PASS is caught: arm e sees a scope PASS on nothing" \
      || bad "V6848-AC1 M6 SURVIVED — AC-1 $(fv17 "$JM17_6" AC-1)"
  fi
fi
m17 "V6848-AC1 M7" g17-m7-whole-cell-comparator 1 's/^  cmpr="\$\(limb_comparator "\$method"\)"$/  cmpr="$(extract_threshold "$method")"/'
if [ "$MUT_TOOK" = 1 ]; then
  g17_seam "$MUT_PATH" "$FIX_SCOPE" "$SEAMD6848/mixed.tsv"; JM17_7="$VRP_JSON"
  if mutant_ran "V6848-AC1 M7"; then
    [ "$(fv17 "$JM17_7" AC-9)" = scope/PASS ] && g17_has "$JM17_7" AC-9 "scope count=1 (>= 1)" \
      && ok "V6848-AC1 M7 detected — read through the whole-cell priority reader, a comparator written for something else grades the violated null PASS: the ambiguity guard is what stops it" \
      || bad "V6848-AC1 M7 SURVIVED — AC-9 $(fv17 "$JM17_7" AC-9) '$(g13_observed "$JM17_7" AC-9)'"
  fi
fi
m17 "V6848-AC1 M8" g17-m8-placeholder-as-path 2 \
  's/out="\$\{out\}\?\$\{p\}"/out="${out}+${p}"/' \
  's/if ! scope_pathspec_selects "\$\{s#\+\}" "\$paths"; then/if false; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g17_seam "$MUT_PATH" "$FIX_SCOPE" "$SEAMD6848/mixed.tsv"; JM17_8="$VRP_JSON"
  if mutant_ran "V6848-AC1 M8"; then
    [ "$(fv17 "$JM17_8" AC-10)" = scope/PASS ] && g17_has "$JM17_8" AC-10 "scope count=0 (== 0)" \
      && ok "V6848-AC1 M8 detected — a placeholder read as a literal path matches nothing and its expect 0 PASSes: the placeholder refusal is observed" \
      || bad "V6848-AC1 M8 SURVIVED — AC-10 $(fv17 "$JM17_8" AC-10) '$(g13_observed "$JM17_8" AC-10)'"
  fi
fi
m17 "V6848-AC1 M9" g17-m9-no-selects-nothing-guard 1 's/if ! scope_pathspec_selects "\$\{s#\+\}" "\$paths"; then/if false; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g17_seam "$MUT_PATH" "$FIX_SCOPE" "$SEAMD6848/mixed.tsv"; JM17_9="$VRP_JSON"
  if mutant_ran "V6848-AC1 M9"; then
    [ "$(fv17 "$JM17_9" AC-11)" = scope/PASS ] && g17_has "$JM17_9" AC-11 "scope count=0 (== 0)" \
      && ok "V6848-AC1 M9 detected — without the selects-nothing guard a typo'd pathspec makes 'nothing changed there' PASS" \
      || bad "V6848-AC1 M9 SURVIVED — AC-11 $(fv17 "$JM17_9" AC-11) '$(g13_observed "$JM17_9" AC-11)'"
  fi
fi
rm -rf "$MUTD6848" "$SEAMD6848"

# ===========================================================================
# G18 — THE DEPLOY-CHECK ORACLE IS REACHED BY DECLARATION, NEVER BY PROSE
#       (V6893-AC2, V6893-AC3, V6893-AC4: #6893's round 2, landed in #6848's
#       slice; V6848-AC2 for the handlers' shell-operator refusal).
#
# deploy.sh --check grades by its exit status alone, which reads nothing a row
# asserts, so its verdict is the row's only when the row's designated command IS
# that check, written as a backticked span: an optional bash, the oracle's own path
# or the root shim, and --check as the only argument. A prose word, a
# --check-<mode> run, a pipeline led by the invocation, another file named
# deploy.sh, or the check beside another command routes no row there, and such a
# row takes the outcome its own command earns. An integration keyword still comes
# first, and a runnable probe outranks the route. A declared row that also names
# another command reads the can't-run slot when the check passes and FAIL when it
# fails. A designated command carrying shell syntax outside quotes is not run: it
# reads UNRUNNABLE, naming the operator. A command-less row the route releases is
# asserted only to leave the oracle and never PASS: it read the unclassified ERROR
# until the per-issue residual landed, and reads its named SKIP from then on.
#
# The plan is written into two temp stub roots, one whose deploy check exits 0 and
# one whose check exits 1 (the FAIL limb). No record read here carries a brace, so
# the shared readers see each one, and every negated assertion first requires its
# record. Each seeded failure is proved to apply at exactly its sites, and only one
# that took is graded.
# ===========================================================================
echo
echo "G18 — #6893 round 2: the deploy-check oracle is reached by declaration, never by prose (V6893-AC2/AC3/AC4, V6848-AC2)"
G18STUB="$(mktemp -d -t verify-plan-6893b-stub.XXXXXX)"; G18FAIL="$(mktemp -d -t verify-plan-6893b-fail.XXXXXX)"; MUTD45="$(mktemp -d -t verify-plan-6893b-mut.XXXXXX)"
for g18d in "$G18STUB" "$G18FAIL"; do
  mkdir -p "$g18d/core/deploy" "$g18d/release/tools" "$g18d/plan"
  cp "$VERIFY" "$g18d/release/tools/"
done
printf '#!/usr/bin/env bash\nexit 0\n' > "$G18STUB/core/deploy/deploy.sh"; chmod +x "$G18STUB/core/deploy/deploy.sh"
printf '#!/usr/bin/env bash\nexit 1\n' > "$G18FAIL/core/deploy/deploy.sh"; chmod +x "$G18FAIL/core/deploy/deploy.sh"
cat > "$G18STUB/plan/p.md" <<'EOF'
# vTEST Release Plan — the deploy-check oracle is reached by declaration, never by prose (G18)

## Verification Plan

**#970 — a row the deploy check does not grade never reaches it**

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | the other arms stay byte-identical: unchanged | no command: not the oracle |
| AC-2 | the two digests are byte-equivalent across the rebuild | no command: not the oracle |
| AC-3 | the `release-hub` package stays unchanged after the rebuild | a mention is not a command |
| AC-4 | `bash core/deploy/deploy.sh --check-package-freshness` exits 0 | a different check: UNRUNNABLE |
| AC-5 | `python3 release/tools/check-adr-numbers.py` reports the numbering unchanged | another tool: UNRUNNABLE |
| AC-6 | `python3 release/tools/check-adr-numbers.py` grades this; `bash core/deploy/deploy.sh --check` does not | the designated command is python3 |
| AC-7 | `bash core/deploy/deploy.sh --check 2>&1 \| grep -c leak` expect 0 | a pipeline is not the invocation |
| AC-8 | run deploy.sh --check and read the mirror section | prose is not a declaration |
| AC-9 | `./deploy.sh --deploy` after merge, then `./deploy.sh --check` | the designated command deploys |
| AC-17 | `bash release/tools/tests/fixtures/structural-move/deploy.sh --check` | another file named deploy.sh is not the oracle |

**#971 — a row whose command is the deploy check keeps its route**

| AC | Verification method | Expected result |
|---|---|---|
| AC-10 | `bash core/deploy/deploy.sh --check` | sync, graded by the oracle |
| AC-11 | `core/deploy/deploy.sh --check` Check 14 over the changed files | sync, graded by the oracle |
| AC-12 | Run `./deploy.sh --check` on the branch | sync, graded by the oracle |
| AC-13 | `deploy.sh --check`: the other arms stay byte-identical, unchanged | regression, graded by the oracle |
| AC-14 | `bash core/deploy/deploy.sh --check`; `python3 release/tools/check-adr-numbers.py` | sync: the declared command is first, and the other did not run |
| AC-15 | `grep -c -F 'RUNNABLE_VERBS=' release/tools/verify-release-plan.sh` at least 1, then `bash core/deploy/deploy.sh --check` | per-issue: the probe outranks the route |
| AC-16 | the recorded decision, read for the cross-issue integration; `bash core/deploy/deploy.sh --check` | integration: that arm still comes first |

**#972 — a designated command carrying shell syntax is not run**

| AC | Verification method | Expected result |
|---|---|---|
| AC-18 | `ls release/tools \| wc -l` present | UNRUNNABLE, naming the pipe |
| AC-19 | `grep -c -F '\|' release/tools/verify-release-plan.sh` present | a quoted operator character is literal: the probe runs |
| AC-20 | `grep -c -F RUNNABLE_VERBS release/tools/verify-release-plan.sh > out.txt` present | UNRUNNABLE, naming the redirect |
| AC-21 | `ls release/tools \| wc -l` at least 1, and `grep -c -F RUNNABLE_VERBS release/tools/verify-release-plan.sh` at least 1 | the designated command is not run: never a pass |

## Cross-Issue Acceptance Criteria

- [ ] **CIAC-1 (#972 × #973 on `fixture`):** a pipeline in the cross-issue handler. *Method:* `ls release/tools | wc -l` at least 1.
EOF
cp "$G18STUB/plan/p.md" "$G18FAIL/plan/p.md"
# g18_run <tool> [<root>] — sets VRP_JSON + VRP_RC in the CURRENT shell (vrp_run's contract).
g18_run() { local r="${2:-$G18STUB}"; set +e; VRP_JSON="$("$1" --format=json --root "$r" "$r/plan/p.md" 2>/dev/null)"; VRP_RC=$?; set -e; }
# fv18 <json> <id> — "family/verdict"; reads "/" for an absent record, which no arm expects.
fv18() { printf '%s/%s' "$(family_of "$1" "$2")" "$(verdict_of "$1" "$2")"; }
# not_oracle <json> <id> — TRUE only when the record is PRESENT and its family is neither sync nor regression.
not_oracle() { case "$(family_of "$1" "$2")" in ''|sync|regression) return 1 ;; *) return 0 ;; esac; }
# g18_has <json> <id> <text> — TRUE only when the record's observed text carries <text>.
g18_has() { case "$(observed_of "$1" "$2")" in *"$3"*) return 0 ;; *) return 1 ;; esac; }
# m18 <label> <stem> <sites> <sed-expr>... — the suite's mutate-and-prove shape, sites counted.
m18() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD45/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}
# The slot's value, derived from its one binding line (G16's derivation, restated here
# so this group stands on its own).
G18_SLOT="$(sed -n 's/^readonly VERDICT_PARTIAL_SLOT="\$VERDICT_\([A-Z]*\)".*/\1/p' "$VERIFY")"

g18_run "$VERIFY"; JD="$VRP_JSON"
# --- G18-0: DENOMINATOR FIRST — every stub-plan row and the CIAC emit. ---
[ "$(acs_of "$JD")" = "21" ] && [ "$(ciacs_of "$JD")" = "1" ] \
  && ok "G18-0 SENSITIVITY — all 21 stub-plan rows and the CIAC emit (the arms below grade real records)" \
  || bad "G18-0 expected 21 AC records and 1 CIAC, got $(acs_of "$JD") and $(ciacs_of "$JD")"

# --- V6893-AC2 D45-a: a row with no command is not the oracle's, and never PASS. ---
for a in AC-1 AC-2 AC-3 AC-8; do
  if not_oracle "$JD" "$a" && [ "$(verdict_of "$JD" "$a")" != PASS ] \
     && case "$(observed_of "$JD" "$a")" in "no-executable-command-in-method"|"unclassified-method"*) true ;; *) false ;; esac; then
    ok "V6893-AC2 D45-a — $a (no command) is not the oracle's and reads no verdict it did not earn ($(fv18 "$JD" "$a"))"
  else
    bad "V6893-AC2 D45-a — $a got $(fv18 "$JD" "$a") '$(observed_of "$JD" "$a")'"
  fi
done
# --- V6893-AC2 D45-bc: a row whose designated command is another command takes that command's outcome. ---
for pr in AC-4:bash AC-5:python3 AC-6:python3 AC-9:deploy.sh AC-17:bash; do a="${pr%%:*}"; tl="${pr#*:}"
  if not_oracle "$JD" "$a" && [ "$(verdict_of "$JD" "$a")" = UNRUNNABLE ] && g18_has "$JD" "$a" "allowlist:$tl "; then
    ok "V6893-AC2 D45-bc — $a is UNRUNNABLE naming $tl, never the oracle's verdict"
  else
    bad "V6893-AC2 D45-bc — $a got $(fv18 "$JD" "$a") '$(observed_of "$JD" "$a")'"
  fi
done
not_oracle "$JD" AC-7 && [ "$(verdict_of "$JD" AC-7)" = UNRUNNABLE ] \
  && ok "V6893-AC2 D45-bc — a pipeline led by the invocation is not the invocation ($(fv18 "$JD" AC-7))" \
  || bad "V6893-AC2 D45-bc — AC-7 got $(fv18 "$JD" AC-7) '$(observed_of "$JD" AC-7)'"

# --- V6893-AC3 D45-d/e/f: the declared route keeps its rows; a probe and an integration keyword come first. ---
G_OK=1
for a in AC-10 AC-11 AC-12; do [ "$(fv18 "$JD" "$a")" = sync/PASS ] || G_OK=0; done
[ "$(fv18 "$JD" AC-13)" = regression/PASS ] || G_OK=0
[ "$(family_of "$JD" AC-14)" = sync ] || G_OK=0
case "$(observed_of "$JD" AC-10)" in "deploy --check clean"*) : ;; *) G_OK=0 ;; esac
[ "$G_OK" = 1 ] \
  && ok "V6893-AC3 D45-d — a row whose command IS deploy.sh --check keeps the oracle in every spelling (regression by word)" \
  || bad "V6893-AC3 D45-d — the declared route moved: $(fv18 "$JD" AC-10) $(fv18 "$JD" AC-11) $(fv18 "$JD" AC-12) $(fv18 "$JD" AC-13) $(fv18 "$JD" AC-14)"
case "$(observed_of "$JD" AC-15)" in "deploy --check"*) P15=0 ;; *) P15=1 ;; esac
[ "$(family_of "$JD" AC-15)" = per-issue ] && [ "$P15" = 1 ] \
  && ok "V6893-AC3 D45-e — a runnable probe still outranks the declared route" \
  || bad "V6893-AC3 D45-e — AC-15 got $(fv18 "$JD" AC-15) '$(observed_of "$JD" AC-15)'"
[ "$(family_of "$JD" AC-16)" = integration ] \
  && ok "V6893-AC3 D45-f — an integration keyword still comes first: no row moves INTO the oracle" \
  || bad "V6893-AC3 D45-f — AC-16 got $(fv18 "$JD" AC-16)"

# --- V6893-AC2 D52: a declared row naming another command reads the slot on a PASS, and FAIL stands. ---
[ -n "$G18_SLOT" ] && [ "$G18_SLOT" != PASS ] && [ "$(fv18 "$JD" AC-14)" = "sync/$G18_SLOT" ] \
   && g18_has "$JD" AC-14 "limb 1 bash PASS deploy --check clean" && g18_has "$JD" AC-14 "limb 2 python3 did not run (outside the verb set)" \
  && ok "V6893-AC2 D52 — a declared deploy check beside another command: the check passes, the other command did not run, so the row reads the can't-run slot ($G18_SLOT), never PASS" \
  || bad "V6893-AC2 D52 — AC-14 $(fv18 "$JD" AC-14) '$(observed_of "$JD" AC-14)' (slot '$G18_SLOT')"
g18_run "$VERIFY" "$G18FAIL"; JDF="$VRP_JSON"
[ "$(fv18 "$JDF" AC-14)" = sync/FAIL ] && g18_has "$JDF" AC-14 "limb 2 python3 did not run (outside the verb set)" && [ "$(fv18 "$JDF" AC-10)" = sync/FAIL ] \
  && ok "V6893-AC2 D52 — when the declared check fails, the row FAILs (it still names the command that did not run); control: the one-command row FAILs too" \
  || bad "V6893-AC2 D52 — under a failing check AC-14 $(fv18 "$JDF" AC-14) '$(observed_of "$JDF" AC-14)', AC-10 $(fv18 "$JDF" AC-10)"

# --- V6848-AC2 refusal: a designated command carrying shell syntax outside quotes is not run. ---
[ "$(fv18 "$JD" AC-18)" = per-issue/UNRUNNABLE ] && g18_has "$JD" AC-18 "shell-operator:| " \
  && ok "V6848-AC2 refusal — a pipeline this executor would have run with the pipe as a literal argument is refused: UNRUNNABLE, naming the pipe" \
  || bad "V6848-AC2 refusal — AC-18 got $(fv18 "$JD" AC-18) '$(observed_of "$JD" AC-18)'"
[ "$(fv18 "$JD" AC-19)" = per-issue/ERROR ] && case "$(observed_of "$JD" AC-19)" in "count-without-comparator:grep (ran: count="[1-9]*) true ;; *) false ;; esac \
  && ok "V6848-AC2 refusal CONTROL — a quoted operator character is literal, so its probe runs and matches; it states no comparator, so the match is counted and not graded" \
  || bad "V6848-AC2 refusal CONTROL — AC-19 got $(fv18 "$JD" AC-19) '$(observed_of "$JD" AC-19)'"
[ "$(fv18 "$JD" AC-20)" = per-issue/UNRUNNABLE ] && g18_has "$JD" AC-20 "shell-operator:> " \
  && ok "V6848-AC2 refusal — a redirect is refused too: UNRUNNABLE, naming it" \
  || bad "V6848-AC2 refusal — AC-20 got $(fv18 "$JD" AC-20) '$(observed_of "$JD" AC-20)'"
[ "$(fv18 "$JD" AC-21)" = per-issue/UNRUNNABLE ] && g18_has "$JD" AC-21 "limbs run 0 of 2" && g18_has "$JD" AC-21 "shell-operator:|" \
  && ok "V6848-AC2 refusal — a designated command with a pipe is not run in a multi-command method either: no command ran, never PASS" \
  || bad "V6848-AC2 refusal — AC-21 got $(fv18 "$JD" AC-21) '$(observed_of "$JD" AC-21)'"
[ "$(fv18 "$JD" CIAC-1)" = integration/UNRUNNABLE ] && g18_has "$JD" CIAC-1 "shell-operator:|" \
  && ok "V6848-AC2 refusal — the cross-issue handler refuses it the same way" \
  || bad "V6848-AC2 refusal — CIAC-1 got $(fv18 "$JD" CIAC-1) '$(observed_of "$JD" CIAC-1)'"

# --- SEEDED FAILURES. Each reverts one limb and names the answer it must move to. ---
m18 "V6893-AC4 M5" gd-m5-prose-route-restored 1 's/^  if declares_deploy_check "\$raw_method"; then/  if declares_deploy_check "$raw_method" || case "$method" in *deploy*--check*|*byte-diff*|*byte-equivalent*|*unchanged*) true ;; *) false ;; esac; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g18_run "$MUT_PATH"; JM5="$VRP_JSON"
  if mutant_ran "V6893-AC4 M5"; then
    [ "$(fv18 "$JM5" AC-1)" = regression/PASS ] && [ "$(fv18 "$JM5" AC-4)" = sync/PASS ] \
      && ok "V6893-AC4 M5 detected — with the prose route restored, 'unchanged' and a --check-<mode> reach the oracle again" \
      || bad "V6893-AC4 M5 SURVIVED — AC-1 $(fv18 "$JM5" AC-1), AC-4 $(fv18 "$JM5" AC-4)"
  fi
fi
m18 "V6893-AC4 M6" gd-m6-mention-declares 1 's/^  \[ -n "\$cmd" \] && is_deploy_check_invocation "\$cmd"$/  case "$1" in *"deploy.sh --check"*) true ;; *) false ;; esac/'
if [ "$MUT_TOOK" = 1 ]; then
  g18_run "$MUT_PATH"; JM6="$VRP_JSON"
  if mutant_ran "V6893-AC4 M6"; then
    # Reaching the oracle at all is the defect: the partial rule then reads the row's
    # other command as not run, so the verdict is the slot rather than PASS.
    [ "$(family_of "$JM6" AC-6)" = sync ] \
      && ok "V6893-AC4 M6 detected — a mention beside another command must not declare the route: with it, AC-6 reaches the oracle ($(fv18 "$JM6" AC-6))" \
      || bad "V6893-AC4 M6 SURVIVED — AC-6 $(fv18 "$JM6" AC-6)"
  fi
fi
m18 "V6893-AC4 M7" gd-m7-check-prefix 1 's/^  \[ "\$arg" = --check \]$/  case "$arg" in --check*) true ;; *) false ;; esac/'
if [ "$MUT_TOOK" = 1 ]; then
  g18_run "$MUT_PATH"; JM7="$VRP_JSON"
  if mutant_ran "V6893-AC4 M7"; then
    [ "$(fv18 "$JM7" AC-4)" = sync/PASS ] \
      && ok "V6893-AC4 M7 detected — a --check-<mode> is a different check" \
      || bad "V6893-AC4 M7 SURVIVED — AC-4 $(fv18 "$JM7" AC-4)"
  fi
fi
m18 "V6848-AC2 M8" gd-m8-no-operator-refusal 2 's/if sop="\$\(span_shell_operator "\$cmd"\)"; then/if false; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g18_run "$MUT_PATH"; JM8="$VRP_JSON"
  if mutant_ran "V6848-AC2 M8"; then
    [ -n "$(verdict_of "$JM8" AC-18)" ] && ! g18_has "$JM8" AC-18 "shell-operator:" && [ "$(verdict_of "$JM8" AC-18)" != UNRUNNABLE ] \
       && ! g18_has "$JM8" CIAC-1 "shell-operator:" \
      && ok "V6848-AC2 M8 detected — without the handlers' refusal the pipeline runs with the pipe as a literal argument ($(fv18 "$JM8" AC-18)), in both handlers" \
      || bad "V6848-AC2 M8 SURVIVED — AC-18 $(fv18 "$JM8" AC-18) '$(observed_of "$JM8" AC-18)'; CIAC-1 '$(observed_of "$JM8" CIAC-1)'"
  fi
fi
m18 "V6893-AC2 M9" gd-m9-no-partial-rule 1 's/^  if \[ -n "\$method" \] && \[ "\$n" -ge 2 \]; then$/  if false; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g18_run "$MUT_PATH"; JM9="$VRP_JSON"
  if mutant_ran "V6893-AC2 M9"; then
    [ "$(fv18 "$JM9" AC-14)" = sync/PASS ] \
      && ok "V6893-AC2 M9 detected — without the partial rule a declared check beside a command that did not run PASSes again" \
      || bad "V6893-AC2 M9 SURVIVED — AC-14 $(fv18 "$JM9" AC-14)"
  fi
fi
rm -rf "$G18STUB" "$G18FAIL" "$MUTD45"

# ===========================================================================
# G19 — A ROW THIS EXECUTOR IS NOT THE RUNNER FOR IS A NAMED SKIP; ERROR IS KEPT FOR
#       A ROW IT TRIED TO EVALUATE AND COULD NOT; THE ROLL-UP STATES ITS POPULATION
#       (V6854-AC1, V6854-AC2, V6854-AC3, V6854-AC4).
#
# A row no family arm claims reaches the classifier's residual and is inspected by the
# per-issue handler: a method with no command reads SKIP no-executable-command-in-method,
# however it is worded, and the handler runs only a backticked span, so prose that merely
# opens with a verb is a named read, never a command. ERROR is kept for a row the
# executor tried to evaluate and could not, and what each allowlisted verb's result means
# is read from one per-verb table: exit 1 is a zero only for grep and test; a command
# naming no operand is refused before it runs, and a word spelled like a test primary
# names no operand only where a primary can stand; with no comparator, exit 0 is the claim
# only for test, a grep with its quiet flag and an ls naming files; wc's count is its first field. The roll-up
# states the records its counters span and the named split, and the markdown block
# shows every record it counts, a record with no issue value under (plan).
#
# Every record here is read from its own line (G13's g13_verdict and g13_observed,
# G17's g17_family), and every arm first requires the record it grades. A property that
# already held at this group's parent is proved armed-red-then-revert by its seeded
# failure. Each seeded failure is proved to apply at exactly the sites it names, and
# only one that took is graded.
# ===========================================================================
echo
echo "G19 — #6854: not this runner's job is a named SKIP, could-not-evaluate stays ERROR, and the roll-up states its population (V6854-AC1/AC2/AC3/AC4)"
MUTD6854="$(mktemp -d -t verify-plan-6854-mut.XXXXXX)"
FIX_NMR="release/tools/tests/fixtures/verify-plan-not-my-runner.md"
# fv19 <json> <id> — "family/verdict" from the record's own line; "/" for an absent record.
fv19() { printf '%s/%s' "$(g17_family "$1" "$2")" "$(g13_verdict "$1" "$2")"; }
# g19_has <json> <id> <text> — TRUE only when the record's observed text carries <text>.
g19_has() { case "$(g13_observed "$1" "$2")" in *"$3"*) return 0 ;; *) return 1 ;; esac; }
# g19_rows <md> — the table data rows the markdown block renders: every table line but a header.
g19_rows() { local n h; n="$(grep -c '^| ' <<<"$1" || true)"; h="$(grep -c -F '| Check | Family |' <<<"$1" || true)"; printf '%s' "$(( ${n:-0} - ${h:-0} ))"; }
# g19_line <md> — the markdown roll-up line.
g19_line() { grep -F '**Verdict roll-up:**' <<<"$1" || true; }
# g19_key <json> <key> — one numeric field of the JSON roll-up object.
g19_key() { sed -n "s/.*\"$2\": \([0-9][0-9]*\).*/\1/p" <<<"$(grep -F '"rollup":' <<<"$1" || true)"; }
# g19_md <tool> <fixture> — the markdown block, in G19MD.
g19_md() { set +e; G19MD="$("$1" --format=md --root "$REPO_ROOT" "$REPO_ROOT/$2" 2>/dev/null)"; set -e; }
# m19 <label> <stem> <sites> <sed-expr>... — m17's contract: the mutant in MUT_PATH, and
# MUT_TOOK only when it applied at exactly <sites> lines.
m19() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD6854/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

vrp_run "$VERIFY" "$FIX_NMR"; J19="$VRP_JSON"; RC19="$VRP_RC"
g19_md "$VERIFY" "$FIX_NMR"; MD19="$G19MD"
E19="$("$VERIFY" --format=json --root "$REPO_ROOT" "$REPO_ROOT/$FIX_NMR" 2>&1 >/dev/null || true)"
G19_LINE_WANT='**Verdict roll-up:** 5 PASS / 0 FAIL / 11 SKIP / 0 UNRUNNABLE / 11 ERROR over 27 record(s) (23 per-issue row(s), 2 cross-issue, 2 always-on) — not graded by this run: 11 SKIP (2 declared-deferred, 7 no command in method, 2 other) and 0 UNRUNNABLE; could not evaluate: 11 ERROR'

# --- G19-0: DENOMINATOR FIRST — the fixture still declares its rows, and every one emits. ---
G19_ROWS="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_NMR" || true)"
G19_CIAC="$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_NMR" || true)"
[ "${G19_ROWS:-0}" -eq 23 ] && [ "${G19_CIAC:-0}" -eq 2 ] && [ "$(acs_of "$J19")" = "23" ] && [ "$(ciacs_of "$J19")" = "2" ] \
  && ok "G19-0 SENSITIVITY — the fixture declares and emits 23 rows (AC-0..AC-22) and 2 CIACs (the arms below grade real records)" \
  || bad "G19-0 the fixture declares ${G19_ROWS:-0} rows and ${G19_CIAC:-0} CIACs, and emits $(acs_of "$J19") and $(ciacs_of "$J19") (expected 23 and 2)"

# --- V6854-AC1: a row this executor is not the runner for resolves to a named SKIP. ---
[ "$(fv19 "$J19" AC-1)" = deferred/SKIP ] && [ "$(fv19 "$J19" AC-2)" = deferred/SKIP ] \
   && [ "$(g13_observed "$J19" AC-1)" = declared-deferred ] && [ "$(g13_observed "$J19" AC-2)" = declared-deferred ] \
  && ok "V6854-AC1 a — a row the plan declares another runner's reads deferred/SKIP, in both spellings (AC-1 bracket, AC-2 phrase)" \
  || bad "V6854-AC1 a — AC-1 $(fv19 "$J19" AC-1), AC-2 $(fv19 "$J19" AC-2)"
G19_B=1
for g19a in AC-3 AC-4 AC-5; do
  { [ "$(fv19 "$J19" "$g19a")" = per-issue/SKIP ] && [ "$(g13_observed "$J19" "$g19a")" = no-executable-command-in-method ]; } || G19_B=0
done
[ "$G19_B" = 1 ] \
  && ok "V6854-AC1 b — a method no family claims and that names nothing to run (a judge-rubric read, a named read beside a path, a described behaviour) reads per-issue/SKIP no-executable-command-in-method, never ERROR" \
  || bad "V6854-AC1 b — AC-3 $(fv19 "$J19" AC-3) '$(g13_observed "$J19" AC-3)'; AC-4 $(fv19 "$J19" AC-4); AC-5 $(fv19 "$J19" AC-5)"
[ "$(fv19 "$J19" CIAC-1)" = integration/SKIP ] && g19_has "$J19" CIAC-1 "documented-decision-method" \
  && ok "V6854-AC1 c — a cross-issue criterion with nothing to run keeps its named SKIP (documented-decision-method)" \
  || bad "V6854-AC1 c — CIAC-1 $(fv19 "$J19" CIAC-1) '$(g13_observed "$J19" CIAC-1)'"
G19_D=1
for g19a in AC-18 AC-19 AC-20; do
  { [ "$(fv19 "$J19" "$g19a")" = per-issue/SKIP ] && [ "$(g13_observed "$J19" "$g19a")" = no-executable-command-in-method ]; } || G19_D=0
done
[ "$G19_D" = 1 ] \
  && ok "V6854-AC1 d — the per-issue guard: prose that opens with an allowlisted verb (keyword-routed, keyword-less, and beside a backticked path) is a named read, never run as a command" \
  || bad "V6854-AC1 d — AC-18 $(fv19 "$J19" AC-18) '$(g13_observed "$J19" AC-18)'; AC-19 $(fv19 "$J19" AC-19); AC-20 $(fv19 "$J19" AC-20) '$(g13_observed "$J19" AC-20)'"

# --- V6854-AC2: ERROR is reserved for a row the executor tried to evaluate and could not. ---
[ "$(fv19 "$J19" AC-6)" = per-issue/PASS ] && [ "$(g13_observed "$J19" AC-6)" = "count=1 (>= 1)" ] \
  && ok "V6854-AC2 a — a runnable probe no keyword claims is executed (AC-6 per-issue/PASS count=1), never reported unreadable; M1b and M1c below prove the residual holds it on its own" \
  || bad "V6854-AC2 a — AC-6 $(fv19 "$J19" AC-6) '$(g13_observed "$J19" AC-6)'"
G19_CF="$(awk '/^classify_family\(\) \{/,/^}/' "$VERIFY")"
[ "$(grep -c -F 'echo "per-issue"' <<<"$G19_CF" || true)" -ge 1 ] && [ "$(grep -c -F 'echo "unclassified"' <<<"$G19_CF" || true)" -eq 0 ] \
   && [ "$(grep -c -F 'unknown-family:' "$VERIFY" || true)" -ge 1 ] && [ "$(grep -c -F 'unclassified-method' "$VERIFY" || true)" -eq 0 ] \
  && ok "V6854-AC2 b — the classifier has no unclassified terminus (its extracted body names per-issue, and never echoes unclassified), and dispatch's fallback reads an unknown family as an internal inconsistency" \
  || bad "V6854-AC2 b — classify_family carries $(grep -c -F 'echo "unclassified"' <<<"$G19_CF" || true) unclassified terminus(es); unknown-family $(grep -c -F 'unknown-family:' "$VERIFY" || true), unclassified-method $(grep -c -F 'unclassified-method' "$VERIFY" || true)"
G19_E=1; G19_EN=0
for g19a in AC-7 AC-8 AC-9 AC-10 AC-11 AC-12 AC-13 AC-16 AC-21 AC-22 CIAC-2; do
  [ "$(g13_verdict "$J19" "$g19a")" = ERROR ] || G19_E=0
  case "$(g13_observed "$J19" "$g19a")" in
    count-unreadable:*|method-cell-empty*|no-operand:*|no-comparator:*|search-without-comparator:*|"limbs run 1 of 2: limb 1 cat ERROR no-comparator:"*) G19_EN=$((G19_EN + 1)) ;;
  esac
done
[ "$G19_E" = 1 ] && [ "$G19_EN" -eq 11 ] && [ "$(count_verdict "$J19" ERROR)" = "11" ] && [ "$(grep -c -F 'unclassified-method' <<<"$J19" || true)" -eq 0 ] \
  && ok "V6854-AC2 c — every ERROR is a row the executor tried to evaluate and could not, and names why (11 of 11: an unreadable input, an empty cell, an exit that is not a zero, no operand, no comparator); none reads unclassified-method" \
  || bad "V6854-AC2 c — ERROR records $(count_verdict "$J19" ERROR), $G19_EN of 11 named; unclassified-method $(grep -c -F 'unclassified-method' <<<"$J19" || true)"

# --- V6854-AC3: a genuinely broken method still reports ERROR, for every allowlisted reader. ---
[ "$(fv19 "$J19" AC-7)" = per-issue/ERROR ] && g19_has "$J19" AC-7 "count-unreadable:matcher-exit-2" \
   && [ "$(fv19 "$J19" AC-8)" = method-cell-empty/ERROR ] && [ "$RC19" -eq 3 ] \
  && ok "V6854-AC3 a CONTROL — an unreadable probe input (AC-7, matcher-exit-2) and an empty method cell (AC-8) still read ERROR, and they reach the exit predicate (exit 3)" \
  || bad "V6854-AC3 a — AC-7 $(fv19 "$J19" AC-7) '$(g13_observed "$J19" AC-7)'; AC-8 $(fv19 "$J19" AC-8); rc $RC19"
[ "$(fv19 "$J19" AC-9)" = per-issue/ERROR ] && g19_has "$J19" AC-9 "matcher-exit-1" \
  && ok "V6854-AC3 b — exit 1 is a zero for grep and test only: head on a file it cannot read reads ERROR matcher-exit-1, never PASS count=0" \
  || bad "V6854-AC3 b — AC-9 $(fv19 "$J19" AC-9) '$(g13_observed "$J19" AC-9)'"
[ "$(fv19 "$J19" AC-10)" = per-issue/ERROR ] && g19_has "$J19" AC-10 "no-operand:grep" \
  && ok "V6854-AC3 c — a grep given no pattern names no operand and is refused before it runs (ERROR no-operand:grep)" \
  || bad "V6854-AC3 c — AC-10 $(fv19 "$J19" AC-10) '$(g13_observed "$J19" AC-10)'"
[ "$(fv19 "$J19" AC-13)" = per-issue/ERROR ] && g19_has "$J19" AC-13 "no-operand:test" \
  && ok "V6854-AC3 d — operand-aware: a test unary primary with no operand is refused (ERROR no-operand:test), never PASS on a directory that does not exist" \
  || bad "V6854-AC3 d — AC-13 $(fv19 "$J19" AC-13) '$(g13_observed "$J19" AC-13)'"
[ "$(fv19 "$J19" AC-16)" = per-issue/ERROR ] && g19_has "$J19" AC-16 "no-operand:ls" \
  && ok "V6854-AC3 e — an ls naming no path is refused (ERROR no-operand:ls), never a listing of the working directory graded PASS" \
  || bad "V6854-AC3 e — AC-16 $(fv19 "$J19" AC-16) '$(g13_observed "$J19" AC-16)'"
[ "$(fv19 "$J19" AC-11)" = per-issue/ERROR ] && g19_has "$J19" AC-11 "no-comparator:cat" \
   && [ "$(fv19 "$J19" CIAC-2)" = integration/ERROR ] && g19_has "$J19" CIAC-2 "no-comparator:cat" \
   && [ "$(fv19 "$J19" AC-22)" = per-issue/ERROR ] && g19_has "$J19" AC-22 "limb 1 cat ERROR no-comparator:cat" \
  && ok "V6854-AC3 f — with no comparator, exit 0 of cat is not the claim: ERROR no-comparator:cat in the per-issue handler, the cross-issue handler and a designated command (AC-11, CIAC-2, AC-22)" \
  || bad "V6854-AC3 f — AC-11 $(fv19 "$J19" AC-11); CIAC-2 $(fv19 "$J19" CIAC-2); AC-22 $(fv19 "$J19" AC-22) '$(g13_observed "$J19" AC-22)'"
[ "$(fv19 "$J19" AC-12)" = per-issue/ERROR ] && g19_has "$J19" AC-12 "no-comparator:ls" \
  && ok "V6854-AC3 g — an ls listing a directory, with no comparator, says only that the directory exists (ERROR no-comparator:ls)" \
  || bad "V6854-AC3 g — AC-12 $(fv19 "$J19" AC-12) '$(g13_observed "$J19" AC-12)'"
G19_LINES="$(wc -l < "$REPO_ROOT/$FIX_NMR" | tr -d ' ')"
[ "$(fv19 "$J19" AC-14)" = per-issue/PASS ] && [ "$(g13_observed "$J19" AC-14)" = "count=${G19_LINES} (>= 10)" ] \
  && ok "V6854-AC3 h — the count of wc is its first field: AC-14 reads count=${G19_LINES}, the fixture's own line count, not the one line wc prints" \
  || bad "V6854-AC3 h — AC-14 $(fv19 "$J19" AC-14) '$(g13_observed "$J19" AC-14)' (expected count=${G19_LINES} (>= 10))"
G19_I=1
for g19a in AC-0 AC-15 AC-17; do
  { [ "$(fv19 "$J19" "$g19a")" = per-issue/PASS ] && [ "$(g13_observed "$J19" "$g19a")" = command-succeeded ]; } || G19_I=0
done
[ "$G19_I" = 1 ] && [ "$(fv19 "$J19" AC-21)" = per-issue/ERROR ] && [ "$(g13_observed "$J19" AC-21)" = "search-without-comparator:grep (ran: count=3, but not graded — no comparator was read: the method states none in the comparator vocabulary and the Expected cell opens with no value; the exit status of a search says only whether it matched)" ] \
  && ok "V6854-AC3 i CONTROL — where exit 0 IS the claim the reading is unchanged: test -f on a file (AC-0, AC-17) and an ls naming a file (AC-15) read PASS; a grep with no quiet flag and no comparator (AC-21) is not one of them, and is an ERROR" \
  || bad "V6854-AC3 i — AC-0 $(fv19 "$J19" AC-0); AC-15 $(fv19 "$J19" AC-15); AC-17 $(fv19 "$J19" AC-17); AC-21 $(fv19 "$J19" AC-21) '$(g13_observed "$J19" AC-21)'"
eval "$(sed -n '/^reader_rule()/,/^}/p' "$VERIFY")"
G19_TBL=""; G19_ALL=1
if type reader_rule >/dev/null 2>&1; then
  for g19v in grep test ls head wc cat; do
    G19_TBL="${G19_TBL}${g19v}:$(reader_rule "$g19v" exit1 || true),$(reader_rule "$g19v" operand || true),$(reader_rule "$g19v" count || true),$(reader_rule "$g19v" exit0 || true);"
  done
  for g19v in $(sed -n "s/^RUNNABLE_VERBS='\(.*\)'\$/\1/p" "$VERIFY"); do
    [ -n "$(reader_rule "$g19v" exit1 || true)" ] || G19_ALL=0
  done
  if reader_rule awk exit1 >/dev/null 2>&1; then G19_ALL=0; fi
fi
[ "$G19_TBL" = "grep:zero,pattern,count-flag,quiet;test:zero,expression,lines,claim;ls:unreadable,path,lines,existence;head:unreadable,file,lines,not-the-claim;wc:unreadable,file,first-field,not-the-claim;cat:unreadable,file,lines,not-the-claim;" ] && [ "$G19_ALL" = 1 ] \
  && ok "V6854-AC3 j — the reader table: one row per allowlisted verb (exit 1, operand, count, and whether exit 0 with no comparator is the claim), every cell as documented, and no row for a verb outside the set" \
  || bad "V6854-AC3 j — the reader table reads '${G19_TBL:-<undefined>}' (every allowlisted verb covered: $G19_ALL)"

# --- V6854-AC3 k: a word spelled like a test primary is one only where a primary can stand. ---
# The operand rule refuses a primary with no operand: one opening the expression, or after
# !, (, -a or -o. After a binary operator the same word is that operator's operand, so the
# command names its operand and test decides the row -- in the per-issue handler, the
# cross-issue handler and the authoring lint, which all read the one rule. Its own
# fixture, so G19's counted population above is unchanged.
FIX_TOP="release/tools/tests/fixtures/verify-plan-test-operand.md"
vrp_run "$VERIFY" "$FIX_TOP"; J19K="$VRP_JSON"
L19K="$("$VERIFY" --ciac-lint --root "$REPO_ROOT" "$REPO_ROOT/$FIX_TOP" 2>/dev/null || true)"
[ "$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_TOP" || true)" = "4" ] && [ "$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_TOP" || true)" = "1" ] \
   && [ "$(acs_of "$J19K")" = "4" ] && [ "$(ciacs_of "$J19K")" = "1" ] \
  && ok "V6854-AC3 k-0 SENSITIVITY — the binary-test fixture declares and emits 4 rows and 1 CIAC (the arms below grade real records)" \
  || bad "V6854-AC3 k-0 the binary-test fixture declares $(grep -c -F '| AC-' "$REPO_ROOT/$FIX_TOP" || true) rows and $(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_TOP" || true) CIACs, and emits $(acs_of "$J19K") and $(ciacs_of "$J19K") (expected 4 and 1)"
[ "$(fv19 "$J19K" AC-1)" = per-issue/PASS ] && [ "$(g13_observed "$J19K" AC-1)" = command-succeeded ] \
   && [ "$(fv19 "$J19K" AC-2)" = per-issue/FAIL ] && [ "$(g13_observed "$J19K" AC-2)" = command-exit-1 ] \
  && ok "V6854-AC3 k — a binary test whose last word is spelled like a primary names its operand: test decides the row (AC-1 PASS, AC-2 FAIL command-exit-1), never ERROR no-operand:test" \
  || bad "V6854-AC3 k — AC-1 $(fv19 "$J19K" AC-1) '$(g13_observed "$J19K" AC-1)'; AC-2 $(fv19 "$J19K" AC-2) '$(g13_observed "$J19K" AC-2)'"
G19_K_LINT="$(awk -F'\t' '$1 == "CIAC-LINT" && $2 == "CIAC-1" { print $3 " " $4 }' <<<"$L19K")"
[ "$(fv19 "$J19K" CIAC-1)" = integration/PASS ] && [ "$G19_K_LINT" = "CLEAN -" ] \
  && ok "V6854-AC3 k — the same shape on the cross-issue route and to the authoring lint: CIAC-1 reads PASS and lints CLEAN, because every reader reads the one operand rule" \
  || bad "V6854-AC3 k — CIAC-1 $(fv19 "$J19K" CIAC-1) '$(g13_observed "$J19K" CIAC-1)'; lint '$G19_K_LINT'"
[ "$(fv19 "$J19K" AC-3)" = per-issue/PASS ] && [ "$(fv19 "$J19K" AC-4)" = per-issue/ERROR ] && g19_has "$J19K" AC-4 "no-operand:test" \
  && ok "V6854-AC3 k CONTROL — a binary test whose last word is not spelled like a primary reads PASS (AC-3), and a primary after ! still names no operand and is refused (AC-4 ERROR no-operand:test)" \
  || bad "V6854-AC3 k CONTROL — AC-3 $(fv19 "$J19K" AC-3); AC-4 $(fv19 "$J19K" AC-4) '$(g13_observed "$J19K" AC-4)'"

# --- V6854-AC4: the roll-up separates not-my-runner from failed-to-evaluate, over its true population. ---
[ "$(g19_line "$MD19")" = "$G19_LINE_WANT" ] \
  && ok "V6854-AC4 a — the markdown roll-up states the 27 records its counters span, the per-issue, cross-issue and always-on populations, and the named split: not graded by this run (SKIP by who decided it, and UNRUNNABLE) apart from could not evaluate (ERROR)" \
  || bad "V6854-AC4 a — the roll-up line reads '$(g19_line "$MD19")'"
G19_P="$(g19_key "$J19" pass)"; G19_F="$(g19_key "$J19" fail)"; G19_S="$(g19_key "$J19" skip)"; G19_U="$(g19_key "$J19" unrunnable)"; G19_X="$(g19_key "$J19" error)"
G19_R="$(g19_key "$J19" records)"; G19_N="$(g19_key "$J19" per_issue_rows)"; G19_C="$(g19_key "$J19" cross_issue_records)"; G19_A="$(g19_key "$J19" always_on_records)"
G19_DD="$(g19_key "$J19" declared_deferred)"; G19_NC="$(g19_key "$J19" no_command)"; G19_SO="$(g19_key "$J19" skip_other)"
if [ -n "$G19_R" ] && [ -n "$G19_C" ] && [ -n "$G19_A" ] && [ -n "$G19_NC" ] && [ -n "$G19_SO" ] \
   && [ $((G19_P + G19_F + G19_S + G19_U + G19_X)) -eq "$G19_R" ] && [ "$G19_R" = "$(g13_records "$J19")" ] \
   && [ $((G19_DD + G19_NC + G19_SO)) -eq "$G19_S" ] && [ $((G19_N + G19_C + G19_A)) -eq "$G19_R" ] \
   && [ "$G19_DD/$G19_NC/$G19_SO" = "2/7/2" ]; then
  ok "V6854-AC4 b — the JSON roll-up mirrors it: pass+fail+skip+unrunnable+error = records = the $G19_R records emitted; declared_deferred+no_command+skip_other = skip (2+7+2); per-issue+cross-issue+always-on = records"
else
  bad "V6854-AC4 b — rollup [$(grep -F '"rollup":' <<<"$J19" || true)] against $(g13_records "$J19") records"
fi
[ "$(g19_rows "$MD19")" = "$(g13_records "$J19")" ] && [ "$(grep -c -F -x '**(plan)**' <<<"$MD19" || true)" = "1" ] \
   && [ "$(sed -n '/^\*\*(plan)\*\*$/,/^$/p' <<<"$MD19" | grep -c -F '| AC-0 |' || true)" = "1" ] \
  && ok "V6854-AC4 c — every record the roll-up counts appears in a table: $(g19_rows "$MD19") rendered data rows = $(g13_records "$J19") records, and AC-0, which carries no issue value, renders under a (plan) header" \
  || bad "V6854-AC4 c — rendered data rows $(g19_rows "$MD19") against $(g13_records "$J19") records; (plan) headers $(grep -c -F -x '**(plan)**' <<<"$MD19" || true)"
g19_md "$VERIFY" "$FIX_CANON"; MD19C="$G19MD"
[ "$(grep -c -F '**(plan)**' <<<"$MD19C" || true)" = "0" ] && [ "$(g19_rows "$MD19C")" = "$(g13_records "$CANON_JSON")" ] \
  && ok "V6854-AC4 d CONTROL — a plan whose every record carries its issue renders no (plan) header, and its $(g19_rows "$MD19C") table rows still equal its records" \
  || bad "V6854-AC4 d — the canonical fixture renders $(grep -c -F '**(plan)**' <<<"$MD19C" || true) (plan) header(s) and $(g19_rows "$MD19C") rows against $(g13_records "$CANON_JSON") records"
grep -q -F 'not graded by this run: 7 with no command in method and no declaration, 0 UNRUNNABLE' <<<"$E19" \
  && ok "V6854-AC4 e — stderr names what this run did not grade (7 with no command in method, 0 UNRUNNABLE), since the exit status covers none of it" \
  || bad "V6854-AC4 e — stderr '${E19:-<empty>}'"

# --- SEEDED FAILURES. Each removes one rule and names the answer it must move to. ---
m19 "V6854-AC1 M1" g19-m1-residual-reverted 1 's/^  echo "per-issue"   # residual: .*$/  echo "unclassified"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_1="$VRP_JSON"
  if mutant_ran "V6854-AC1 M1"; then
    g19_md "$MUT_PATH" "$FIX_NMR"
    [ "$(fv19 "$JM19_1" AC-3)" = unclassified/ERROR ] && g19_has "$JM19_1" AC-3 "unknown-family:unclassified" && [ "$(g19_line "$G19MD")" != "$G19_LINE_WANT" ] \
      && ok "V6854-AC1 M1 detected — without the residual a command-less row is unclassifiable again (AC-3 ERROR, met by dispatch's internal-inconsistency guard) and the roll-up moves" \
      || bad "V6854-AC1 M1 SURVIVED — AC-3 $(fv19 "$JM19_1" AC-3) '$(g13_observed "$JM19_1" AC-3)'"
  fi
fi
m19 "V6854-AC2 M1b" g19-m1b-probe-step-removed 1 's/^  if \[ -n "\$probe" \]; then echo "per-issue"; return; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_1B="$VRP_JSON"
  if mutant_ran "V6854-AC2 M1b"; then
    g19_md "$MUT_PATH" "$FIX_NMR"
    [ "$(fv19 "$JM19_1B" AC-6)" = per-issue/PASS ] && [ "$(g19_line "$G19MD")" = "$G19_LINE_WANT" ] \
      && ok "V6854-AC2 M1b — with the probe step removed the residual still executes AC-6 (per-issue/PASS), and the fixture's roll-up is unchanged: the residual alone gives every keyword-less row its verdict" \
      || bad "V6854-AC2 M1b — without the probe step AC-6 reads $(fv19 "$JM19_1B" AC-6); roll-up '$(g19_line "$G19MD")'"
  fi
fi
m19 "V6854-AC2 M1c" g19-m1c-probe-and-residual 2 's/^  if \[ -n "\$probe" \]; then echo "per-issue"; return; fi$/  :/' 's/^  echo "per-issue"   # residual: .*$/  echo "unclassified"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_1C="$VRP_JSON"
  if mutant_ran "V6854-AC2 M1c"; then
    [ "$(fv19 "$JM19_1C" AC-6)" = unclassified/ERROR ] \
      && ok "V6854-AC2 M1c detected — with the probe step and the residual both removed, a runnable probe no keyword claims is reported unreadable again (AC-6 ERROR): V6854-AC2 a, armed red" \
      || bad "V6854-AC2 M1c SURVIVED — AC-6 $(fv19 "$JM19_1C" AC-6)"
  fi
fi
m19 "V6854-AC3 M2" g19-m2-error-class-suppressed 1 's/ERROR\\tmatcher-exit-%s/OK\\t0%.0s/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_2="$VRP_JSON"
  if mutant_ran "V6854-AC3 M2"; then
    [ -n "$(g13_verdict "$JM19_2" AC-7)" ] && [ "$(g13_verdict "$JM19_2" AC-7)" != ERROR ] \
      && ok "V6854-AC3 M2 detected — with the matcher-exit class suppressed the broken method is no longer ERROR ($(fv19 "$JM19_2" AC-7)): the control observes the class" \
      || bad "V6854-AC3 M2 SURVIVED — AC-7 $(fv19 "$JM19_2" AC-7)"
  fi
fi
m19 "V6854-AC3 M3" g19-m3-exit-one-a-zero 1 's/^  if \[ "\$rc" -eq 1 \] && \[ "\$\(reader_rule "\$verb" exit1\)" != zero \]; then .*$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_3="$VRP_JSON"
  if mutant_ran "V6854-AC3 M3"; then
    [ "$(fv19 "$JM19_3" AC-9)" = per-issue/PASS ] && [ "$(g13_observed "$JM19_3" AC-9)" = "count=0 (== 0)" ] \
      && ok "V6854-AC3 M3 detected — without the exit-1 rule, head on a file it cannot read reads PASS count=0 again" \
      || bad "V6854-AC3 M3 SURVIVED — AC-9 $(fv19 "$JM19_3" AC-9) '$(g13_observed "$JM19_3" AC-9)'"
  fi
fi
m19 "V6854-AC3 M4" g19-m4-no-operand-rule 1 's/^  if names_no_operand "\$cmd"; then return 5; fi$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_4="$VRP_JSON"
  if mutant_ran "V6854-AC3 M4"; then
    [ "$(fv19 "$JM19_4" AC-13)" = per-issue/PASS ] && [ "$(fv19 "$JM19_4" AC-16)" = per-issue/PASS ] \
       && [ -n "$(g13_observed "$JM19_4" AC-10)" ] && ! g19_has "$JM19_4" AC-10 "no-operand:" \
      && ok "V6854-AC3 M4 detected — without the operand rule a lone test primary and an operand-less ls read PASS again, and a pattern-less grep is graded by its usage error" \
      || bad "V6854-AC3 M4 SURVIVED — AC-13 $(fv19 "$JM19_4" AC-13); AC-16 $(fv19 "$JM19_4" AC-16); AC-10 '$(g13_observed "$JM19_4" AC-10)'"
  fi
fi
m19 "V6854-AC3 M5" g19-m5-every-exit-zero-graded 1 's/^  return 1   # no comparator: this exit 0 is not the claim$/  return 0/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_5="$VRP_JSON"
  if mutant_ran "V6854-AC3 M5"; then
    [ "$(fv19 "$JM19_5" AC-11)" = per-issue/PASS ] && [ "$(fv19 "$JM19_5" AC-12)" = per-issue/PASS ] && [ "$(fv19 "$JM19_5" CIAC-2)" = integration/PASS ] \
       && [ "$(g13_verdict "$JM19_5" AC-22)" = "$(sed -n 's/^readonly VERDICT_PARTIAL_SLOT="\$VERDICT_\([A-Z]*\)"$/\1/p' "$VERIFY")" ] \
      && ok "V6854-AC3 M5 detected — without the exit-0 rule cat and a directory listing read PASS on a claim nobody evaluated, in both handlers and as a designated command" \
      || bad "V6854-AC3 M5 SURVIVED — AC-11 $(fv19 "$JM19_5" AC-11); AC-12 $(fv19 "$JM19_5" AC-12); CIAC-2 $(fv19 "$JM19_5" CIAC-2); AC-22 $(fv19 "$JM19_5" AC-22)"
  fi
fi
m19 "V6854-AC3 M6" g19-m6-wc-read-as-lines 1 's/^  if \[ "\$\(reader_rule "\$verb" count\)" = first-field \]; then .*$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_6="$VRP_JSON"
  if mutant_ran "V6854-AC3 M6"; then
    [ "$(fv19 "$JM19_6" AC-14)" = per-issue/FAIL ] && [ "$(g13_observed "$JM19_6" AC-14)" = "count=1 (wanted >= 10)" ] \
      && ok "V6854-AC3 M6 detected — without the first-field reading wc's one output line is read as its count again (AC-14 FAIL count=1)" \
      || bad "V6854-AC3 M6 SURVIVED — AC-14 $(fv19 "$JM19_6" AC-14) '$(g13_observed "$JM19_6" AC-14)'"
  fi
fi
m19 "V6854-AC1 M7" g19-m7-no-per-issue-guard 1 's/cmd="\$\(per_issue_command "\$method"\)"/cmd="$(extract_command "$method")"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"; JM19_7="$VRP_JSON"
  if mutant_ran "V6854-AC1 M7"; then
    [ "$(fv19 "$JM19_7" AC-18)" = per-issue/ERROR ] && [ "$(fv19 "$JM19_7" AC-19)" = per-issue/ERROR ] && [ "$(fv19 "$JM19_7" AC-20)" = per-issue/UNRUNNABLE ] \
      && ok "V6854-AC1 M7 detected — without the per-issue guard prose that opens with a verb runs as a command again (AC-18 and AC-19 ERROR, AC-20 refused as a substitution)" \
      || bad "V6854-AC1 M7 SURVIVED — AC-18 $(fv19 "$JM19_7" AC-18); AC-19 $(fv19 "$JM19_7" AC-19); AC-20 $(fv19 "$JM19_7" AC-20)"
  fi
fi
m19 "V6854-AC4 M8" g19-m8-no-plan-bucket 1 's/k = \(\$1 == "" \? "\(plan\)" : \$1\)/k = $1/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_NMR"
  if mutant_ran "V6854-AC4 M8"; then
    g19_md "$MUT_PATH" "$FIX_NMR"; MDM19_8="$G19MD"
    [ "$(g19_rows "$MDM19_8")" -lt "$(g13_records "$J19")" ] && [ "$(grep -c -F '| AC-0 |' <<<"$MDM19_8" || true)" = "0" ] \
      && ok "V6854-AC4 M8 detected — without the (plan) bucket the unattributed record is counted and not shown ($(g19_rows "$MDM19_8") rows against $(g13_records "$J19") records)" \
      || bad "V6854-AC4 M8 SURVIVED — $(g19_rows "$MDM19_8") rows against $(g13_records "$J19") records"
    g19_md "$MUT_PATH" "$FIX_CANON"
    [ -n "$G19MD" ] && [ "$G19MD" = "$MD19C" ] \
      && ok "V6854-AC4 M8 CONTROL — on a plan with no unattributed record the bucket moves no byte: the canonical fixture's block is identical with and without it" \
      || bad "V6854-AC4 M8 CONTROL — the canonical fixture's block differs with the bucket removed"
  fi
fi
# M9 — the operand rule's predecessor test removed: a word spelled like a primary is read as one anywhere.
m19 "V6854-AC3 M9" g19-m9-primary-anywhere 1 's/^      if \[ "\$n" -gt 2 \]; then case .*$/      :/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_TOP"; JM19_9="$VRP_JSON"
  if mutant_ran "V6854-AC3 M9"; then
    [ "$(fv19 "$JM19_9" AC-1)" = per-issue/ERROR ] && g19_has "$JM19_9" AC-1 "no-operand:test" && [ "$(fv19 "$JM19_9" AC-3)" = per-issue/PASS ] \
      && ok "V6854-AC3 M9 detected — without the predecessor test a binary test's last operand reads as a primary with none again (AC-1 ERROR no-operand:test), and the control is unmoved" \
      || bad "V6854-AC3 M9 SURVIVED — AC-1 $(fv19 "$JM19_9" AC-1) '$(g13_observed "$JM19_9" AC-1)'; AC-3 $(fv19 "$JM19_9" AC-3)"
  fi
fi
rm -rf "$MUTD6854"

# ===========================================================================
# G20 — A DOCUMENTED-DECISION METHOD ON A PER-ISSUE ROW GRADES A NAMED SKIP
#       (V6685-AC1, V6685-AC2, V6685-AC3, V6685-AC4).
#
# A per-issue row whose method is a documented decision — a named read of a named
# surface, with no command this executor runs — reads a named SKIP: declared in the
# method cell, the declared-deferred SKIP through the classifier's step 0; left
# undeclared, the per-issue no-command SKIP through the classifier's residual, which
# inspects the row rather than reporting it unreadable. The cross-issue form keeps the
# integration family's documented-decision SKIP, byte-identical. A genuinely malformed
# per-issue method is never a named SKIP on either route, and the padding the card
# names — a backticked test primary with no operand — is refused, never a PASS. The
# three rows the card cites, and its own plan's CIAC-1, replay from that plan.
#
# The group adds no executor code: every rule it grades landed in an earlier slice of
# the release, and it grades them on the card's own evidence. Two issues in one plan
# can share an AC id (v4.46 carries two AC-3 rows), so every record is read by its
# issue and its id together, from its own line and in either field order: a record
# whose text carries a brace is invisible to the shared readers. Every arm first
# requires the record it grades. Each seeded failure is proved to apply at exactly its
# sites and only one that took is graded, and the residual-route control is observed on
# its route before the mutation that depends on it is graded.
# ===========================================================================
echo
echo "G20 — #6685: a documented-decision method on a per-issue row grades a named SKIP (V6685-AC1/AC2/AC3/AC4)"
MUTD6685="$(mktemp -d -t verify-plan-6685-mut.XXXXXX)"
FIX_DD="release/tools/tests/fixtures/verify-plan-documented-decision.md"
FIX_DDC="release/tools/tests/fixtures/verify-plan-documented-decision-control.md"
REAL6685="release/releases/plans/v4/v4.46_RELEASE_PLAN.md"
G20_CIAC="CIAC (integration)"
# g20_line <json> <issue> <id> — the record for that issue AND that id, from its own line,
# whichever of the two fields comes first; empty for an absent record. The JSON presenter
# escapes every quote inside a field, so an unescaped `"issue":"` or `"id":"` is the field.
g20_line() {
  local l
  l="$(grep -F "\"issue\":\"$2\"" <<<"$1" || true)"
  l="$(grep -F "\"id\":\"$3\"" <<<"$l" || true)"
  printf '%s' "${l%%$'\n'*}"
}
# g20_field <record-line> <field> — one field of one record line (an escaped quote ends it).
g20_field() { local v; v="$(sed -n "s/.*\"$2\":\"\([^\"]*\)\".*/\1/p" <<<"$1")"; printf '%s' "${v%%$'\n'*}"; }
# g20_fvo <json> <issue> <id> — "family/verdict/observed"; "//" for an absent record, which no arm expects.
g20_fvo() {
  local r
  r="$(g20_line "$1" "$2" "$3")"
  printf '%s/%s/%s' "$(g20_field "$r" family)" "$(g20_field "$r" verdict)" "$(g20_field "$r" observed)"
}
# g20_fv <json> <issue> <id> <field> — one field of one issue-qualified record.
g20_fv() { g20_field "$(g20_line "$1" "$2" "$3")" "$4"; }
# m20 <label> <stem> <sites> <sed-expr>... — m19's contract: the mutant in MUT_PATH, and
# MUT_TOOK only when it applied at exactly <sites> lines.
m20() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD6685/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

vrp_run "$VERIFY" "$FIX_DD";  J20="$VRP_JSON";  RC20="$VRP_RC"
vrp_run "$VERIFY" "$FIX_DDC"; J20C="$VRP_JSON"; RC20C="$VRP_RC"

# --- V6685-AC4: both fixtures are in the test corpus, and each parses as planted. ---
if [ -f "$REPO_ROOT/$FIX_DD" ] && [ -f "$REPO_ROOT/$FIX_DDC" ]; then
  ok "V6685-AC4 — both fixtures are in the test corpus"
else
  bad "V6685-AC4 — a fixture is missing: $FIX_DD / $FIX_DDC"
fi
[ "$(rows_of "$J20")" = 3 ] && [ "$(rows_of "$J20C")" = 3 ] && [ "$(ciacs_of "$J20")" = 1 ] \
  && ok "V6685-AC4 — both fixtures parse as planted: 3 + 3 per-issue rows and the main fixture's CIAC-1, so no arm below is vacuous" \
  || bad "V6685-AC4 — a fixture did not parse as planted: $(rows_of "$J20") / $(rows_of "$J20C") per-issue rows and $(ciacs_of "$J20") CIAC (want 3 / 3 and 1)"

# --- V6685-AC1 AUTHORING: every documented-decision row stays a named read on every route. ---
# None carries a backticked span, so the declared rows carry no command span for step 0 to
# step over, and none opens with an allowlisted verb word: such prose was once read as a
# command, and still is in a cross-issue cell, so the fixture keeps the wording unambiguous.
G20_VERBS=" $(sed -n "s/^RUNNABLE_VERBS='\(.*\)'\$/\1/p" "$VERIFY") "
G20_AUTH=1
for g20a in AC-1 AC-2 AC-3; do
  g20m="$(sed -n "s/^| $g20a | \([^|]*\) |.*/\1/p" "$REPO_ROOT/$FIX_DD")"
  case "$g20m" in ''|*'`'*) G20_AUTH=0 ;; esac
  case "$G20_VERBS" in *" ${g20m%% *} "*) G20_AUTH=0 ;; esac
done
if [ -n "${G20_VERBS// /}" ] && [ "$G20_AUTH" = 1 ]; then
  ok "V6685-AC1 AUTHORING — the fixture's three documented-decision rows carry no backticked span and none opens with an allowlisted verb word, so each is a named read on every route"
else
  bad "V6685-AC1 AUTHORING — a documented-decision row of $FIX_DD carries a backticked span or opens with an allowlisted verb word (or the verb set could not be read); restore the named-read wording"
fi

# --- V6685-AC1, the declared limb: step 0 routes the declared-deferred form to its named SKIP. ---
for g20a in AC-1 AC-2; do
  G20_GOT="$(g20_fvo "$J20" '#964' "$g20a")"
  [ "$G20_GOT" = "deferred/SKIP/declared-deferred" ] \
    && ok "V6685-AC1 $g20a — a declared documented-decision method is the declared-deferred SKIP (step 0)" \
    || bad "V6685-AC1 $g20a — got '$G20_GOT' (want deferred/SKIP/declared-deferred)"
done

# --- V6685-AC1, the undeclared limb (co-discharged on the classifier residual): the card's own shape. ---
G20_GOT="$(g20_fvo "$J20" '#964' AC-3)"
[ "$G20_GOT" = "per-issue/SKIP/no-executable-command-in-method" ] \
  && ok "V6685-AC1 AC-3 — an undeclared documented-decision method is the per-issue no-command SKIP, never an ERROR" \
  || bad "V6685-AC1 AC-3 — got '$G20_GOT' (want per-issue/SKIP/no-executable-command-in-method)"
[ "$RC20" -eq 0 ] \
  && ok "V6685-AC1 — a plan whose rows are documented-decision methods does not fail the run (exit 0)" \
  || bad "V6685-AC1 — the documented-decision fixture exits $RC20 (want 0: no row failed or could not be read)"

# --- V6685-AC1 + V6685-AC2, NON-SYNTHETIC: the plan the card cites. Denominator first. ---
if [ ! -f "$REPO_ROOT/$REAL6685" ]; then
  bad "V6685-AC1 PRECONDITION — replay target absent: $REAL6685 (relocated or renamed?)"
else
  G20_DEN=0
  for g20k in '| #3616 | AC-3 |' '| #3616 | AC-4 |' '| #2577 | AC-6 |' '**CIAC-1 '; do
    if [ "$(grep -c -F -- "$g20k" "$REPO_ROOT/$REAL6685" || true)" -ge 1 ]; then G20_DEN=$((G20_DEN + 1)); fi
  done
  if [ "$G20_DEN" -ne 4 ]; then
    bad "V6685-AC1 VACUOUS — the replay target declares $G20_DEN of the 4 entries the card cites (#3616 AC-3, #3616 AC-4, #2577 AC-6, CIAC-1)"
  else
    vrp_run "$VERIFY" "$REAL6685"; J20R="$VRP_JSON"
    G20_N=0
    for g20p in '#3616 AC-3' '#3616 AC-4' '#2577 AC-6'; do
      if [ "$(g20_fvo "$J20R" "${g20p% *}" "${g20p#* }")" = "per-issue/SKIP/no-executable-command-in-method" ]; then G20_N=$((G20_N + 1)); fi
    done
    [ "$G20_N" -eq 3 ] \
      && ok "V6685-AC1 NON-SYNTHETIC — the 3 rows the card cites on v4.46 (#3616 AC-3, #3616 AC-4, #2577 AC-6) read the per-issue no-command SKIP: none is an ERROR, and none names a tool" \
      || bad "V6685-AC1 NON-SYNTHETIC — $G20_N of the 3 cited v4.46 rows read the per-issue no-command SKIP: #3616 AC-3 '$(g20_fvo "$J20R" '#3616' AC-3)'; #3616 AC-4 '$(g20_fvo "$J20R" '#3616' AC-4)'; #2577 AC-6 '$(g20_fvo "$J20R" '#2577' AC-6)'"
    G20_V2577="$(g20_fv "$J20R" '#2577' AC-3 verdict)"
    [ "$(g20_fv "$J20R" '#2577' AC-3 family)" = per-issue ] && [ -n "$G20_V2577" ] && [ "$(g20_fv "$J20R" '#2577' AC-3 observed)" != no-executable-command-in-method ] \
      && ok "V6685-AC1 NON-SYNTHETIC CONTROL — the reader keys on the issue: #2577 AC-3, which shares its AC id with the cited #3616 AC-3, reads its own record ($G20_V2577)" \
      || bad "V6685-AC1 NON-SYNTHETIC CONTROL — #2577 AC-3 reads '$(g20_fvo "$J20R" '#2577' AC-3)': the issue-qualified reader returned the wrong record or none"
    G20_GOT="$(g20_fvo "$J20R" "$G20_CIAC" CIAC-1)"
    [ "$G20_GOT" = "integration/SKIP/documented-decision-method (no runnable command)" ] \
      && ok "V6685-AC2 NON-SYNTHETIC — v4.46's own CIAC-1 keeps the integration documented-decision SKIP" \
      || bad "V6685-AC2 NON-SYNTHETIC — v4.46 CIAC-1 moved: '$G20_GOT'"
  fi
fi

# --- V6685-AC2: the integration family is unchanged on the fixture's CIAC-1-shaped entry. ---
G20_GOT="$(g20_fvo "$J20" "$G20_CIAC" CIAC-1)"
[ "$G20_GOT" = "integration/SKIP/documented-decision-method (no runnable command)" ] \
  && ok "V6685-AC2 — a CIAC-1-shaped cross-issue criterion keeps the integration documented-decision SKIP, byte-identical" \
  || bad "V6685-AC2 — fixture CIAC-1 moved: '$G20_GOT'"

# --- V6685-AC3: a malformed per-issue method is never a named SKIP on either route; the padding is refused. ---
# Control AC-1 and AC-2 carry an unterminated quote, so the per-issue handler cannot split
# the command into its author's words and refuses it before it runs. That is input the
# executor could not read, so each is asserted to reach the handler and to read ERROR,
# naming the unterminated quote: never a named SKIP, never a PASS, and not the can't-run
# reading a genuine shell operator takes.
G20_GOT="$(g20_fvo "$J20C" '#967' AC-1)"
case "$G20_GOT" in
  per-issue/ERROR/unterminated-quote:*) ok "V6685-AC3 AC-1 — a malformed command on the keyword route reaches the per-issue handler and reads ERROR, naming the unterminated quote: never a named SKIP or a PASS" ;;
  *) bad "V6685-AC3 AC-1 — got '$G20_GOT' (want per-issue/ERROR/unterminated-quote:...)" ;;
esac
G20_GOT="$(g20_fvo "$J20C" '#967' AC-2)"
case "$G20_GOT" in
  per-issue/ERROR/unterminated-quote:*) ok "V6685-AC3 AC-2 — a malformed command on the residual route is inspected by the per-issue handler and reads ERROR, naming the unterminated quote: never a named SKIP or a PASS" ;;
  *) bad "V6685-AC3 AC-2 — got '$G20_GOT' (want per-issue/ERROR/unterminated-quote:...)" ;;
esac
G20_GOT="$(g20_fvo "$J20C" '#967' AC-3)"
case "$G20_GOT" in
  per-issue/ERROR/no-operand:test*) ok "V6685-AC3 AC-3 — the padding the card names (a backticked test primary with no operand) is refused as naming no operand (ERROR no-operand:test), never a PASS" ;;
  *) bad "V6685-AC3 AC-3 — got '$G20_GOT' (want per-issue/ERROR/no-operand:test...)" ;;
esac
[ "$RC20C" -eq 3 ] \
  && ok "V6685-AC3 — the control fixture reaches the exit predicate (exit 3)" \
  || bad "V6685-AC3 — the control fixture exits $RC20C (want 3)"

# --- SEEDED FAILURES. Each removes one rule and names the answer it must move to. ---
# G20_CF scopes an edit to classify_family, whose one two-space `echo` line is its residual.
G20_CF='/^classify_family\(\) \{/,/^\}/ '
# M1 — step 0's declared route removed: the declared rows leave the deferred family.
m20 "V6685-AC1 M1" g20-m1-no-declared-route 1 's/^      echo "deferred"; return ;;$/      : ;;/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_DD"; JM20_1="$VRP_JSON"
  if mutant_ran "V6685-AC1 M1"; then
    G20_F1="$(g20_fv "$JM20_1" '#964' AC-1 family)"; G20_F2="$(g20_fv "$JM20_1" '#964' AC-2 family)"
    [ -n "$G20_F1" ] && [ "$G20_F1" != deferred ] && [ -n "$G20_F2" ] && [ "$G20_F2" != deferred ] \
      && ok "V6685-AC1 M1 detected — without step 0 the declared rows leave the deferred family ($G20_F1, $G20_F2): the declared-limb arms observe step 0" \
      || bad "V6685-AC1 M1 SURVIVED — AC-1 family '$G20_F1', AC-2 family '$G20_F2'"
  fi
fi
# M2 — the classifier's residual reverted: the undeclared row is an ERROR again, and the plan fails.
m20 "V6685-AC1 M2" g20-m2-residual-reverted 1 "${G20_CF}"'s/^  echo "[a-z-]+"(.*)$/  echo "unclassified"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_DD"; JM20_2="$VRP_JSON"; RCM20_2="$VRP_RC"
  if mutant_ran "V6685-AC1 M2"; then
    [ "$(g20_fv "$JM20_2" '#964' AC-3 family)/$(g20_fv "$JM20_2" '#964' AC-3 verdict)" = unclassified/ERROR ] && [ "$RCM20_2" -eq 3 ] \
      && ok "V6685-AC1 M2 detected — without the residual the undeclared row is unclassifiable again (AC-3 ERROR) and the plan exits 3: the undeclared-limb arms observe the residual" \
      || bad "V6685-AC1 M2 SURVIVED — AC-3 '$(g20_fvo "$JM20_2" '#964' AC-3)', rc $RCM20_2"
  fi
fi
# ROUTE PRECONDITION — M3 grades a SKIP-everything residual through control AC-2, so control
# AC-2 must reach the residual on this head. With the residual renamed to a sentinel family,
# a row the residual reaches carries that name; a step ahead of it that claimed control AC-2
# would leave it its own family, and M3 would then observe nothing.
G20_ROUTE=0
m20 "V6685-AC3 ROUTE" g20-route-sentinel 1 "${G20_CF}"'s/^  echo "[a-z-]+"(.*)$/  echo "residual-route"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_DDC"; JM20_R="$VRP_JSON"
  if mutant_ran "V6685-AC3 ROUTE"; then
    G20_RF2="$(g20_fv "$JM20_R" '#967' AC-2 family)"; G20_RF1="$(g20_fv "$JM20_R" '#967' AC-1 family)"
    if [ "$G20_RF2" = residual-route ] && [ -n "$G20_RF1" ] && [ "$G20_RF1" != residual-route ]; then
      G20_ROUTE=1
      ok "V6685-AC3 ROUTE PRECONDITION — control AC-2 reaches the classifier's residual on this head (a sentinel residual renames it) and control AC-1 does not (a keyword claims it), so M3 grades the route it names"
    else
      bad "V6685-AC3 ROUTE PRECONDITION FAILED — with the residual renamed to a sentinel, control AC-2 reads family '${G20_RF2:-absent}' and AC-1 '${G20_RF1:-absent}': control AC-2 no longer reaches the residual on this head. Re-author control AC-2 so that no step ahead of the residual claims it (no routing word, no runnable probe, no recognised tool), or M3 cannot observe a SKIP-everything residual. M3 is not graded"
    fi
  fi
fi
# M3 — the degenerate fix, "make every row the residual reaches a SKIP": the control must catch it.
if [ "$G20_ROUTE" = 1 ]; then
  m20 "V6685-AC3 M3" g20-m3-residual-skips-everything 1 "${G20_CF}"'s/^  echo "[a-z-]+"(.*)$/  echo "deferred"/'
  if [ "$MUT_TOOK" = 1 ]; then
    vrp_run "$MUT_PATH" "$FIX_DDC"; JM20_3="$VRP_JSON"
    if mutant_ran "V6685-AC3 M3"; then
      [ "$(g20_fv "$JM20_3" '#967' AC-2 verdict)" = SKIP ] \
        && ok "V6685-AC3 M3 detected — a residual that makes every row it reaches a SKIP turns the residual-route control SKIP, so the control catches it" \
        || bad "V6685-AC3 M3 SURVIVED — control AC-2 '$(g20_fvo "$JM20_3" '#967' AC-2)'"
      G20_M3V="$(g20_fv "$JM20_3" '#967' AC-1 verdict)"
      [ "$(g20_fv "$JM20_3" '#967' AC-1 family)" = per-issue ] && [ -n "$G20_M3V" ] && [ "$G20_M3V" != SKIP ] \
        && ok "V6685-AC3 M3 CONTROL — the keyword-route row is untouched by a residual-only mutation (per-issue, $G20_M3V)" \
        || bad "V6685-AC3 M3 CONTROL — the mutation reached the keyword route too: AC-1 '$(g20_fvo "$JM20_3" '#967' AC-1)'"
    fi
  fi
fi
# M4 — the integration hatch turned into an ERROR: the V6685-AC2 arms read the handler's own verdict.
m20 "V6685-AC2 M4" g20-m4-hatch-errors 1 's/"\$VERDICT_SKIP" "documented-decision-method \(no runnable command\)"/"$VERDICT_ERROR" "documented-decision-method (no runnable command)"/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_DD"; JM20_4="$VRP_JSON"
  if mutant_ran "V6685-AC2 M4"; then
    [ "$(g20_fv "$JM20_4" "$G20_CIAC" CIAC-1 verdict)" = ERROR ] \
      && ok "V6685-AC2 M4 detected — with the integration hatch made an ERROR, CIAC-1 reads ERROR: the arm reads the handler's own verdict" \
      || bad "V6685-AC2 M4 SURVIVED — CIAC-1 '$(g20_fvo "$JM20_4" "$G20_CIAC" CIAC-1)'"
  fi
fi
# M5 — the operand rule's unary-primary arm removed (the reader table's operand column for
# test, as landed): the padded method reads a fabricated PASS again, and the control loses
# the one could-not-read row that is the padding's. The unterminated-quote rows read ERROR
# as well, so the arm counts the control's ERROR rows -- exactly one fewer -- rather than
# reading its exit, which those rows keep at 3.
m20 "V6685-AC3 M5" g20-m5-unary-primary-operand 1 's/(in -\[bcdefghkLnOGNprsStuwxz\]\)) return 0 ;; esac$/\1 : ;; esac/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_DDC"; JM20_5="$VRP_JSON"; RCM20_5="$VRP_RC"
  if mutant_ran "V6685-AC3 M5"; then
    G20_E0="$(count_verdict "$J20C" ERROR)"; G20_E1="$(count_verdict "$JM20_5" ERROR)"
    [ "$(g20_fv "$JM20_5" '#967' AC-3 verdict)" = PASS ] && [ "$G20_E1" -eq $((G20_E0 - 1)) ] \
      && ok "V6685-AC3 M5 detected — without the unary-primary operand rule the padded method is a fabricated PASS again, and the control's ERROR rows fall by exactly that one ($G20_E0 -> $G20_E1)" \
      || bad "V6685-AC3 M5 SURVIVED — control AC-3 '$(g20_fvo "$JM20_5" '#967' AC-3)', ERROR $G20_E0 -> $G20_E1, rc $RCM20_5"
  fi
fi
rm -rf "$MUTD6685"

# ===========================================================================
# G21 — THE CIAC AUTHORING LINT (V6236-AC1), AND WHAT A HANDLER READS FROM A SPAN IT
#       CANNOT SPLIT OR THAT NO BACKTICK CLOSES.
#
# The executor is the sole runner of every cross-issue criterion and Stage 9 reads what it
# emits, so a CIAC it cannot grade as written is graded by no permitted party. --ciac-lint
# reads each CIAC exactly as grading will, through the grading path's own parser and
# readers, and runs nothing. The control twin lints clean or declared, naming an evidence
# surface; the flag-set fixture carries one defect per entry; the regression fixture holds
# the four shapes a shape-only lint read clean while the grader misgrades them, and the
# grader's own verdicts show which; and a real plan replays. The lint's bodies call no
# runner, and on a stub root whose deploy check and event writer leave a trace, a lint
# run leaves none.
#
# Two handler rules the lint mirrors are graded here too. A designated command with an
# unterminated quote cannot be split into its author's words: input the executor could
# not read, so it reads ERROR naming the quote and fails the run, while a genuine shell
# operator stays UNRUNNABLE. And a command inside a span no backtick closes is prose, so it
# runs on no route: the per-issue keyword and residual routes, the cross-issue route, and
# the designated command of a method naming several. Because that piece is prose, a
# declared deferral written in it is read by every deferral reader -- the classifier's
# step 0, both handlers' guards and the lint -- never blanked as a command's pattern.
# Every record is read by its issue and
# its id from its own line (g20_line). Each seeded failure is proved to apply at exactly
# its sites, and only a mutation that took is graded.
# ===========================================================================
echo
echo "G21 — #6236: the CIAC authoring lint, an unterminated quote, and a span no backtick closes (V6236-AC1)"
MUTD6236B="$(mktemp -d -t verify-plan-6236b-mut.XXXXXX)"
FIX_LINT="release/tools/tests/fixtures/verify-plan-ciac-lint.md"
FIX_LINTC="release/tools/tests/fixtures/verify-plan-ciac-lint-control.md"
FIX_LINTM="release/tools/tests/fixtures/verify-plan-ciac-lint-misgraded.md"
FIX_SPAN="release/tools/tests/fixtures/verify-plan-span-syntax.md"
FIX_MARK="release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md"
FIX_MARKC="release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md"
REAL6236B="release/releases/plans/v4/v4.43_RELEASE_PLAN.md"
LINT_OUT=""
LINT_RC=0
# lint_run <tool> <fixture-path> — sets LINT_OUT and LINT_RC in the CURRENT shell, for the
# same reason vrp_run does: a subshell would assign LINT_RC and discard it.
lint_run() {
  set +e
  LINT_OUT="$("$1" --ciac-lint --root "$REPO_ROOT" "$REPO_ROOT/$2" 2>/dev/null)"
  LINT_RC=$?
  set -e
}
# lint_of <lint-output> <id> — "<status> <flag>" of one CIAC, from its own line; empty when absent.
lint_of() { local l; l="$(awk -F'\t' -v id="$2" '$1 == "CIAC-LINT" && $2 == id { print $3 " " $4 }' <<<"$1")"; printf '%s' "${l%%$'\n'*}"; }
# lint_sum <lint-output> — the summary line's five counts, space-separated.
lint_sum() { local l; l="$(awk -F'\t' '$1 == "CIAC-LINT-SUMMARY" { print $2 " " $3 " " $4 " " $5 " " $6 }' <<<"$1")"; printf '%s' "${l%%$'\n'*}"; }
# m21 <label> <stem> <sites> <sed-expr>... — m20's contract: the mutant in MUT_PATH, and
# MUT_TOOK only when it applied at exactly <sites> lines.
m21() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD6236B/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}

# --- G21-0: DENOMINATOR FIRST — each fixture still declares what the arms below grade. ---
G21_DEN="$(grep -c -E '^- \[ \] (\*\*)?CIAC-[0-9]+' "$REPO_ROOT/$FIX_LINT" || true)/$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_LINTC" || true)/$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_LINTM" || true)/$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_SPAN" || true)/$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_SPAN" || true)"
[ "$G21_DEN" = "22/9/4/5/4" ] \
  && ok "G21-0 V6236-AC1 the fixtures still declare what the arms grade: 22 flag-set entries, 9 control, 4 regression, and 5 rows + 4 CIACs of span syntax (without them every arm below is vacuous)" \
  || bad "G21-0 V6236-AC1 the fixtures declare $G21_DEN (want 22/9/4/5/4); the arms below would grade the wrong population"

# --- V6236-AC1, the control twin: every entry lints clean, or declared naming its evidence. ---
lint_run "$VERIFY" "$FIX_LINTC"; LOUT_C="$LINT_OUT"; LRC_C="$LINT_RC"
G21_BAD=""
for g21i in 1 2 3 4 5; do [ "$(lint_of "$LOUT_C" "CIAC-$g21i")" = "CLEAN -" ] || G21_BAD="$G21_BAD CIAC-$g21i=[$(lint_of "$LOUT_C" "CIAC-$g21i")]"; done
for g21i in 6 7 8 9; do [ "$(lint_of "$LOUT_C" "CIAC-$g21i")" = "DECLARED -" ] || G21_BAD="$G21_BAD CIAC-$g21i=[$(lint_of "$LOUT_C" "CIAC-$g21i")]"; done
[ "$LRC_C" -eq 0 ] && [ -z "$G21_BAD" ] && [ "$(lint_sum "$LOUT_C")" = "declared=9 parsed=9 clean=5 declared-deferral=4 flagged=0" ] \
  && ok "V6236-AC1 CONTROL — the control twin lints with no flag and exits 0: a count, a test, a match, an emphasised null and a scope assertion read CLEAN, and declarations naming a path, an arm label, and a criterion for each spanned issue in each reference form read DECLARED" \
  || bad "V6236-AC1 CONTROL — rc=$LRC_C, summary '$(lint_sum "$LOUT_C")', mismatches:${G21_BAD:- none} (want rc 0 and declared=9 parsed=9 clean=5 declared-deferral=4 flagged=0)"
grep -q -F "$(printf 'CIAC-LINT-SET\tCIAC-1 CIAC-2 CIAC-3 CIAC-4 CIAC-5 CIAC-6 CIAC-7 CIAC-8 CIAC-9')" <<<"$LOUT_C" \
  && ok "V6236-AC1 CONTROL — the lint prints the plan's declared CIAC set, which a Stage 9 reader needs to tell no CIAC from no record" \
  || bad "V6236-AC1 CONTROL — the declared-set line is missing or wrong: '$(grep -F 'CIAC-LINT-SET' <<<"$LOUT_C" || true)'"

# --- V6236-AC1, the flag set: each entry carries one defect, and the lint names it. ---
lint_run "$VERIFY" "$FIX_LINT"; LOUT_F="$LINT_OUT"; LRC_F="$LINT_RC"
G21_WANT='CIAC-1=CLEAN -|CIAC-2=FLAG not-runnable:python3|CIAC-3=FLAG no-runnable-command|CIAC-4=CLEAN -|CIAC-5=FLAG multi-limb|CIAC-6=FLAG stdin-reader:grep|CIAC-7=FLAG bare-verb:grep|CIAC-8=FLAG multi-limb|CIAC-9=FLAG multi-comparator|CIAC-10=CLEAN -|CIAC-11=CLEAN -|CIAC-12=FLAG declared-without-evidence|CIAC-13=CLEAN -|CIAC-14=FLAG shell-operator:||CIAC-15=FLAG unterminated-quote:"|CIAC-16=FLAG no-threshold:grep|CIAC-17=FLAG no-comparator:cat|CIAC-18=FLAG no-operand:test|CIAC-19=FLAG no-runnable-command|CIAC-20=FLAG unbackticked-command|CIAC-21=FLAG evidence-misses-spanned-issue:#972|CIAC-22=FLAG declared-without-evidence'
G21_BAD=""
G21_N=0
for g21i in $(seq 1 22); do
  G21_EXP="${G21_WANT#*CIAC-$g21i=}"; G21_EXP="${G21_EXP%%|CIAC-*}"
  G21_N=$((G21_N + 1))
  [ "$(lint_of "$LOUT_F" "CIAC-$g21i")" = "$G21_EXP" ] || G21_BAD="$G21_BAD CIAC-$g21i=[$(lint_of "$LOUT_F" "CIAC-$g21i")] want [$G21_EXP];"
done
[ "$LRC_F" -eq 3 ] && [ "$G21_N" -eq 22 ] && [ -z "$G21_BAD" ] && [ "$(lint_sum "$LOUT_F")" = "declared=22 parsed=22 clean=5 declared-deferral=0 flagged=17" ] \
  && ok "V6236-AC1 FLAGS — the lint names each entry's defect, 17 flags over 22 entries, and exits 3, and reads clean the three whose form the grader now reads (a 'method' word ahead of the marker, a method on the next line, an unbolded id): a refused tool, prose, several commands, a stdin reader, a bare verb, comparators that disagree, a bare declaration, a pipeline, an unterminated quote, a count with no comparator the grader reads, a reader whose exit is not its claim, a primary with no operand, an unclosed span, verb-initial prose, a declaration missing a spanned issue, and a reason in place of a surface" \
  || bad "V6236-AC1 FLAGS — rc=$LRC_F, summary '$(lint_sum "$LOUT_F")', mismatches:${G21_BAD:- none} (want rc 3 and declared=22 parsed=22 clean=5 declared-deferral=0 flagged=17)"
[ "$(lint_of "$LOUT_F" CIAC-13)" = "CLEAN -" ] \
  && ok "V6236-AC1 DEFERRAL READ — a deferral phrase inside the probe is the probe's own pattern: the lint reads the deferral outside every span led by an allowlisted verb, as the executor does, so CIAC-13 lints CLEAN" \
  || bad "V6236-AC1 DEFERRAL READ — CIAC-13 reads '$(lint_of "$LOUT_F" CIAC-13)' (want CLEAN -)"
[ "$(lint_of "$LOUT_F" CIAC-20)" = "FLAG unbackticked-command" ] && [ "$(lint_of "$LOUT_F" CIAC-19)" = "FLAG no-runnable-command" ] \
  && ok "V6236-AC1 COMMAND READ — verb-initial prose is flagged because the executor reads its words as a command, and a span no backtick closes is prose to the lint as it is to the handlers" \
  || bad "V6236-AC1 COMMAND READ — CIAC-20 '$(lint_of "$LOUT_F" CIAC-20)', CIAC-19 '$(lint_of "$LOUT_F" CIAC-19)' (want FLAG unbackticked-command and FLAG no-runnable-command)"

# --- V6236-AC1, the regression fixture: the lint flags exactly the CIACs the grader cannot grade. ---
lint_run "$VERIFY" "$FIX_LINTM"; LOUT_M="$LINT_OUT"; LRC_M="$LINT_RC"
vrp_run "$VERIFY" "$FIX_LINTM"; J21M="$VRP_JSON"
G21_LINT="$(lint_of "$LOUT_M" CIAC-1)|$(lint_of "$LOUT_M" CIAC-2)|$(lint_of "$LOUT_M" CIAC-3)|$(lint_of "$LOUT_M" CIAC-4)"
G21_GRADE="$(g20_fvo "$J21M" "$G20_CIAC" CIAC-1)|$(g20_fvo "$J21M" "$G20_CIAC" CIAC-2)|$(g20_fvo "$J21M" "$G20_CIAC" CIAC-3)|$(g20_fvo "$J21M" "$G20_CIAC" CIAC-4)"
[ "$G21_LINT" = "FLAG no-threshold:grep|CLEAN -|FLAG no-threshold:grep|FLAG no-threshold:grep" ] && [ "$LRC_M" -eq 3 ] \
  && ok "V6236-AC1 REGRESSION — a count with no comparator the grader reads is flagged (CIAC-1, CIAC-3, CIAC-4), and an emphasised comparator the grader reads is clean (CIAC-2)" \
  || bad "V6236-AC1 REGRESSION — lint '$G21_LINT', rc $LRC_M (want FLAG no-threshold:grep|CLEAN -|FLAG no-threshold:grep|FLAG no-threshold:grep, rc 3)"
G21_NOCMP="but not graded — no comparator was read: the method states none in the comparator vocabulary; the exit status of a search says only whether it matched)"
[ "$G21_GRADE" = "integration/ERROR/count-without-comparator:grep (ran: count=0, $G21_NOCMP|integration/PASS/co-occurrence count=0 (== 0)|integration/ERROR/count-without-comparator:grep (ran: count=0, $G21_NOCMP|integration/ERROR/count-without-comparator:grep (ran: count=1, $G21_NOCMP" ] \
  && ok "V6236-AC1 REGRESSION CONTROL — the grader declines exactly the three the lint flags, each an ERROR that gives its count, while the clean one is graded on its comparator" \
  || bad "V6236-AC1 REGRESSION CONTROL — the grader reads '$G21_GRADE'"

# --- V6236-AC1, NON-SYNTHETIC: the release #6236 was filed from. Denominator first. ---
if [ ! -f "$REPO_ROOT/$REAL6236B" ]; then
  bad "V6236-AC1 PRECONDITION — replay target absent: $REAL6236B (relocated or renamed?)"
elif [ "$(grep -c -F '**CIAC-' "$REPO_ROOT/$REAL6236B" || true)" -lt 5 ]; then
  bad "V6236-AC1 VACUOUS — the replay target declares fewer than 5 bold CIAC entries"
else
  lint_run "$VERIFY" "$REAL6236B"
  [ "$LINT_RC" -eq 3 ] && [ "$(lint_sum "$LINT_OUT")" = "declared=5 parsed=5 clean=0 declared-deferral=0 flagged=5" ] \
    && [ "$(lint_of "$LINT_OUT" CIAC-1)" = "FLAG not-runnable:python3" ] && [ "$(lint_of "$LINT_OUT" CIAC-2)" = "FLAG not-runnable:deploy.sh" ] \
    && ok "V6236-AC1 NON-SYNTHETIC — the plan the card cites lints 5 of 5 CIACs flagged at authoring, the tool refusals by the tool the grader names" \
    || bad "V6236-AC1 NON-SYNTHETIC — rc $LINT_RC, summary '$(lint_sum "$LINT_OUT")', CIAC-1 '$(lint_of "$LINT_OUT" CIAC-1)', CIAC-2 '$(lint_of "$LINT_OUT" CIAC-2)'"
fi

# --- V6236-AC1 RUNS NOTHING: no runner in the lint's bodies, and no trace from a lint run. ---
G21_BODIES="$(sed -n -e '/^ciac_declared_ids()/,/^}/p' -e '/^clause_leftover()/,/^}/p' -e '/^_ciac_lint_say()/,/^}/p' -e '/^_ciac_lint_evidence()/,/^}/p' -e '/^_ciac_lint_one()/,/^}/p' -e '/^ciac_lint()/,/^}/p' "$VERIFY")"
G21_RUNNERS="$(grep -c -E 'eval_free_run|handle_integration|handle_per_issue|grade_limbs|dispatch_check|deploy_check_exit_code|EVENT_WRITER|DEPLOY_CHECK' <<<"$G21_BODIES" || true)"
G21_SENS="$(sed -n '/^handle_integration()/,/^}/p' "$VERIFY" | grep -c -F 'eval_free_run' || true)"
[ "$(wc -l <<<"$G21_BODIES" | tr -d ' ')" -ge 60 ] && [ "$G21_RUNNERS" = 0 ] && [ "$G21_SENS" -ge 1 ] \
  && ok "V6236-AC1 RUNS NOTHING — the lint's six bodies name no runner, no dispatch and no delegation target (sensitivity: the cross-issue handler's body names eval_free_run $G21_SENS time(s))" \
  || bad "V6236-AC1 RUNS NOTHING — the lint's bodies name a runner $G21_RUNNERS time(s), or were not read ($(wc -l <<<"$G21_BODIES" | tr -d ' ') lines), or the sensitivity arm read $G21_SENS"
G21_ONE="$(grep -c -E "IFS='\`'|split\([^)]*\"\`\"|tr '\`'" <<<"$G21_BODIES" || true)"
G21_CALLS="$(grep -c -E 'method_spans|method_limbs|extract_command' <<<"$G21_BODIES" || true)"
[ "$G21_ONE" = 0 ] && [ "$G21_CALLS" -ge 2 ] \
  && ok "V6236-AC1 ONE SPLITTER — the lint splits no method itself: it reads spans and commands through method_spans, method_limbs and extract_command ($G21_CALLS call line(s))" \
  || bad "V6236-AC1 ONE SPLITTER — the lint's bodies carry $G21_ONE backtick split(s) of their own and $G21_CALLS call line(s) to the shared splitter"
G21STUB="$(mktemp -d -t verify-plan-6236b-stub.XXXXXX)"
mkdir -p "$G21STUB/core/deploy" "$G21STUB/release/tools" "$G21STUB/plan"
cp "$VERIFY" "$G21STUB/release/tools/"
printf '#!/usr/bin/env bash\ntouch "%s/deploy-ran"\nexit 0\n' "$G21STUB" > "$G21STUB/core/deploy/deploy.sh"
printf '#!/usr/bin/env bash\ntouch "%s/event-ran"\nexit 0\n' "$G21STUB" > "$G21STUB/release/tools/append-pipeline-event.sh"
chmod +x "$G21STUB/core/deploy/deploy.sh" "$G21STUB/release/tools/append-pipeline-event.sh"
cat > "$G21STUB/plan/p.md" <<'EOF'
# stub plan
## Verification Plan
**#990 — a declared deploy row**
| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `bash core/deploy/deploy.sh --check` | in-sync |
## Cross-Issue Acceptance Criteria
- [ ] **CIAC-1 (#990 × #991 on `stub`):** a deploy invocation. *Method:* `bash core/deploy/deploy.sh --check` exits 0.
- [ ] **CIAC-2 (#990 × #991 on `stub`):** a runtime-suite declaration. *Method:* suite-skip for the stub runtime.
- [ ] **CIAC-3 (#990 × #991 on `stub`):** a count. *Method:* `grep -c -F "CIAC-3" plan/p.md` at least 1.
EOF
set +e
"$G21STUB/release/tools/verify-release-plan.sh" --ciac-lint --root "$G21STUB" "$G21STUB/plan/p.md" >/dev/null 2>&1 </dev/null
G21_LRC=$?
set -e
G21_TRACE_LINT="$( [ -e "$G21STUB/deploy-ran" ] && printf deploy; [ -e "$G21STUB/event-ran" ] && printf event; true )"
set +e
"$G21STUB/release/tools/verify-release-plan.sh" --format=json --emit-events --root "$G21STUB" "$G21STUB/plan/p.md" >/dev/null 2>&1 </dev/null
set -e
G21_TRACE_RUN="$( [ -e "$G21STUB/deploy-ran" ] && printf deploy; true )"
[ -z "$G21_TRACE_LINT" ] && [ "$G21_LRC" -eq 3 ] && [ "$G21_TRACE_RUN" = deploy ] \
  && ok "V6236-AC1 RUNS NOTHING (dynamic) — a lint run over a plan naming the deploy check leaves no trace of the deploy check or the event writer, and a normal run of the same plan does run the deploy check (sensitivity)" \
  || bad "V6236-AC1 RUNS NOTHING (dynamic) — lint trace '$G21_TRACE_LINT', lint rc $G21_LRC, normal-run trace '$G21_TRACE_RUN' (want none, 3, deploy)"
rm -rf "$G21STUB"

# --- D55: an unterminated quote reads ERROR naming the quote; a genuine operator stays UNRUNNABLE. ---
vrp_run "$VERIFY" "$FIX_SPAN"; J21S="$VRP_JSON"; RC21S="$VRP_RC"
G21_GOT="$(g20_fvo "$J21S" "$G20_CIAC" CIAC-1)"
case "$G21_GOT" in
  integration/ERROR/unterminated-quote:*) ok "G21 D55 CIAC-1 — an unterminated quote on the cross-issue route reads ERROR, naming the quote" ;;
  *) bad "G21 D55 CIAC-1 — got '$G21_GOT' (want integration/ERROR/unterminated-quote:...)" ;;
esac
G21_GOT="$(g20_fvo "$J21S" "$G20_CIAC" CIAC-2)"
case "$G21_GOT" in
  "integration/ERROR/limbs run 0 of 2: limb 1 python3 did not run (outside the verb set); limb 2 grep ERROR unterminated-quote:"*) ok "G21 D55 CIAC-2 — as the designated command of a method naming two, an unterminated quote reads ERROR, and no command in the method ran" ;;
  *) bad "G21 D55 CIAC-2 — got '$G21_GOT' (want integration/ERROR/limbs run 0 of 2: ... grep ERROR unterminated-quote:...)" ;;
esac
G21_GOT="$(g20_fvo "$J21S" '#985' AC-5)"
case "$G21_GOT" in
  "per-issue/UNRUNNABLE/shell-operator:|"*) ok "G21 D55 CONTROL — a genuine shell operator outside quotes stays UNRUNNABLE, naming the operator" ;;
  *) bad "G21 D55 CONTROL — AC-5 got '$G21_GOT' (want per-issue/UNRUNNABLE/shell-operator:|...)" ;;
esac
[ "$RC21S" -eq 3 ] \
  && ok "G21 D55 — the unterminated quote fails the run, like every other could-not-read row (exit 3)" \
  || bad "G21 D55 — the span-syntax fixture exits $RC21S (want 3)"

# --- D38: a command inside a span no backtick closes runs on no route. ---
G21_A1="$(g20_fvo "$J21S" '#985' AC-1)"; G21_A2="$(g20_fvo "$J21S" '#985' AC-2)"
[ "$G21_A1" = "per-issue/SKIP/no-executable-command-in-method" ] && [ "$G21_A2" = "per-issue/SKIP/no-executable-command-in-method" ] \
  && ok "G21 D38 CLOSED SPAN — an unclosed span is prose on the per-issue keyword route (AC-1) and the residual route (AC-2): no command runs, and the row is the no-command SKIP" \
  || bad "G21 D38 CLOSED SPAN — AC-1 '$G21_A1', AC-2 '$G21_A2' (want per-issue/SKIP/no-executable-command-in-method twice)"
G21_GOT="$(g20_fvo "$J21S" '#985' AC-3)"
case "$G21_GOT" in
  */UNRUNNABLE/tool-invocation-outside-executor-allowlist:python3*) ok "G21 D38 CLOSED SPAN — beside a tool, an unclosed command is never the designated command: the tool is named and nothing runs (AC-3)" ;;
  *) bad "G21 D38 CLOSED SPAN — AC-3 got '$G21_GOT' (want .../UNRUNNABLE/tool-invocation-outside-executor-allowlist:python3...)" ;;
esac
G21_GOT="$(g20_fvo "$J21S" "$G20_CIAC" CIAC-3)"
[ "$G21_GOT" = "integration/SKIP/documented-decision-method (no runnable command)" ] \
  && ok "G21 D38 CLOSED SPAN — on the cross-issue route an unclosed command is prose too (CIAC-3)" \
  || bad "G21 D38 CLOSED SPAN — CIAC-3 got '$G21_GOT' (want integration/SKIP/documented-decision-method (no runnable command))"
G21_C1="$(g20_fvo "$J21S" '#985' AC-4)"; G21_C2="$(g20_fv "$J21S" "$G20_CIAC" CIAC-4 verdict)"
[ "$G21_C1" = "per-issue/PASS/command-succeeded" ] && [ "$G21_C2" = PASS ] \
  && ok "G21 D38 CLOSED SPAN CONTROL — the same commands, closed, run and pass on both routes" \
  || bad "G21 D38 CLOSED SPAN CONTROL — AC-4 '$G21_C1', CIAC-4 '$G21_C2' (want per-issue/PASS/command-succeeded and PASS)"

# --- D38, the deferral readers: a span no backtick closes is prose to them too, so a deferral written there is read. ---
FIX_SDEF="release/tools/tests/fixtures/verify-plan-span-deferral.md"
vrp_run "$VERIFY" "$FIX_SDEF"; J21D="$VRP_JSON"; RC21D="$VRP_RC"
lint_run "$VERIFY" "$FIX_SDEF"; LOUT_D="$LINT_OUT"; LRC_D="$LINT_RC"
[ "$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_SDEF" || true)" = "3" ] && [ "$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_SDEF" || true)" = "3" ] \
   && [ "$(acs_of "$J21D")" = "3" ] && [ "$(ciacs_of "$J21D")" = "3" ] \
  && ok "G21 D38 DEFERRAL-0 SENSITIVITY — the span-deferral fixture declares and emits 3 rows and 3 CIACs (the arms below grade real records)" \
  || bad "G21 D38 DEFERRAL-0 the span-deferral fixture declares $(grep -c -F '| AC-' "$REPO_ROOT/$FIX_SDEF" || true) rows and $(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_SDEF" || true) CIACs, and emits $(acs_of "$J21D") and $(ciacs_of "$J21D") (expected 3 and 3)"
G21_D1="$(g20_fvo "$J21D" '#988' AC-1)"; G21_D2="$(g20_fvo "$J21D" '#988' AC-2)"
[ "$G21_D1" = "deferred/SKIP/declared-deferred" ] && [ "$G21_D2" = "deferred/SKIP/declared-deferred" ] \
  && ok "G21 D38 DEFERRAL READ — a deferral written in a span no backtick closes is read, never hidden: the only span unclosed (AC-1), and an unclosed piece led by a verb after a closed probe (AC-2), each read the declared-deferred SKIP, never the probe's PASS" \
  || bad "G21 D38 DEFERRAL READ — AC-1 '$G21_D1', AC-2 '$G21_D2' (want deferred/SKIP/declared-deferred twice)"
G21_E1="$(g20_fvo "$J21D" "$G20_CIAC" CIAC-1)"; G21_E2="$(g20_fvo "$J21D" "$G20_CIAC" CIAC-2)"
[ "$G21_E1" = "integration/SKIP/declared-deferred" ] && [ "$G21_E2" = "integration/SKIP/declared-deferred" ] \
   && [ "$(lint_of "$LOUT_D" CIAC-1)" = "DECLARED -" ] && [ "$(lint_of "$LOUT_D" CIAC-2)" = "DECLARED -" ] && [ "$LRC_D" -eq 0 ] \
  && ok "G21 D38 DEFERRAL READ — on the cross-issue route the same two shapes read the declared-deferred SKIP, and the lint reads each DECLARED, naming its evidence, and exits 0: the lint and the handlers read the deferral where the one splitter says the spans are" \
  || bad "G21 D38 DEFERRAL READ — CIAC-1 '$G21_E1', CIAC-2 '$G21_E2'; lint CIAC-1 '$(lint_of "$LOUT_D" CIAC-1)', CIAC-2 '$(lint_of "$LOUT_D" CIAC-2)', rc $LRC_D (want integration/SKIP/declared-deferred twice, DECLARED twice, rc 0)"
[ "$(g20_fvo "$J21D" '#988' AC-3)" = "deferred/SKIP/declared-deferred" ] && [ "$(g20_fvo "$J21D" "$G20_CIAC" CIAC-3)" = "integration/SKIP/declared-deferred" ] \
   && [ "$(lint_of "$LOUT_D" CIAC-3)" = "DECLARED -" ] && [ "$RC21D" -eq 0 ] \
  && ok "G21 D38 DEFERRAL CONTROL — the same deferral in prose reads declared-deferred on both routes and lints DECLARED, and the fixture exits 0" \
  || bad "G21 D38 DEFERRAL CONTROL — AC-3 '$(g20_fvo "$J21D" '#988' AC-3)', CIAC-3 '$(g20_fvo "$J21D" "$G20_CIAC" CIAC-3)', lint '$(lint_of "$LOUT_D" CIAC-3)', rc $RC21D"

# --- SEEDED FAILURES. Each removes one rule and names the answer it must move to. ---
# M1 — the lint's verb check off: a refused tool falls through to the command readers.
m21 "V6236-AC1 M1" g21-m1-lint-verb-check-off 1 's/  if ! is_runnable_verb "\$lead"; then/  if false; then/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_LINT"
  G21_G="$(lint_of "$LINT_OUT" CIAC-2)"
  [ -n "$G21_G" ] && [ "$G21_G" != "FLAG not-runnable:python3" ] \
    && ok "V6236-AC1 M1 detected — without the lint's verb check the refused tool is no longer named ($G21_G)" \
    || bad "V6236-AC1 M1 SURVIVED — CIAC-2 '$G21_G'"
fi
# M2 — the declared-id scan blanked: an entry the grading parser never reads goes unnoticed. Read on
# the marker fixture, which holds three such entries: a row under no method column, a quoted line, a fence.
m21 "V6236-AC1 M2" g21-m2-id-scan-blanked 2 's/id = idat\(s\); print id/id = idat(s); print ""/' 's/print idat\(t\)/print ""/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$VERIFY" "$FIX_MARK"; G21_G="$(lint_of "$LINT_OUT" CIAC-29)|$(lint_of "$LINT_OUT" CIAC-30)|$(lint_of "$LINT_OUT" CIAC-31)"
  lint_run "$MUT_PATH" "$FIX_MARK"
  [ "$G21_G" = "FLAG ciac-unparsed|FLAG ciac-unparsed|FLAG ciac-unparsed" ] && [ "$(lint_of "$LINT_OUT" CIAC-29)$(lint_of "$LINT_OUT" CIAC-30)$(lint_of "$LINT_OUT" CIAC-31)" = "" ] \
     && [ "$(lint_sum "$LINT_OUT")" = "declared=79 parsed=93 clean=49 declared-deferral=0 flagged=44" ] \
    && ok "V6236-AC1 M2 detected — without the independent id scan the entries the parser never reads are silently absent: 79 declared and 43 flagged, where the shipped lint declares 88 and flags those three among 52" \
    || bad "V6236-AC1 M2 SURVIVED — shipped '$G21_G', mutated CIAC-29 '$(lint_of "$LINT_OUT" CIAC-29)', CIAC-30 '$(lint_of "$LINT_OUT" CIAC-30)', CIAC-31 '$(lint_of "$LINT_OUT" CIAC-31)', summary '$(lint_sum "$LINT_OUT")'"
fi
# M3 — the lint reads the deferral on the raw cell: the probe's own pattern reads as a declaration.
m21 "V6236-AC1 M3" g21-m3-deferral-on-raw-cell 1 's/  outside="\$\(method_outside_verb_spans "\$method"\)"/  outside="$method"/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_LINT"
  G21_G="$(lint_of "$LINT_OUT" CIAC-13)"
  [ -n "$G21_G" ] && [ "$G21_G" != "CLEAN -" ] \
    && ok "V6236-AC1 M3 detected — read on the raw cell, the probe's own pattern reads as a declaration and CIAC-13 is no longer clean ($G21_G)" \
    || bad "V6236-AC1 M3 SURVIVED — CIAC-13 '$G21_G'"
fi
# M4 — the rule for a count with no comparator off: CIAC-1 falls to the rule for a search, and loses its own name.
m21 "V6236-AC1 M4" g21-m4-no-threshold-off 1 's/if count_mode_cmd "\$cmd"; then _ciac_lint_say/if false; then _ciac_lint_say/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_LINTM"
  [ "$(lint_of "$LINT_OUT" CIAC-1)" = "FLAG no-comparator:grep" ] \
    && ok "V6236-AC1 M4 detected — without the rule the count is flagged as a search with no comparator, and no longer as a count that states no threshold" \
    || bad "V6236-AC1 M4 SURVIVED — CIAC-1 '$(lint_of "$LINT_OUT" CIAC-1)'"
fi
# M5 — the closure line in the one splitter removed: an unclosed command runs again.
m21 "G21 D38 M5" g21-m5-closure-removed 1 's/if \[ "\$\{#ticks\}" -le "\$\(\(i - 2\)\)" \]; then cls=mention/if false; then cls=mention/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_SPAN"; JM21_5="$VRP_JSON"
  if mutant_ran "G21 D38 M5"; then
    G21_M5="$(g20_fvo "$JM21_5" '#985' AC-1)|$(g20_fvo "$JM21_5" '#985' AC-2)|$(g20_fvo "$JM21_5" "$G20_CIAC" CIAC-3)"
    case "$G21_M5" in
      "per-issue/ERROR/count-without-comparator:grep (ran: count=2, "*"|per-issue/PASS/command-succeeded|integration/ERROR/count-without-comparator:grep (ran: count=1, "*) true ;; *) false ;; esac \
      && ok "G21 D38 M5 detected — without the closure line the unclosed commands run on the keyword, residual and cross-issue routes: a quiet search passes, and two counts are read and have nothing to be compared with" \
      || bad "G21 D38 M5 SURVIVED — AC-1 '$(g20_fvo "$JM21_5" '#985' AC-1)', AC-2 '$(g20_fvo "$JM21_5" '#985' AC-2)', CIAC-3 '$(g20_fvo "$JM21_5" "$G20_CIAC" CIAC-3)'"
  fi
fi
# M6 — the refusal's quote arm read as can't-run-here: the quote no longer fails the run.
m21 "G21 D55 M6" g21-m6-quote-as-unrunnable 1 's/"\$VERDICT_ERROR" "\$\(unreadable_observed "unterminated-quote:/"$VERDICT_UNRUNNABLE" "$(unreadable_observed "unterminated-quote:/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_SPAN"; JM21_6="$VRP_JSON"; RCM21_6="$VRP_RC"
  if mutant_ran "G21 D55 M6"; then
    [ "$(g20_fv "$JM21_6" "$G20_CIAC" CIAC-1 verdict)" = UNRUNNABLE ] && [ "$RCM21_6" -eq 0 ] \
      && ok "G21 D55 M6 detected — with the quote read as can't-run-here, CIAC-1 reads UNRUNNABLE and the fixture exits 0: the D55 arms read the refusal's own verdict" \
      || bad "G21 D55 M6 SURVIVED — CIAC-1 '$(g20_fvo "$JM21_6" "$G20_CIAC" CIAC-1)', rc $RCM21_6"
  fi
fi
# M7 — the evidence rule's per-spanned-issue test removed: one issue's criterion vouches for two.
m21 "V6236-AC1 M7" g21-m7-per-issue-evidence-off 1 's/\[ -z "\$miss" \] \|\| \{/true || {/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_LINT"
  [ "$(lint_of "$LINT_OUT" CIAC-21)" = "DECLARED -" ] \
    && ok "V6236-AC1 M7 detected — without the per-spanned-issue test one issue's criterion passes as the evidence for a CIAC over two" \
    || bad "V6236-AC1 M7 SURVIVED — CIAC-21 '$(lint_of "$LINT_OUT" CIAC-21)'"
fi
# M8 — the deferral readers blank an unclosed piece again: a deferral written there is hidden.
m21 "G21 D38 M8" g21-m8-unclosed-piece-blanked 1 's/if \(i < n && w\[1\] != ""/if (w[1] != ""/'
if [ "$MUT_TOOK" = 1 ]; then
  vrp_run "$MUT_PATH" "$FIX_SDEF"; JM21_8="$VRP_JSON"
  if mutant_ran "G21 D38 M8"; then
    lint_run "$MUT_PATH" "$FIX_SDEF"
    [ "$(g20_fv "$JM21_8" '#988' AC-2 verdict)" = PASS ] && [ "$(g20_fv "$JM21_8" "$G20_CIAC" CIAC-2 verdict)" = PASS ] && [ "$(lint_of "$LINT_OUT" CIAC-2)" = "CLEAN -" ] \
      && ok "G21 D38 M8 detected — with the unclosed piece blanked again the deferral is hidden: AC-2 and CIAC-2 read their probe's PASS, and the lint reads CIAC-2 CLEAN" \
      || bad "G21 D38 M8 SURVIVED — AC-2 '$(g20_fvo "$JM21_8" '#988' AC-2)', CIAC-2 '$(g20_fvo "$JM21_8" "$G20_CIAC" CIAC-2)', lint '$(lint_of "$LINT_OUT" CIAC-2)'"
  fi
fi
rm -rf "$MUTD6236B"

# ===========================================================================
# G22 — A LIMB THE VERIFIER DOES NOT GRADE NEVER LEAVES A ROW AT PLAIN PASS
#       (V6837-AC4r, V6848-AC2u).
#
# Two populations reach the one rule. A limb no command grades is DECLARED in the
# method -- `[READER-GRADED — <what a reader grades>]`, read by its opening token in
# the spellings an author types, or the bare upper-case word READER-GRADED authors
# already write -- and the verifier names it "reader-graded did not run (declared for a
# reader)". A closed span the tool catalog does not name, but shaped as an invocation
# (a path, or a word followed by an option), is named beside a designated command as a
# command that did not run, "not a recognised command"; the grep and awk kin an author
# writes for a count are catalogued. Those words are read as written (D70): a path's
# segments may carry any character but /, never .., a word may carry +, and an option is
# - or -- then a letter or a digit. Either keeps the row off plain PASS: a FAIL or
# ERROR from the designated command stands, and a designated PASS takes the can't-run
# slot. The designated command's comparator is the one written after it, up to the next
# limb, on the one-command path too; beside reader limbs only, a window stating none
# reads the method with the reader text cut, and a comparator written only in a reader
# limb is ERROR. Every route names the same limbs -- per-issue, cross-issue, scope and
# the declared deploy check -- and the CIAC authoring lint reads a reader limb as the
# flag reader-limb and a second command, catalogued or invocation-shaped, as
# multi-limb. The rows the rule must not move are pinned beside the ones it must.
#
# The fixture's counts come from its own data section; a null whose pattern would match
# its own cell reads the sibling multi-limb fixture, which G22-0 checks carries none of
# those strings. Its scope rows run on a two-path seam, and the declared deploy route
# runs in a temp stub root whose check exits 0 (G18's pattern). Every record is read by
# issue and id together, since the three issues reuse AC ids, and every arm first
# requires the record it grades. Each seeded failure is proved to apply at exactly its
# sites, and only a mutation that took is graded.
# ===========================================================================
echo
echo "G22 — #6837 and #6848: a limb the verifier does not grade never leaves a row at plain PASS (V6837-AC4r, V6848-AC2u)"
MUTD22="$(mktemp -d -t verify-plan-d67-mut.XXXXXX)"
SEAMD22="$(mktemp -d -t verify-plan-d67-seam.XXXXXX)"
G22D="$(mktemp -d -t verify-plan-d67-deploy.XXXXXX)"
FIX_READER="release/tools/tests/fixtures/verify-plan-reader-limb.md"
G22_SIB="release/tools/tests/fixtures/verify-plan-multi-limb.md"
printf 'M\trelease/tools/verify-release-plan.sh\nM\trelease/tools/tests/test_verify_release_plan.sh\n' > "$SEAMD22/clean.tsv"
# The slot's value, derived from its one binding line (G16's derivation, restated so this
# group stands on its own).
G22_SLOT="$(sed -n 's/^readonly VERDICT_PARTIAL_SLOT="\$VERDICT_\([A-Z]*\)".*/\1/p' "$VERIFY")"
# g22_fv <json> <issue> <id> — "family/verdict" of one issue-qualified record; "/" when absent.
g22_fv() { printf '%s/%s' "$(g20_fv "$1" "$2" "$3" family)" "$(g20_fv "$1" "$2" "$3" verdict)"; }
# g22_obs <json> <issue> <id> — the record's observed text.
g22_obs() { g20_fv "$1" "$2" "$3" observed; }
# g22_has <json> <issue> <id> <text> — TRUE only when the record's observed text carries <text>.
g22_has() { case "$(g22_obs "$1" "$2" "$3")" in *"$4"*) return 0 ;; *) return 1 ;; esac; }
# g22_slot <json> <issue> <id> — TRUE only when the record reads the derived slot, leading "partial-execution:".
g22_slot() { [ -n "$G22_SLOT" ] && [ "$(g20_fv "$1" "$2" "$3" verdict)" = "$G22_SLOT" ] && case "$(g22_obs "$1" "$2" "$3")" in "partial-execution: limbs run 1 of "*) return 0 ;; *) return 1 ;; esac; }
# g22_run <tool> — VRP_JSON + VRP_RC for the fixture over the two-path seam (g17_seam's contract).
g22_run() { g17_seam "$1" "$FIX_READER" "$SEAMD22/clean.tsv"; }
# m22 <label> <stem> <sites> <sed-expr>... — m16's contract: the mutant in MUT_PATH, and
# MUT_TOOK only when it applied at exactly <sites> lines.
m22() {
  local label="$1" stem="$2" want="$3" dst n e
  shift 3
  dst="$MUTD22/$stem.sh"
  cp "$VERIFY" "$dst"
  for e in "$@"; do sed -i.bak -E "$e" "$dst"; done
  rm -f "$dst.bak"
  chmod +x "$dst"
  MUT_PATH="$dst"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$dst")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}
L990='limb 2 reader-graded did not run (declared for a reader)'
LTAIL='— a limb this verifier did not grade is not a pass'
CTAIL='— a command that did not run is not a pass'

g22_run "$VERIFY"; J22="$VRP_JSON"; RC22="$VRP_RC"
lint_run "$VERIFY" "$FIX_READER"; L22="$LINT_OUT"

# --- G22-0: DENOMINATOR FIRST — the fixture still plants, every row emits, and the sibling nulls are not vacuous. ---
G22_ROWS="$(grep -c -F '| AC-' "$REPO_ROOT/$FIX_READER" || true)"
G22_CIACS="$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_READER" || true)"
G22_DATA="$(grep -c -E '^(ALPHA|BETA)-TOKEN ' "$REPO_ROOT/$FIX_READER" || true)"
[ "${G22_ROWS:-0}" -eq 68 ] && [ "${G22_CIACS:-0}" -eq 9 ] && [ "${G22_DATA:-0}" -eq 4 ] \
   && [ "$(acs_of "$J22")" = "68" ] && [ "$(ciacs_of "$J22")" = "9" ] && [ "$RC22" -eq 3 ] \
  && ok "G22-0 SENSITIVITY — the fixture declares and emits 68 rows and 9 CIACs, over a data section of 2 + 2 token lines, and its FAIL and ERROR rows reach the exit (3)" \
  || bad "G22-0 declared rows=${G22_ROWS:-0} CIACs=${G22_CIACS:-0} data=${G22_DATA:-0}, emitted AC=$(acs_of "$J22") CIAC=$(ciacs_of "$J22"), rc=$RC22 (expected 68, 9, 4, 68, 9, 3)"
G22_SIBOK=1
for g22s in '[READER-GRADED — pattern' 'READER-GRADED' 'at least 9'; do
  [ "$(grep -c -F "$g22s" "$REPO_ROOT/$G22_SIB" || true)" = "0" ] && [ "$(grep -c -F "$g22s" "$REPO_ROOT/$FIX_READER" || true)" -ge 1 ] || G22_SIBOK=0
done
[ "$G22_SIBOK" = 1 ] \
  && ok "G22-0 CONTROL — each null that reads the sibling fixture looks for a string the sibling lacks and this fixture carries, so its zero is measured, not vacuous" \
  || bad "G22-0 the sibling fixture carries a string a null row looks for, or this fixture no longer carries it"

# --- V6837-AC4r: a declared reader-graded limb is named, never run, and never passed. ---
g22_slot "$J22" '#990' AC-1 && g22_has "$J22" '#990' AC-1 "limb 1 grep PASS count=2 (== 2); $L990 $LTAIL" \
  && ok "V6837-AC4r a — a true command beside a declared reader limb reads the slot, naming the limb it did not grade" \
  || bad "V6837-AC4r a — #990 AC-1 $(g22_fv "$J22" '#990' AC-1) '$(g22_obs "$J22" '#990' AC-1)'"
g22_slot "$J22" '#990' AC-2 && g22_has "$J22" '#990' AC-2 "$L990" \
  && ok "V6837-AC4r b — the reader limb's content false: the verifier cannot grade it, so the row still reads the slot" \
  || bad "V6837-AC4r b — #990 AC-2 $(g22_fv "$J22" '#990' AC-2) '$(g22_obs "$J22" '#990' AC-2)'"
[ "$(g22_fv "$J22" '#990' AC-3)" = "per-issue/FAIL" ] && g22_has "$J22" '#990' AC-3 "limbs run 1 of 2: limb 1 grep FAIL count=2 (wanted == 3); $L990" \
  && ok "V6837-AC4r c CONTROL — a false first limb FAILs, with the reader limb listed" \
  || bad "V6837-AC4r c — #990 AC-3 $(g22_fv "$J22" '#990' AC-3) '$(g22_obs "$J22" '#990' AC-3)'"
g22_slot "$J22" '#990' AC-16 && g22_has "$J22" '#990' AC-16 "limbs run 1 of 3: limb 1 grep PASS count=2 (== 2); $L990; limb 3 reader-graded did not run (declared for a reader)" \
   && [ "$(g22_fv "$J22" '#990' AC-17)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#990' AC-17)" = "count=2 (== 2)" ] \
  && ok "V6837-AC4r d — the originating shape, its structural and record limbs declared, reads the slot naming both (limbs run 1 of 3); its undeclared twin reads PASS: the rule keys on the declaration, not on prose" \
  || bad "V6837-AC4r d — #990 AC-16 $(g22_fv "$J22" '#990' AC-16) '$(g22_obs "$J22" '#990' AC-16)'; AC-17 $(g22_fv "$J22" '#990' AC-17) '$(g22_obs "$J22" '#990' AC-17)'"
g22_slot "$J22" '#990' AC-27 && g22_has "$J22" '#990' AC-27 "$L990" \
   && [ "$(g22_fv "$J22" '#990' AC-28)" = "per-issue/SKIP" ] && [ "$(g22_obs "$J22" '#990' AC-28)" = "no-executable-command-in-method" ] \
  && ok "V6837-AC4r d2 — the author's bare upper-case READER-GRADED declares the limb (the slot), and a declared row with no command keeps the no-command SKIP" \
  || bad "V6837-AC4r d2 — #990 AC-27 $(g22_fv "$J22" '#990' AC-27) '$(g22_obs "$J22" '#990' AC-27)'; AC-28 $(g22_fv "$J22" '#990' AC-28) '$(g22_obs "$J22" '#990' AC-28)'"
[ "$(g22_fv "$J22" '#990' AC-4)" = "per-issue/FAIL" ] && g22_has "$J22" '#990' AC-4 "limb 1 grep FAIL count=2 (wanted == 0); $L990" \
  && ok "V6837-AC4r e — the window ends at the marker: a violated null beside a reader limb whose text says 'at least 1' FAILs (wanted == 0)" \
  || bad "V6837-AC4r e — #990 AC-4 $(g22_fv "$J22" '#990' AC-4) '$(g22_obs "$J22" '#990' AC-4)'"
[ "$(g22_fv "$J22" '#990' AC-11)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#990' AC-11)" = "count=0 (== 0)" ] \
   && g22_slot "$J22" '#990' AC-6 && g22_has "$J22" '#990' AC-6 "limb 1 reader-graded did not run (declared for a reader); limb 2 grep PASS count=2 (== 2)" \
  && ok "V6837-AC4r f — a marker inside a probe span is its pattern (PASS), and a marker before the command is limb 1" \
  || bad "V6837-AC4r f — #990 AC-11 $(g22_fv "$J22" '#990' AC-11) '$(g22_obs "$J22" '#990' AC-11)'; AC-6 $(g22_fv "$J22" '#990' AC-6) '$(g22_obs "$J22" '#990' AC-6)'"
g22_slot "$J22" '#990' AC-12 && g22_has "$J22" '#990' AC-12 "$L990; limb 3 grep did not run (only the designated command runs)" \
   && g22_slot "$J22" '#990' AC-13 && g22_slot "$J22" '#990' AC-14 && g22_slot "$J22" '#990' AC-18 \
  && ok "V6837-AC4r g — malformed markers are never PASS: a span inside the marker (named as a command of its own), lower case, an unclosed bracket, and a marker after a stray backtick each read the slot" \
  || bad "V6837-AC4r g — #990 AC-12 $(g22_fv "$J22" '#990' AC-12) '$(g22_obs "$J22" '#990' AC-12)'; AC-13 $(g22_fv "$J22" '#990' AC-13); AC-14 $(g22_fv "$J22" '#990' AC-14); AC-18 $(g22_fv "$J22" '#990' AC-18)"
g22_slot "$J22" '#990' AC-20 && g22_slot "$J22" '#990' AC-21 && g22_slot "$J22" '#990' AC-22 \
  && ok "V6837-AC4r g2 — the spellings an author types declare too: a space or an en dash for the hyphen, and a truncated word, each read the slot" \
  || bad "V6837-AC4r g2 — #990 AC-20 $(g22_fv "$J22" '#990' AC-20); AC-21 $(g22_fv "$J22" '#990' AC-21); AC-22 $(g22_fv "$J22" '#990' AC-22)"
[ "$(g22_fv "$J22" '#990' AC-8)" = "per-issue/SKIP" ] && [ "$(g22_obs "$J22" '#990' AC-8)" = "no-executable-command-in-method" ] \
   && [ "$(g22_fv "$J22" '#990' AC-9)" = "deferred/SKIP" ] \
   && [ "$(g22_fv "$J22" '#990' AC-23)" = "per-issue/SKIP" ] && [ "$(g22_obs "$J22" '#990' AC-23)" = "declared-deferred" ] \
  && ok "V6837-AC4r h — a marker alone reads the no-command SKIP; a declared deferral beside it still wins; and a reader limb whose text says DEFERRED defers the whole row, its false command never run (the reason stage-04 tells authors not to write it)" \
  || bad "V6837-AC4r h — #990 AC-8 $(g22_fv "$J22" '#990' AC-8) '$(g22_obs "$J22" '#990' AC-8)'; AC-9 $(g22_fv "$J22" '#990' AC-9); AC-23 $(g22_fv "$J22" '#990' AC-23) '$(g22_obs "$J22" '#990' AC-23)'"
g22_slot "$J22" "$G20_CIAC" CIAC-1 && g22_has "$J22" "$G20_CIAC" CIAC-1 "$L990" && [ "$(lint_of "$L22" CIAC-1)" = "FLAG reader-limb" ] \
   && [ "$(g22_fv "$J22" "$G20_CIAC" CIAC-2)" = "integration/PASS" ] && [ "$(lint_of "$L22" CIAC-2)" = "CLEAN -" ] \
  && ok "V6837-AC4r i — lint parity on the cross-issue route: a reader limb reads the slot and lints FLAG reader-limb; an undeclared one-command CIAC reads PASS and lints CLEAN" \
  || bad "V6837-AC4r i — CIAC-1 $(g22_fv "$J22" "$G20_CIAC" CIAC-1) lint '$(lint_of "$L22" CIAC-1)'; CIAC-2 $(g22_fv "$J22" "$G20_CIAC" CIAC-2) lint '$(lint_of "$L22" CIAC-2)'"
g22_slot "$J22" '#991' AC-10 && g22_has "$J22" '#991' AC-10 "limb 1 git PASS scope count=0 (== 0) over 2 changed path(s) in the release diff; $L990 $LTAIL" \
   && g22_slot "$J22" "$G20_CIAC" CIAC-5 && [ "$(lint_of "$L22" CIAC-5)" = "FLAG reader-limb" ] \
   && [ "$(g22_fv "$J22" '#991' AC-13)" = "unrunnable/UNRUNNABLE" ] && g22_has "$J22" '#991' AC-13 "tool-invocation-outside-executor-allowlist:git " \
  && ok "V6837-AC4r j — a scope assertion beside a reader limb reads the slot naming it, not an ambiguous comparator (CIAC-5 lints reader-limb); one whose only comparator is the reader's keeps the tool decline, UNRUNNABLE naming git" \
  || bad "V6837-AC4r j — #991 AC-10 $(g22_fv "$J22" '#991' AC-10) '$(g22_obs "$J22" '#991' AC-10)'; CIAC-5 $(g22_fv "$J22" "$G20_CIAC" CIAC-5) lint '$(lint_of "$L22" CIAC-5)'; AC-13 $(g22_fv "$J22" '#991' AC-13) '$(g22_obs "$J22" '#991' AC-13)'"
G22_K=1
for g22k in AC-1 AC-2; do
  { [ "$(g22_fv "$J22" '#992' "$g22k")" = "per-issue/ERROR" ] && g22_has "$J22" '#992' "$g22k" "comparator-ambiguous"; } || G22_K=0
done
[ "$G22_K" = 1 ] && [ "$(g22_fv "$J22" '#992' AC-3)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#992' AC-3)" = "count=2 (== 2)" ] \
   && [ "$(g22_fv "$J22" '#992' AC-4)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#992' AC-4)" = "count=0 (== 0)" ] \
   && [ "$(g22_fv "$J22" '#992' AC-5)" = "per-issue/FAIL" ] && [ "$(g22_obs "$J22" '#992' AC-5)" = "count=2 (wanted == 3)" ] \
  && ok "V6837-AC4r k — a one-command row is graded on the comparator written after its command: two that disagree read ERROR (never the violated null's PASS), one written before the command still grades it, and one inside the backticks is the pattern" \
  || bad "V6837-AC4r k — #992 AC-1 $(g22_fv "$J22" '#992' AC-1) '$(g22_obs "$J22" '#992' AC-1)'; AC-2 $(g22_fv "$J22" '#992' AC-2); AC-3 '$(g22_obs "$J22" '#992' AC-3)'; AC-4 '$(g22_obs "$J22" '#992' AC-4)'; AC-5 '$(g22_obs "$J22" '#992' AC-5)'"
[ "$(g22_fv "$J22" '#990' AC-15)" = "per-issue/ERROR" ] && g22_has "$J22" '#990' AC-15 "limb 1 grep ERROR comparator-in-reader-limb" \
   && [ "$(g22_fv "$J22" '#990' AC-19)" = "per-issue/FAIL" ] && g22_has "$J22" '#990' AC-19 "limbs run 1 of 2: limb 1 grep FAIL count=2 (wanted == 3); $L990" \
  && ok "V6837-AC4r k2 — beside reader limbs only, a comparator written only in the reader limb reads ERROR comparator-in-reader-limb (never the exit status's PASS), and one written before the command grades it: FAIL" \
  || bad "V6837-AC4r k2 — #990 AC-15 $(g22_fv "$J22" '#990' AC-15) '$(g22_obs "$J22" '#990' AC-15)'; AC-19 $(g22_fv "$J22" '#990' AC-19) '$(g22_obs "$J22" '#990' AC-19)'"
vrp_run "$VERIFY" "$G22_SIB"; J22L="$VRP_JSON"
[ "$(observed_of "$J22L" AC-1)" = "partial-execution: limbs run 1 of 2: limb 1 grep PASS count=2 (== 2); limb 2 grep did not run (only the designated command runs) $CTAIL" ] \
   && [ "$(observed_of "$J22L" CIAC-1)" = "partial-execution: limbs run 1 of 2: limb 1 grep PASS count=2 (== 2); limb 2 grep did not run (only the designated command runs) $CTAIL" ] \
  && ok "V6837-AC4r l CONTROL — a command-only partial row keeps its observed text byte for byte (the multi-limb fixture's AC-1 and CIAC-1)" \
  || bad "V6837-AC4r l — multi-limb AC-1 '$(observed_of "$J22L" AC-1)'; CIAC-1 '$(observed_of "$J22L" CIAC-1)'"
[ "$(g22_fv "$J22" '#990' AC-24)" = "per-issue/ERROR" ] && g22_has "$J22" '#990' AC-24 "limb 1 reader-graded did not run (declared for a reader); limb 2 grep ERROR count-without-comparator:grep (ran: count=2, but not graded — no comparator was read: the method states none in the comparator vocabulary and the Expected cell opens with no value; the exit status of a search says only whether it matched); limb 3 grep did not run (only the designated command runs)" \
   && g22_slot "$J22" '#990' AC-25 && [ "$(g22_fv "$J22" '#990' AC-26)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#990' AC-26)" = "count=0 (== 0)" ] \
  && ok "V6837-AC4r m — a command quoted inside a marker is a command: it runs as the designated one, states no comparator and is an ERROR, and the author's false command does not run; an unbackticked mention declares a limb, and a backticked one does not" \
  || bad "V6837-AC4r m — #990 AC-24 $(g22_fv "$J22" '#990' AC-24) '$(g22_obs "$J22" '#990' AC-24)'; AC-25 $(g22_fv "$J22" '#990' AC-25); AC-26 $(g22_fv "$J22" '#990' AC-26) '$(g22_obs "$J22" '#990' AC-26)'"
[ "$(g22_fv "$J22" '#990' AC-29)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#990' AC-29)" = "count=2 (== 2)" ] && g22_slot "$J22" '#990' AC-30 \
  && ok "V6837-AC4r n — the bare word's stated boundary: mixed case is not read (PASS), and a negation still declares, the risk accepted with the decision (the slot)" \
  || bad "V6837-AC4r n — #990 AC-29 $(g22_fv "$J22" '#990' AC-29) '$(g22_obs "$J22" '#990' AC-29)'; AC-30 $(g22_fv "$J22" '#990' AC-30)"
H22="$("$VERIFY" --help 2>&1 || true)"
[ "$(grep -c -F 'MULTI-COMMAND METHODS' <<<"$H22" || true)" = "1" ] && [ "$(grep -c -F 'READER-GRADED' <<<"$H22" || true)" -ge 2 ] \
   && [ "$(grep -c -F 'reader-limb' <<<"$H22" || true)" -ge 1 ] && [ "$(grep -c -F 'not a recognised command' <<<"$H22" || true)" -ge 1 ] \
  && ok "V6837-AC4r o — --help states the declared form, the unrecognised-command reason and the lint's reader-limb flag" \
  || bad "V6837-AC4r o — --help lacks the READER-GRADED form, the 'not a recognised command' reason, or the reader-limb flag"

# --- V6848-AC2u: a later span shaped as a command the catalog does not know is named, never passed. ---
g22_slot "$J22" '#991' AC-1 && g22_has "$J22" '#991' AC-1 "limb 2 rg did not run (outside the verb set) $CTAIL" \
   && g22_slot "$J22" '#991' AC-8 && g22_has "$J22" '#991' AC-8 "limb 2 rg did not run (outside the verb set)" \
  && ok "V6848-AC2u a — rg beside a designated grep reads the slot, with or without an option: the grep and awk kin are catalogued" \
  || bad "V6848-AC2u a — #991 AC-1 $(g22_fv "$J22" '#991' AC-1) '$(g22_obs "$J22" '#991' AC-1)'; AC-8 $(g22_fv "$J22" '#991' AC-8) '$(g22_obs "$J22" '#991' AC-8)'"
g22_slot "$J22" '#991' AC-2 && g22_has "$J22" '#991' AC-2 "limb 2 /usr/bin/awk did not run (not a recognised command)" \
   && g22_slot "$J22" '#991' AC-15 && g22_has "$J22" '#991' AC-15 "limb 2 ./release/tools/claim-version did not run (not a recognised command)" \
   && g22_slot "$J22" '#991' AC-16 && g22_has "$J22" '#991' AC-16 "limb 2 /usr/bin/grep did not run (not a recognised command)" \
   && g22_slot "$J22" '#991' AC-18 && g22_has "$J22" '#991' AC-18 "limb 2 fd did not run (not a recognised command)" \
  && ok "V6848-AC2u b — a span shaped as an invocation the catalog does not know is named 'not a recognised command': an absolute path, a relative path with no script suffix, an absolute path to an allowlisted verb (never executed), and a word followed by an option" \
  || bad "V6848-AC2u b — #991 AC-2 '$(g22_obs "$J22" '#991' AC-2)'; AC-15 '$(g22_obs "$J22" '#991' AC-15)'; AC-16 '$(g22_obs "$J22" '#991' AC-16)'; AC-18 '$(g22_obs "$J22" '#991' AC-18)'"
g22_slot "$J22" "$G20_CIAC" CIAC-3 && g22_has "$J22" "$G20_CIAC" CIAC-3 "limb 2 rg did not run (outside the verb set)" && [ "$(lint_of "$L22" CIAC-3)" = "FLAG multi-limb" ] \
   && g22_slot "$J22" "$G20_CIAC" CIAC-6 && g22_has "$J22" "$G20_CIAC" CIAC-6 "limb 2 /usr/bin/awk did not run (not a recognised command)" && [ "$(lint_of "$L22" CIAC-6)" = "FLAG multi-limb" ] \
  && ok "V6848-AC2u c — the cross-issue route takes the same reading, and the lint flags both as multi-limb" \
  || bad "V6848-AC2u c — CIAC-3 $(g22_fv "$J22" "$G20_CIAC" CIAC-3) lint '$(lint_of "$L22" CIAC-3)'; CIAC-6 $(g22_fv "$J22" "$G20_CIAC" CIAC-6) lint '$(lint_of "$L22" CIAC-6)'"
g22_slot "$J22" '#991' AC-9 && g22_has "$J22" '#991' AC-9 "limb 1 git PASS scope count=0 (== 0) over 2 changed path(s) in the release diff; limb 2 rg did not run (outside the verb set)" \
  && ok "V6848-AC2u d — a scope assertion beside rg reads the slot" \
  || bad "V6848-AC2u d — #991 AC-9 $(g22_fv "$J22" '#991' AC-9) '$(g22_obs "$J22" '#991' AC-9)'"
[ "$(g22_fv "$J22" '#991' AC-3)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#991' AC-3)" = "count=2 (== 2)" ] \
   && [ "$(g22_fv "$J22" '#991' AC-4)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#991' AC-4)" = "count=2 (== 2)" ] \
   && g22_slot "$J22" '#991' AC-6 && g22_has "$J22" '#991' AC-6 "limb 2 sed did not run (outside the verb set)" \
  && ok "V6848-AC2u e — specificity: field assignments and a heading beside a probe stay prose (PASS), and the catalogued twin keeps 'outside the verb set'" \
  || bad "V6848-AC2u e — #991 AC-3 $(g22_fv "$J22" '#991' AC-3); AC-4 $(g22_fv "$J22" '#991' AC-4); AC-6 '$(g22_obs "$J22" '#991' AC-6)'"
g22_slot "$J22" '#991' AC-7 && g22_has "$J22" '#991' AC-7 "limb 2 deploy did not run (not a recognised command)" \
  && ok "V6848-AC2u e2 — the stated boundary: a quoted output line shaped as a command is named, a false demotion and never a pass" \
  || bad "V6848-AC2u e2 — #991 AC-7 $(g22_fv "$J22" '#991' AC-7) '$(g22_obs "$J22" '#991' AC-7)'"
[ "$(g22_fv "$J22" '#991' AC-12)" = "per-issue/SKIP" ] && [ "$(g22_obs "$J22" '#991' AC-12)" = "no-executable-command-in-method" ] \
  && ok "V6848-AC2u f — an unrecognised span alone stays a method with no command: the no-command SKIP" \
  || bad "V6848-AC2u f — #991 AC-12 $(g22_fv "$J22" '#991' AC-12) '$(g22_obs "$J22" '#991' AC-12)'"
[ "$(g22_fv "$J22" '#991' AC-5)" = "unrunnable/UNRUNNABLE" ] && g22_has "$J22" '#991' AC-5 "tool-invocation-outside-executor-allowlist:rg " \
  && ok "V6848-AC2u f2 — a catalogued tool alone reads UNRUNNABLE naming it" \
  || bad "V6848-AC2u f2 — #991 AC-5 $(g22_fv "$J22" '#991' AC-5) '$(g22_obs "$J22" '#991' AC-5)'"
[ "$(g22_fv "$J22" '#991' AC-11)" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#991' AC-11)" = "count=2 (== 2)" ] \
  && ok "V6848-AC2u g — a span no backtick closes is prose: rg written there leaves the row at PASS" \
  || bad "V6848-AC2u g — #991 AC-11 $(g22_fv "$J22" '#991' AC-11) '$(g22_obs "$J22" '#991' AC-11)'"
g22_slot "$J22" "$G20_CIAC" CIAC-4 && [ "$(lint_of "$L22" CIAC-4)" = "FLAG multi-limb" ] \
  && ok "V6848-AC2u h — a scope CIAC beside a catalogued tool lints FLAG multi-limb, as the grader reads it the slot" \
  || bad "V6848-AC2u h — CIAC-4 $(g22_fv "$J22" "$G20_CIAC" CIAC-4) lint '$(lint_of "$L22" CIAC-4)'"
g22_slot "$J22" '#991' AC-14 && g22_has "$J22" '#991' AC-14 "limb 1 /usr/bin/awk did not run (not a recognised command); limb 2 grep PASS count=2 (== 2)" \
  && ok "V6848-AC2u j — written before the probe, the span is named first, never passed" \
  || bad "V6848-AC2u j — #991 AC-14 $(g22_fv "$J22" '#991' AC-14) '$(g22_obs "$J22" '#991' AC-14)'"
[ "$(g22_fv "$J22" '#991' AC-17)" = "per-issue/FAIL" ] && g22_has "$J22" '#991' AC-17 "limb 1 grep FAIL count=2 (wanted == 0); limb 2 /usr/bin/awk did not run (not a recognised command)" \
  && ok "V6848-AC2u k — a violated null beside an unknown span carrying 'at least 1' FAILs: that comparator belongs to the span, not to the designated command" \
  || bad "V6848-AC2u k — #991 AC-17 $(g22_fv "$J22" '#991' AC-17) '$(g22_obs "$J22" '#991' AC-17)'"
[ "$(grep -c -F "RUNNABLE_VERBS='grep test ls head wc cat'" "$VERIFY" || true)" = "1" ] \
  && ok "V6848-AC2u l — the catalog grew and the verb set did not: RUNNABLE_VERBS reads its literal exactly once" \
  || bad "V6848-AC2u l — the RUNNABLE_VERBS literal no longer reads once"
# --- V6848-AC2u m to s (D70): the test reads its own words. A path is led by /, ./, ~/ or a
# word, and its segments may carry any character but / (never ..); a word may carry +, and an
# option is - or -- then a letter or a digit. Every route names what those words reach. ---
G22_KEG='/opt/homebrew/opt/python@3.11/bin/python3'
G22_NR='did not run (not a recognised command)'
G22_P2='limb 1 grep PASS count=2 (== 2)'
# g22_named <json> <issue> <id> <lead> — TRUE only when the row reads the slot, its designated grep
# passing as limb 1 and <lead> named as limb 2, "not a recognised command".
g22_named() { g22_slot "$1" "$2" "$3" && g22_has "$1" "$2" "$3" "$G22_P2; limb 2 $4 $G22_NR $CTAIL"; }
G22_M=1
for g22m in "AC-19|$G22_KEG" "AC-20|$G22_KEG" 'AC-21|~/bin/qa@2' 'AC-22|/opt/café/bin/qa-tool' 'AC-23|~/outils/café/qa' 'AC-24|node_modules/@scope/tool/bin/tool'; do
  g22_named "$J22" '#991' "${g22m%%|*}" "${g22m#*|}" || { G22_M=0; printf '       m %s: %s / %s\n' "${g22m%%|*}" "$(g22_fv "$J22" '#991' "${g22m%%|*}")" "$(g22_obs "$J22" '#991' "${g22m%%|*}")"; }
done
[ "$G22_M" = 1 ] \
  && ok "V6848-AC2u m — a path whose segment carries @ or a non-ASCII letter is named 'not a recognised command' beside the probe: the Homebrew keg path with an option and with a path operand, a home-relative path, an absolute and a home-relative path carrying a non-ASCII letter, and a word/word path" \
  || bad "V6848-AC2u m — a path lead outside the old character class still reads PASS beside the probe (rows above)"
g22_named "$J22" '#991' AC-25 gzip && g22_named "$J22" '#991' AC-26 'g++' \
   && g22_slot "$J22" '#991' AC-27 && g22_has "$J22" '#991' AC-27 "limb 1 g++ $G22_NR; limb 2 grep PASS count=2 (== 2)" \
  && ok "V6848-AC2u n — a word followed by a digit-led option (gzip -9) and a word carrying + (g++ -c) are named beside the probe, and g++ written first is named limb 1" \
  || bad "V6848-AC2u n — #991 AC-25 $(g22_fv "$J22" '#991' AC-25) '$(g22_obs "$J22" '#991' AC-25)'; AC-26 $(g22_fv "$J22" '#991' AC-26) '$(g22_obs "$J22" '#991' AC-26)'; AC-27 $(g22_fv "$J22" '#991' AC-27) '$(g22_obs "$J22" '#991' AC-27)'"
g22_slot "$J22" "$G20_CIAC" CIAC-8 && g22_has "$J22" "$G20_CIAC" CIAC-8 "limb 2 $G22_KEG $G22_NR" && [ "$(lint_of "$L22" CIAC-8)" = "FLAG multi-limb" ] \
   && g22_slot "$J22" "$G20_CIAC" CIAC-9 && g22_has "$J22" "$G20_CIAC" CIAC-9 "limb 2 g++ $G22_NR" && [ "$(lint_of "$L22" CIAC-9)" = "FLAG multi-limb" ] \
  && ok "V6848-AC2u o — the cross-issue route names the keg path and g++ beside the probe, and the lint flags both as multi-limb" \
  || bad "V6848-AC2u o — CIAC-8 $(g22_fv "$J22" "$G20_CIAC" CIAC-8) '$(g22_obs "$J22" "$G20_CIAC" CIAC-8)' lint '$(lint_of "$L22" CIAC-8)'; CIAC-9 $(g22_fv "$J22" "$G20_CIAC" CIAC-9) lint '$(lint_of "$L22" CIAC-9)'"
g22_slot "$J22" '#991' AC-28 && g22_has "$J22" '#991' AC-28 "limb 1 git PASS scope count=0 (== 0) over 2 changed path(s) in the release diff; limb 2 $G22_KEG $G22_NR" \
  && ok "V6848-AC2u p — a scope assertion beside the keg path reads the slot, naming it" \
  || bad "V6848-AC2u p — #991 AC-28 $(g22_fv "$J22" '#991' AC-28) '$(g22_obs "$J22" '#991' AC-28)'"
G22_R=1
for g22r in AC-29 AC-30 AC-31 AC-32; do
  { [ "$(g22_fv "$J22" '#991' "$g22r")" = "per-issue/PASS" ] && [ "$(g22_obs "$J22" '#991' "$g22r")" = "count=2 (== 2)" ]; } || { G22_R=0; printf '       r %s: %s / %s\n' "$g22r" "$(g22_fv "$J22" '#991' "$g22r")" "$(g22_obs "$J22" '#991' "$g22r")"; }
done
[ "$G22_R" = 1 ] \
  && ok "V6848-AC2u r — specificity: a URL (its empty segment), a path led by .. whatever it carries, a bare double dash and a directory mention with a trailing slash stay prose beside the probe (PASS)" \
  || bad "V6848-AC2u r — a span outside the words was named (rows above)"
g22_named "$J22" '#991' AC-33 '$HOME/bin/qa-tool' \
  && ok "V6848-AC2u s — a variable-led word/word path is a path: named beside the probe" \
  || bad "V6848-AC2u s — #991 AC-33 $(g22_fv "$J22" '#991' AC-33) '$(g22_obs "$J22" '#991' AC-33)'"
mkdir -p "$G22D/core/deploy" "$G22D/release/tools" "$G22D/plan"
cp "$VERIFY" "$G22D/release/tools/"
printf '#!/usr/bin/env bash\nexit 0\n' > "$G22D/core/deploy/deploy.sh"; chmod +x "$G22D/core/deploy/deploy.sh"
cat > "$G22D/plan/p.md" <<'EOF'
# vTEST Release Plan — the declared deploy route names every limb it did not run (G22)

## Verification Plan

**#993 — the declared deploy check beside another limb**

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `bash core/deploy/deploy.sh --check` beside `/usr/bin/awk '/X/' plan/p.md` | the slot, naming the unrecognised span |
| AC-2 | `bash core/deploy/deploy.sh --check` beside `rg -c X plan/p.md` | the slot, naming rg |
| AC-3 | `/usr/bin/awk '/X/' plan/p.md` then `bash core/deploy/deploy.sh --check` | the span written first: the slot |
| AC-4 | `bash core/deploy/deploy.sh --check` | control: the check alone PASSes |
| AC-5 | `bash core/deploy/deploy.sh --check`. [READER-GRADED — the reader confirms the mirror section] | a reader limb beside the check: the slot |
| AC-6 | `bash core/deploy/deploy.sh --check` beside `/opt/homebrew/opt/python@3.11/bin/python3 -c 'print(1)'` | the slot, naming the keg path |
| AC-7 | `bash core/deploy/deploy.sh --check` beside `gzip -9 plan/p.md` | the slot, naming gzip |
EOF
set +e; J22D="$("$VERIFY" --format=json --root "$G22D" "$G22D/plan/p.md" 2>/dev/null)"; set -e
g22_slot "$J22D" '#993' AC-1 && g22_has "$J22D" '#993' AC-1 "limb 1 bash PASS deploy --check clean (in-sync); limb 2 /usr/bin/awk did not run (not a recognised command)" \
   && g22_slot "$J22D" '#993' AC-2 && g22_has "$J22D" '#993' AC-2 "limb 2 rg did not run (outside the verb set)" \
   && g22_slot "$J22D" '#993' AC-3 && g22_has "$J22D" '#993' AC-3 "limb 1 /usr/bin/awk did not run (not a recognised command); limb 2 bash PASS deploy --check clean (in-sync)" \
   && [ "$(g22_fv "$J22D" '#993' AC-4)" = "sync/PASS" ] \
   && g22_slot "$J22D" '#993' AC-5 && g22_has "$J22D" '#993' AC-5 "limb 2 reader-graded did not run (declared for a reader) $LTAIL" \
  && ok "V6848-AC2u i — the declared deploy route names every limb it did not run, in either order: an unrecognised span, rg, or a reader limb beside a check that passes reads the slot; the check alone PASSes" \
  || bad "V6848-AC2u i — #993 AC-1 $(g22_fv "$J22D" '#993' AC-1) '$(g22_obs "$J22D" '#993' AC-1)'; AC-2 $(g22_fv "$J22D" '#993' AC-2); AC-3 $(g22_fv "$J22D" '#993' AC-3); AC-4 $(g22_fv "$J22D" '#993' AC-4); AC-5 $(g22_fv "$J22D" '#993' AC-5)"
g22_slot "$J22D" '#993' AC-6 && g22_has "$J22D" '#993' AC-6 "limb 1 bash PASS deploy --check clean (in-sync); limb 2 $G22_KEG $G22_NR" \
   && g22_slot "$J22D" '#993' AC-7 && g22_has "$J22D" '#993' AC-7 "limb 1 bash PASS deploy --check clean (in-sync); limb 2 gzip $G22_NR" \
  && ok "V6848-AC2u q — the declared deploy route names the keg path and gzip -9 beside a check that passes: the slot" \
  || bad "V6848-AC2u q — #993 AC-6 $(g22_fv "$J22D" '#993' AC-6) '$(g22_obs "$J22D" '#993' AC-6)'; AC-7 $(g22_fv "$J22D" '#993' AC-7) '$(g22_obs "$J22D" '#993' AC-7)'"

# --- SEEDED FAILURES. Each reverts one limb of the rule and names the answer it must move to. ---
# M1 — the recognizer declares nothing: every declared row reads PASS on its command again.
m22 "V6837-AC4r M1" g22-m1-no-recognizer 1 's/^reader_limb_split\(\) \{$/reader_limb_split() { printf "0\\t%s" "$1"; return 0/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_1="$VRP_JSON"
  if mutant_ran "V6837-AC4r M1"; then
    lint_run "$MUT_PATH" "$FIX_READER"
    [ "$(g22_fv "$JM22_1" '#990' AC-1)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_1" '#990' AC-16)" = "per-issue/PASS" ] \
       && [ "$(g22_fv "$JM22_1" "$G20_CIAC" CIAC-1)" = "integration/PASS" ] && [ "$(lint_of "$LINT_OUT" CIAC-1)" = "CLEAN -" ] \
      && ok "V6837-AC4r M1 detected — with no recognizer the declared rows (a), (d) and (i) read PASS on their command alone, and CIAC-1 lints CLEAN" \
      || bad "V6837-AC4r M1 SURVIVED — #990 AC-1 $(g22_fv "$JM22_1" '#990' AC-1), AC-16 $(g22_fv "$JM22_1" '#990' AC-16), CIAC-1 $(g22_fv "$JM22_1" "$G20_CIAC" CIAC-1) lint '$(lint_of "$LINT_OUT" CIAC-1)'"
  fi
fi
# M2 — the window no longer ends at the marker: the reader's 'at least 1' meets the null.
m22 "V6837-AC4r M2" g22-m2-window-uncut 1 's/else L_prose\[\$last\]="\$head"; fi/else L_prose[$last]="$prose"; fi/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_2="$VRP_JSON"
  if mutant_ran "V6837-AC4r M2"; then
    [ "$(g22_fv "$JM22_2" '#990' AC-4)" = "per-issue/ERROR" ] && g22_has "$JM22_2" '#990' AC-4 "comparator-ambiguous" \
      && ok "V6837-AC4r M2 detected — with the window running past the marker, (e) reads ERROR comparator-ambiguous, not its FAIL" \
      || bad "V6837-AC4r M2 SURVIVED — #990 AC-4 $(g22_fv "$JM22_2" '#990' AC-4) '$(g22_obs "$JM22_2" '#990' AC-4)'"
  fi
fi
# M3 — the reader arm leaves grade_limbs: the limb is named with the generic reason.
m22 "V6837-AC4r M3" g22-m3-no-reader-arm 1 's/^      reader\) rd=/      reader-gone) rd=/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_3="$VRP_JSON"
  if mutant_ran "V6837-AC4r M3"; then
    g22_has "$JM22_3" '#990' AC-1 "limb 2 reader-graded did not run (only the designated command runs)" \
      && ok "V6837-AC4r M3 detected — without the reader arm (a) loses 'declared for a reader'" \
      || bad "V6837-AC4r M3 SURVIVED — #990 AC-1 '$(g22_obs "$JM22_3" '#990' AC-1)'"
  fi
fi
# M4 — the lint's reader line removed: a reader limb is no longer the flag the lint names.
m22 "V6837-AC4r M4" g22-m4-no-lint-reader-line 1 's/^  case "\$limbs" in \*"\$\{T\}reader\$\{T\}"\*\) _ciac_lint_say FLAG reader-limb; return 0 ;; esac$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_READER"
  [ -n "$(lint_of "$LINT_OUT" CIAC-1)" ] && [ "$(lint_of "$LINT_OUT" CIAC-1)" != "FLAG reader-limb" ] \
    && ok "V6837-AC4r M4 detected — without the lint's reader line CIAC-1 no longer reads reader-limb ('$(lint_of "$LINT_OUT" CIAC-1)')" \
    || bad "V6837-AC4r M4 SURVIVED — CIAC-1 lint '$(lint_of "$LINT_OUT" CIAC-1)'"
fi
# M5 — command_list stops counting reader limbs: the scope route reads a plain PASS.
m22 "V6837-AC4r M5" g22-m5-list-drops-readers 1 's/^    if \[ "\$role" = reader \]; then k=.*$/    if [ "$role" = reader ]; then continue; fi/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_5="$VRP_JSON"
  if mutant_ran "V6837-AC4r M5"; then
    [ "$(g22_fv "$JM22_5" '#991' AC-10)" = "scope/PASS" ] \
      && ok "V6837-AC4r M5 detected — with command_list blind to reader limbs (j) reads a plain scope PASS" \
      || bad "V6837-AC4r M5 SURVIVED — #991 AC-10 $(g22_fv "$JM22_5" '#991' AC-10) '$(g22_obs "$JM22_5" '#991' AC-10)'"
  fi
fi
# M6 — the unrecognised-invocation test names nothing: such a span is prose again. A span
# carrying no comparator of its own leaves the row at PASS; one carrying its own joins the
# designated command's window, where the one-command reading meets two comparators.
m22 "V6848-AC2u M6" g22-m6-no-unrecognised-test 1 's/^  if \[\[ "\$t" =~ \$pre \]\].*$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_6="$VRP_JSON"
  if mutant_ran "V6848-AC2u M6"; then
    [ "$(g22_fv "$JM22_6" '#991' AC-15)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_6" '#991' AC-18)" = "per-issue/PASS" ] \
       && [ "$(g22_fv "$JM22_6" '#991' AC-2)" = "per-issue/ERROR" ] && g22_has "$JM22_6" '#991' AC-2 "comparator-ambiguous" \
      && ok "V6848-AC2u M6 detected — without the test (b)'s suffix-less path and option-led word read PASS beside the probe, and an absolute-path span carrying its own comparator falls to the one-command window's ERROR" \
      || bad "V6848-AC2u M6 SURVIVED — #991 AC-15 $(g22_fv "$JM22_6" '#991' AC-15), AC-18 $(g22_fv "$JM22_6" '#991' AC-18), AC-2 $(g22_fv "$JM22_6" '#991' AC-2) '$(g22_obs "$JM22_6" '#991' AC-2)'"
  fi
fi
# M7 — the closure guard removed: the piece after an odd final backtick is read as a span.
m22 "V6848-AC2u M7" g22-m7-no-closure-guard 1 's/^  if \[ \$\(\( \$\{#ticks\} % 2 \)\) -eq 1 \] && .*uncl=.*$/  :/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_7="$VRP_JSON"
  if mutant_ran "V6848-AC2u M7"; then
    g22_slot "$JM22_7" '#991' AC-11 && [ "$(g22_fv "$JM22_7" '#990' AC-18)" = "per-issue/PASS" ] \
      && ok "V6848-AC2u M7 detected — without the closure guard (g)'s unclosed rg is named as a command (the slot), and a marker written there is no longer read" \
      || bad "V6848-AC2u M7 SURVIVED — #991 AC-11 $(g22_fv "$JM22_7" '#991' AC-11), #990 AC-18 $(g22_fv "$JM22_7" '#990' AC-18)"
  fi
fi
# M8 — card 3's read reverted to the whole-cell reading on both one-command lines.
m22 "V6837-AC4r M8" g22-m8-whole-cell-threshold 2 's/threshold="\$\(designated_threshold "\$method" "\$limbs"\)"/threshold="$(extract_threshold "$method")"/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_8="$VRP_JSON"
  if mutant_ran "V6837-AC4r M8"; then
    [ "$(g22_fv "$JM22_8" '#992' AC-1)" = "per-issue/PASS" ] && [ "$(g22_obs "$JM22_8" '#992' AC-1)" = "count=2 (>= 1)" ] \
      && ok "V6837-AC4r M8 detected — read from the whole cell, (k)'s violated null PASSes on the control arm's 'at least 1'" \
      || bad "V6837-AC4r M8 SURVIVED — #992 AC-1 $(g22_fv "$JM22_8" '#992' AC-1) '$(g22_obs "$JM22_8" '#992' AC-1)'"
  fi
fi
# M9 — the lint's scope-branch limb count removed: a scope CIAC beside a tool lints CLEAN.
m22 "V6848-AC2u M9" g22-m9-no-scope-limb-count 1 's/^      cl="\$\(command_list "\$method" "\$cmd" -\)"; if .*$/      :/'
if [ "$MUT_TOOK" = 1 ]; then
  lint_run "$MUT_PATH" "$FIX_READER"
  [ "$(lint_of "$LINT_OUT" CIAC-4)" = "CLEAN -" ] \
    && ok "V6848-AC2u M9 detected — without the scope branch's count (h) lints CLEAN while the grader reads the slot" \
    || bad "V6848-AC2u M9 SURVIVED — CIAC-4 lint '$(lint_of "$LINT_OUT" CIAC-4)'"
fi
# M10 — the declared row's binding removed: a row whose comparator the reader holds, or that states it ahead of its command, has none.
m22 "V6837-AC4r M10" g22-m10-no-declared-binding 1 's/^        if \[ "\$op" = .-. \] && \[ "\$nread" -gt 0 \].*$/        : ;;/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_10="$VRP_JSON"
  if mutant_ran "V6837-AC4r M10"; then
    G22_NOCMP="limbs run 1 of 2: limb 1 grep ERROR count-without-comparator:grep (ran: count=2, but not graded"
    [ "$(g22_fv "$JM22_10" '#990' AC-15)" = "per-issue/ERROR" ] && g22_has "$JM22_10" '#990' AC-15 "$G22_NOCMP" \
       && [ "$(g22_fv "$JM22_10" '#990' AC-19)" = "per-issue/ERROR" ] && g22_has "$JM22_10" '#990' AC-19 "$G22_NOCMP" \
      && ok "V6837-AC4r M10 detected — without the declared row's binding no comparator reaches the designated command (k2): AC-15 no longer names the reader limb that holds it, and AC-19's FAIL is lost; each is a count with no comparator" \
      || bad "V6837-AC4r M10 SURVIVED — #990 AC-15 $(g22_fv "$JM22_10" '#990' AC-15) '$(g22_obs "$JM22_10" '#990' AC-15)'; AC-19 $(g22_fv "$JM22_10" '#990' AC-19) '$(g22_obs "$JM22_10" '#990' AC-19)'"
  fi
fi
# M11 — the grep and awk kin taken out of the catalog: rg with no option is prose again.
m22 "V6848-AC2u M11" g22-m11-no-catalog-kin 1 's/ awk gawk mawk nawk sed / awk gawk sed /' "s/ rg ugrep egrep fgrep pcregrep'\$/'/"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_11="$VRP_JSON"
  if mutant_ran "V6848-AC2u M11"; then
    [ "$(g22_fv "$JM22_11" '#991' AC-8)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_11" '#991' AC-5)" = "per-issue/SKIP" ] \
      && ok "V6848-AC2u M11 detected — without the catalogued kin (a)'s option-less rg reads PASS beside the probe, and (f2)'s lone rg the no-command SKIP" \
      || bad "V6848-AC2u M11 SURVIVED — #991 AC-8 $(g22_fv "$JM22_11" '#991' AC-8), AC-5 $(g22_fv "$JM22_11" '#991' AC-5)"
  fi
fi
# M12 — the router reads the whole method again: the scope row routes on a comparator its handler is denied.
m22 "V6837-AC4r M12" g22-m12-router-reads-reader-text 1 's/\[ -n "\$\(limb_comparator "\$\(reader_limb_strip "\$method"\)"\)" \] \|\| return 1/[ -n "$(limb_comparator "$method")" ] || return 1/'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_12="$VRP_JSON"
  if mutant_ran "V6837-AC4r M12"; then
    [ "$(g20_fv "$JM22_12" '#991' AC-13 family)" = "scope" ] && [ "$(g22_fv "$JM22_12" '#991' AC-13)" != "unrunnable/UNRUNNABLE" ] \
      && ok "V6837-AC4r M12 detected — with the router reading the reader's comparator (j)'s last row routes to scope and is graded on nothing it states ($(g22_fv "$JM22_12" '#991' AC-13))" \
      || bad "V6837-AC4r M12 SURVIVED — #991 AC-13 $(g22_fv "$JM22_12" '#991' AC-13) '$(g22_obs "$JM22_12" '#991' AC-13)'"
  fi
fi
# M13 — the recognizer narrowed to the one exact spelling: the near-misses pass again.
m22 "V6837-AC4r M13" g22-m13-exact-spelling-only 1 "s/^readonly READER_MARK_RE=.*\$/readonly READER_MARK_RE='\\\\[[Rr][Ee][Aa][Dd][Ee][Rr]-[Gg][Rr][Aa][Dd][Ee][Dd]'/"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_13="$VRP_JSON"
  if mutant_ran "V6837-AC4r M13"; then
    [ "$(g22_fv "$JM22_13" '#990' AC-20)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_13" '#990' AC-21)" = "per-issue/PASS" ] \
       && [ "$(g22_fv "$JM22_13" '#990' AC-22)" = "per-issue/PASS" ] && g22_slot "$JM22_13" '#990' AC-1 \
      && ok "V6837-AC4r M13 detected — keyed on one exact spelling, (g2)'s near-misses read PASS while the exact marker still declares" \
      || bad "V6837-AC4r M13 SURVIVED — #990 AC-20 $(g22_fv "$JM22_13" '#990' AC-20), AC-21 $(g22_fv "$JM22_13" '#990' AC-21), AC-22 $(g22_fv "$JM22_13" '#990' AC-22), AC-1 $(g22_fv "$JM22_13" '#990' AC-1)"
  fi
fi
# M14 — the bare upper-case word no longer read: the author's own declaration is invisible again.
m22 "V6837-AC4r M14" g22-m14-no-bare-word 1 "s/^readonly READER_MARK_ALIAS=.*\$/readonly READER_MARK_ALIAS='READER-GRADED-NOT-READ'/"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_14="$VRP_JSON"
  if mutant_ran "V6837-AC4r M14"; then
    [ "$(g22_fv "$JM22_14" '#990' AC-27)" = "per-issue/PASS" ] && g22_slot "$JM22_14" '#990' AC-1 \
      && ok "V6837-AC4r M14 detected — without the bare word (d2)'s author-declared row reads PASS while the bracket form still declares" \
      || bad "V6837-AC4r M14 SURVIVED — #990 AC-27 $(g22_fv "$JM22_14" '#990' AC-27), AC-1 $(g22_fv "$JM22_14" '#990' AC-1)"
  fi
fi
# M15 to M18 (D70) each narrow one class of the unrecognised-invocation test back to the
# character class it had before, and name the rows that class alone reaches. A home-relative
# path is a path by two of the classes (led by ~/, and word/word), so no single narrowing moves it.
# M15 — the led-path class narrowed: an absolute path carrying @ or a non-ASCII letter is prose again.
m22 "V6848-AC2u M15" g22-m15-led-path-class 1 "s# pre='[^']*'# pre='^(/|\\\\./|~/)[A-Za-z0-9_./+-]+\$'#"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_15="$VRP_JSON"
  if mutant_ran "V6848-AC2u M15"; then
    [ "$(g22_fv "$JM22_15" '#991' AC-19)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_15" '#991' AC-20)" = "per-issue/PASS" ] \
       && [ "$(g22_fv "$JM22_15" '#991' AC-22)" = "per-issue/PASS" ] && g22_slot "$JM22_15" '#991' AC-24 \
      && ok "V6848-AC2u M15 detected — with the led-path class narrowed, (m)'s absolute keg path and non-ASCII path read PASS beside the probe, while the word/word path is still named" \
      || bad "V6848-AC2u M15 SURVIVED — #991 AC-19 $(g22_fv "$JM22_15" '#991' AC-19), AC-20 $(g22_fv "$JM22_15" '#991' AC-20), AC-22 $(g22_fv "$JM22_15" '#991' AC-22), AC-24 $(g22_fv "$JM22_15" '#991' AC-24)"
  fi
fi
# M16 — the word/word class narrowed: a word/word path carrying @ or led by a variable is prose again.
m22 "V6848-AC2u M16" g22-m16-word-path-class 1 "s# wre='[^']*'# wre='^[A-Za-z0-9_.+-]+(/[A-Za-z0-9_.+-]+)+\$'#"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_16="$VRP_JSON"
  if mutant_ran "V6848-AC2u M16"; then
    [ "$(g22_fv "$JM22_16" '#991' AC-24)" = "per-issue/PASS" ] && [ "$(g22_fv "$JM22_16" '#991' AC-33)" = "per-issue/PASS" ] \
       && g22_slot "$JM22_16" '#991' AC-19 \
      && ok "V6848-AC2u M16 detected — with the word/word class narrowed, (m)'s word/word path and (s)'s variable-led path read PASS beside the probe, while the absolute keg path is still named" \
      || bad "V6848-AC2u M16 SURVIVED — #991 AC-24 $(g22_fv "$JM22_16" '#991' AC-24), AC-33 $(g22_fv "$JM22_16" '#991' AC-33), AC-19 $(g22_fv "$JM22_16" '#991' AC-19)"
  fi
fi
# M17 — a word may no longer carry +: g++ -c is prose again.
m22 "V6848-AC2u M17" g22-m17-no-plus-in-word 1 's#looks_like_command "\$\{t//\+/\}"#looks_like_command "$t"#'
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_17="$VRP_JSON"
  if mutant_ran "V6848-AC2u M17"; then
    [ "$(g22_fv "$JM22_17" '#991' AC-26)" = "per-issue/PASS" ] && g22_slot "$JM22_17" '#991' AC-25 \
      && ok "V6848-AC2u M17 detected — without + in a word (n)'s g++ -c reads PASS beside the probe, while gzip -9 is still named" \
      || bad "V6848-AC2u M17 SURVIVED — #991 AC-26 $(g22_fv "$JM22_17" '#991' AC-26), AC-25 $(g22_fv "$JM22_17" '#991' AC-25)"
  fi
fi
# M18 — an option led by a letter only: gzip -9 is prose again.
m22 "V6848-AC2u M18" g22-m18-letter-led-option 1 "s#ore='\\^--\\?\\[A-Za-z0-9]'#ore='^--?[A-Za-z]'#"
if [ "$MUT_TOOK" = 1 ]; then
  g22_run "$MUT_PATH"; JM22_18="$VRP_JSON"
  if mutant_ran "V6848-AC2u M18"; then
    [ "$(g22_fv "$JM22_18" '#991' AC-25)" = "per-issue/PASS" ] && g22_slot "$JM22_18" '#991' AC-26 \
      && ok "V6848-AC2u M18 detected — with an option led by a letter only, (n)'s gzip -9 reads PASS beside the probe, while g++ -c is still named" \
      || bad "V6848-AC2u M18 SURVIVED — #991 AC-25 $(g22_fv "$JM22_18" '#991' AC-25), AC-26 $(g22_fv "$JM22_18" '#991' AC-26)"
  fi
fi

# ===========================================================================
# G23 — A CROSS-ISSUE CRITERION IS READ FROM ITS ONE METHOD MARKER, WHOLE, OR REPORTED
#       (V7646-AC1..AC5, V7646-S1).
#
# The parser opened a method clause at the first "method" word on an entry's own line, so a
# predicate that used the word was graded on the wrong text, a clause that ran on to the next
# line read as empty, and an entry whose id was not bold left no record at all. The clause is
# now anchored on its marker and read whole, every id the section declares has a record, and
# what cannot be read whole is an ERROR that says why.
#
# Each entry of the fixture carries one shape, and the control twin carries the one-line form
# that reads as it always did. Every record of an id is compared, never the first alone, so an
# extra record is as visible as a missing one. The lint is read on the same fixture: it and the
# grader read one parser. Each seeded failure removes one rule, is proved to apply at exactly
# its sites, and names the reading it moves to. The mutants live in a folder of G22's, which is
# removed at the end of the suite.
# ===========================================================================
echo
echo "G23 — #7646: a cross-issue criterion is read from its one method marker, whole, or reported (V7646-AC1/AC2/AC3/AC4/AC5, V7646-S1)"
MUTD23="$MUTD22/g23"; mkdir "$MUTD23"
# g23_all <json> <id> — "verdict/observed" of EVERY record with that id, in order, joined by
# " & "; empty when the id has no record.
g23_all() {
  local l
  l="$(grep -F "\"id\":\"$2\"" <<<"$1" || true)"
  sed -n -E 's/.*"observed":"(([^"\\]|\\.)*)","verdict":"([A-Z]*)".*/\3\/\1/p' <<<"$l" | awk '{ printf "%s%s", (NR > 1 ? " & " : ""), $0 }'
}
# g23_lint <lint-output> <id> — "<status> <flag>" of every lint line with that id, joined the same way.
g23_lint() { awk -F'\t' -v id="$2" '$1 == "CIAC-LINT" && $2 == id { printf "%s%s %s", (n++ ? " & " : ""), $3, $4 }' <<<"$1"; }
# g23_is <label> <json> <id> <want> <what> — every record of one id against its exact reading.
g23_is() {
  local got; got="$(g23_all "$2" "$3")"
  if [ "$got" = "$4" ]; then ok "$1 — $5"; else bad "$1 — $3 reads '$got' (want '$4')"; fi
}
# m23 <label> <stem> <sites> <sed-expr>... — m22's contract: the mutant in MUT_PATH, and
# MUT_TOOK only when it applied at exactly <sites> lines.
m23() {
  local label="$1" stem="$2" want="$3" n e args
  shift 3
  args=(); for e in "$@"; do args+=(-e "$e"); done
  MUT_PATH="$MUTD23/$stem.sh"
  sed -E "${args[@]}" "$VERIFY" > "$MUT_PATH"
  chmod +x "$MUT_PATH"
  n="$(awk 'NR == FNR { a[FNR] = $0; next } a[FNR] != $0 { n++ } END { print n + 0 }' "$VERIFY" "$MUT_PATH")"
  if [ "$n" -eq "$want" ]; then
    MUT_TOOK=1; ok "$label — mutation applied at exactly $want site(s): the mutant differs from the shipped tool in $n line(s)"
  else
    MUT_TOOK=0; bad "$label — mutation applied at $n site(s), expected exactly $want; its arm is not graded"
  fi
}
G23_P3='PASS/co-occurrence count=3 (== 3)'
G23_F2='FAIL/co-occurrence count=3 (wanted == 2)'
G23_NOMARK='SKIP/no-method-marker (this criterion carries no Method marker, so no method is designated: nothing was run and nothing was graded)'
G23_DD='SKIP/documented-decision-method (no runnable command)'
G23_CALPHA="\`grep -c -E 'MARK[-]ALPHA' $FIX_MARK\`"
G23_COMEGA="\`grep -c -E 'MARK[-]OMEGA' $FIX_MARK\`"
G23_NAMES="ERROR/criterion-unreadable:method-marker-absent (this criterion carries no Method marker, so no method is designated, and it names $G23_CALPHA, which did not run: nothing was graded)"
G23_LEFT="UNRUNNABLE/partial-execution: co-occurrence count=3 (== 3); after its method clause ended the entry also names $G23_COMEGA, which did not run — a command that did not run is not a pass"
# g23_why <why> — the reading of a declared criterion whose method could not be read whole.
g23_why() { printf 'ERROR/criterion-unreadable:%s (this criterion is declared, and its method could not be read whole, so nothing was graded)' "$1"; }

# g23_ref <quote> — the reading of a line that names an id, opens no entry and has a method marker beside it.
g23_ref() { printf 'ERROR/criterion-unreadable:ciac-unparsed (this line names an id and opens no entry, so the method beside it was not graded: %s)' "$1"; }

vrp_run "$VERIFY" "$FIX_MARK"; J23="$VRP_JSON"; RC23="$VRP_RC"
vrp_run "$VERIFY" "$FIX_MARKC"; J23C="$VRP_JSON"; RC23C="$VRP_RC"
lint_run "$VERIFY" "$FIX_MARK"; L23="$LINT_OUT"; LRC23="$LINT_RC"
lint_run "$VERIFY" "$FIX_MARKC"; L23C="$LINT_OUT"; LRC23C="$LINT_RC"

# --- G23-0: DENOMINATOR FIRST — both fixtures still plant what the arms grade, and the counted strings. ---
G23_DEN="$(grep -c -F '(#981 × #982 on `fixture`):' "$REPO_ROOT/$FIX_MARK" || true)/$(grep -c -E '^[|] CIAC-[0-9]+[a-z]* ' "$REPO_ROOT/$FIX_MARK" || true)/$(grep -c -E '^MARK-ALPHA ' "$REPO_ROOT/$FIX_MARK" || true)/$(grep -c -F 'MARK-OMEGA' "$REPO_ROOT/$FIX_MARK" || true)/$(grep -c -F '**CIAC-' "$REPO_ROOT/$FIX_MARKC" || true)"
[ "$G23_DEN" = "70/16/3/0/4" ] \
  && ok "G23-0 SENSITIVITY — the fixture still holds 70 lines that name an id and its issue span and 16 table rows, its data section holds the counted string on 3 lines and the absent one on 0, and the control twin declares 4 entries" \
  || bad "G23-0 the fixtures declare $G23_DEN (want 70/16/3/0/4); the arms below would grade the wrong population"

# --- V7646-AC1: the marker, not the word "method" ahead of it, opens the clause. ---
g23_is "V7646-AC1" "$J23" CIAC-1 "$G23_P3" "an entry whose predicate uses the word 'method' ahead of the marker is graded from the marker's clause: one record, PASS count=3 (== 3)"
g23_is "V7646-AC1 CONTROL" "$J23C" CIAC-1 "$G23_P3" "the one-line entry with nothing ahead of its marker reads the same"
[ "$(g23_all "$J23C" CIAC-2)" = "PASS/integration-method-succeeded" ] && [ "$(g23_all "$J23C" CIAC-3)" = "PASS/co-occurrence count=3 (>= 1)" ] \
   && [ "$(g23_all "$J23C" CIAC-4)" = "SKIP/declared-deferred" ] && [ "$RC23C" -eq 0 ] \
   && [ "$LRC23C" -eq 0 ] && [ "$(lint_sum "$L23C")" = "declared=4 parsed=4 clean=3 declared-deferral=1 flagged=0" ] \
  && ok "V7646-AC1 CONTROL — the twin's other entries read as they always did (a file test PASSes, a control command after the graded mark is not named, a declaration is the named SKIP), the run exits 0 and the lint flags nothing" \
  || bad "V7646-AC1 CONTROL — CIAC-2 '$(g23_all "$J23C" CIAC-2)', CIAC-3 '$(g23_all "$J23C" CIAC-3)', CIAC-4 '$(g23_all "$J23C" CIAC-4)', rc $RC23C, lint rc $LRC23C '$(lint_sum "$L23C")'"

# --- V7646-AC2: a clause is read whole, wherever its marker stands, or reported unreadable. ---
g23_is "V7646-AC2 next line" "$J23" CIAC-2 "$G23_F2" "a marker on the line after the predicate is read, and a missed bound FAILs"
g23_is "V7646-AC2 continued" "$J23" CIAC-3 "$G23_P3" "a clause that runs on over two more lines is read whole: the command from one, the comparator from the next"
g23_is "V7646-AC2 nested" "$J23" CIAC-4 "$G23_P3" "a marker in a nested item is the entry's marker"
g23_is "V7646-AC2 blank line" "$J23" CIAC-5 "$G23_P3" "a marker after a blank line, indented under its entry, is the entry's marker"
g23_is "V7646-AC2 fence" "$J23" CIAC-6 "$(g23_why fence-in-clause)" "a fenced block inside the clause is reported, never read as an empty method"
g23_is "V7646-AC2 open span" "$J23" CIAC-7 "$(g23_why unclosed-span)" "a code span the joined clause never closes is reported"
g23_is "V7646-AC2 empty" "$J23" CIAC-8 "$(g23_why method-clause-empty)" "a marker with nothing after it is reported"
[ "$(g23_all "$J23" CIAC-9)" = "$G23_LEFT" ] && [ "$(g23_all "$J23" CIAC-10)" = "$G23_LEFT" ] && [ "$(g23_all "$J23" CIAC-11)" = "$G23_LEFT" ] \
  && ok "V7646-AC2 command after the clause — a command in the next list item, after a blank line, or on a quoted line is named as one that did not run, and the entry's PASS takes the can't-run outcome" \
  || bad "V7646-AC2 command after the clause — CIAC-9 '$(g23_all "$J23" CIAC-9)', CIAC-10 '$(g23_all "$J23" CIAC-10)', CIAC-11 '$(g23_all "$J23" CIAC-11)'"
g23_is "V7646-AC2 after the graded mark" "$J23" CIAC-12 "$G23_P3" "a control command after the graded mark is not part of the entry's method, and is not named"
g23_is "V7646-AC2 ends at a sibling item" "$J23" CIAC-14 "$G23_P3" "a list item beside the entry is not part of it: its command is not named"
g23_is "V7646-AC2 ends at a heading" "$J23" CIAC-35 "$G23_P3" "a heading ends the entry above it: the command under the heading is not named"
g23_is "V7646-AC2 ends at a table row" "$J23" CIAC-36 "$G23_P3" "a table row ends the entry above it: the command in the row is not named"
g23_is "V7646-AC2 ends at a paragraph" "$J23" CIAC-24 "$G23_NOMARK" "a paragraph after a blank line is not part of the entry above it: its marker designates nothing there"

# --- V7646-AC3: every id the section declares has a record, under its own name, and prose has none. ---
g23_is "V7646-AC3 unbolded" "$J23" CIAC-14 "$G23_P3" "a list item whose id is not bold is an entry, and it is graded"
[ "$(g23_all "$J23" CIAC-13a)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-13b)" = "$G23_F2" ] && [ -z "$(g23_all "$J23" CIAC-13)" ] \
  && ok "V7646-AC3 lettered — two lettered ids are two criteria, each under its own id: CIAC-13a PASSes, CIAC-13b FAILs, and no record is named CIAC-13" \
  || bad "V7646-AC3 lettered — CIAC-13a '$(g23_all "$J23" CIAC-13a)', CIAC-13b '$(g23_all "$J23" CIAC-13b)', CIAC-13 '$(g23_all "$J23" CIAC-13)'"
g23_is "V7646-AC3 ordered item" "$J23" CIAC-15 "$G23_P3" "an ordered list item opens an entry"
g23_is "V7646-AC3 bold head" "$J23" CIAC-16 "$G23_P3" "a bold head whose id is followed by words opens an entry when the head closes on a colon"
[ "$(g23_all "$J23" CIAC-1)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-2)" = "$G23_F2" ] && [ -z "$(g23_all "$J23" CIAC-99)" ] \
  && ok "V7646-AC3 prose — a bold sentence that opens with an id, a line naming a bold id in its middle, a line with no list mark and no emphasis, and an id inside a sentence add no record" \
  || bad "V7646-AC3 prose — CIAC-1 '$(g23_all "$J23" CIAC-1)', CIAC-2 '$(g23_all "$J23" CIAC-2)', CIAC-99 '$(g23_all "$J23" CIAC-99)'"
g23_is "V7646-AC3 table with no method column" "$J23" CIAC-29 "$(g23_why ciac-unparsed)" "a row under a header that names no method column is declared, and reported"
[ "$(g23_all "$J23" CIAC-30)" = "$(g23_why ciac-unparsed)" ] && [ "$(g23_all "$J23" CIAC-31)" = "$(g23_why ciac-unparsed)" ] \
  && ok "V7646-AC3 scan — an id on a quoted line and an id inside a fenced block are declared, and reported: neither is silently absent" \
  || bad "V7646-AC3 scan — CIAC-30 '$(g23_all "$J23" CIAC-30)', CIAC-31 '$(g23_all "$J23" CIAC-31)'"
[ "$(g23_all "$J23" CIAC-32)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-33)" = "$G23_DD" ] && [ "$(g23_all "$J23" CIAC-34)" = "$(g23_why method-clause-empty)" ] \
  && ok "V7646-AC3 fence character — a tilde line inside a block opened with backticks closes nothing, so the three entries after the block read as written: PASS, SKIP, ERROR" \
  || bad "V7646-AC3 fence character — CIAC-32 '$(g23_all "$J23" CIAC-32)', CIAC-33 '$(g23_all "$J23" CIAC-33)', CIAC-34 '$(g23_all "$J23" CIAC-34)'"
# A line that names an id and opens no entry is reported when a method marker stands beside it that
# nothing reads: beside a good entry for the same id as well as without one, and wherever on the
# line the id stands. The record quotes the line.
G23_SP='(#981 × #982 on `fixture`)'
G23_F0='FAIL/co-occurrence count=3 (wanted == 0)'
G23_R50A="$(g23_ref "- [ ] **CIAC-50A $G23_SP:** a capital letter after the number. *Method:* \`grep ...")"
G23_R50H="$(g23_ref "- [ ] **CIAC-50-b $G23_SP:** a hyphen after the number. *Method:* \`grep -c -E ...")"
G23_R50W="$(g23_ref "- [ ] **CIAC-50 amended $G23_SP.** A word after the number, and a head that ...")"
G23_R50S="$(g23_ref "- [ ] **CIAC-50's second limb:** a possessive id. *Method:* \`grep -c -E 'MARK[-]ALPHA' ...")"
G23_R50U="$(g23_ref "- [ ] CIAC-50 second limb: an unbolded id with a word after it. *Method:* \`grep -c -E ...")"
G23_R50N="$(g23_ref "- [ ] **CIAC-50B $G23_SP:** the marker stands on the next line.")"
G23_R55N="$(g23_ref "- **D-S6-CIAC55 and D-S6-FM:** CIAC-55's *Method:* takes the declared form, as a decision note may ...")"
G23_R55Q="$(g23_ref "> **CIAC-55A $G23_SP:** a criterion in a quote. *Method:* \`grep -c -E ...")"
G23_R58="$(g23_ref "- [ ] **CIAC-58/59 $G23_SP:** a slash is a limit, and the first id alone is ...")"
g23_is "V7646-AC3 refused heading" "$J23" CIAC-50 "$G23_P3 & $G23_R50A & $G23_R50H & $G23_R50W & $G23_R50S & $G23_R50U & $G23_R50N" \
  "six headings that name an id already graded, each in a form that opens no entry, are six ERRORs beside its PASS: a capital letter, a hyphen, a word, a possessive, an unbolded id with a word, and one whose marker is on the next line"
[ "$(g23_all "$J23" CIAC-51)" = "$(g23_ref "- New: **CIAC-51 $G23_SP:** a word ahead of the bold head. *Method:* \`grep -c ...")" ] \
   && [ "$(g23_all "$J23" CIAC-52)" = "$(g23_ref "- (b) **CIAC-52 $G23_SP:** a bracketed letter ahead of the bold head. *Method:* ...")" ] \
   && [ "$(g23_all "$J23" CIAC-53)" = "$(g23_ref "- [ ] **Added CIAC-53 $G23_SP:** a word inside the bold head. *Method:* \`grep ...")" ] \
  && ok "V7646-AC3 words ahead of the id — a label, a bracketed letter and a word inside the bold head hide the id from the scan, and each heading is reported all the same" \
  || bad "V7646-AC3 words ahead of the id — CIAC-51 '$(g23_all "$J23" CIAC-51)', CIAC-52 '$(g23_all "$J23" CIAC-52)', CIAC-53 '$(g23_all "$J23" CIAC-53)'"
g23_is "V7646-AC3 one record" "$J23" CIAC-54 "$(g23_ref "- [ ] **CIAC-54A $G23_SP:** the only entry for its number. *Method:* \`grep -c ...")" "a refused heading whose id has no other record gives one record, not one for the heading and one for the scan"
g23_is "V7646-AC3 any line that names an id" "$J23" CIAC-55 "$G23_P3 & $G23_R55N & $G23_R55Q" "a decision note that names a graded id after its bold head, and a quoted criterion, are each an ERROR beside its PASS; a bold sentence with no marker stays a note"
[ "$(g23_all "$J23" CIAC-86)" = "$G23_NOMARK" ] && [ "$(g23_all "$J23" CIAC-87)" = "$(g23_ref "(in the entry of CIAC-86) New: **CIAC-87 $G23_SP:** that line. *Method:* \`grep -c -E 'MARK[-]ALPHA' ...")" ] \
  && ok "V7646-AC3 the nearest line — a line inside an entry that names another id takes the marker after it: that id is reported, the record names the entry it stands in, and the entry is not graded on a method that is not its own" \
  || bad "V7646-AC3 the nearest line — CIAC-86 '$(g23_all "$J23" CIAC-86)', CIAC-87 '$(g23_all "$J23" CIAC-87)'"
G23_R89A="$(g23_ref "- [ ] **CIAC-89A $G23_SP:** a line that opens no entry, and the word. method: ...")"
G23_R91="$(g23_ref "- [ ] **New** **CIAC-91 $G23_SP:** a word ahead of it. method: \`grep -c -E ...")"
G23_R89N="$(g23_ref "- **CIAC-89 in the record.** A note with the word in a code span alone: \`method: read by hand\`.")"
[ "$(g23_all "$J23" CIAC-89)" = "$G23_P3 & $G23_R89A & $G23_R89N" ] && [ "$(g23_all "$J23" CIAC-91)" = "$G23_R91" ] \
  && ok "V7646-AC3 the word in small letters — beside an id in a line no entry reads, 'method:' with no emphasis makes the line an ERROR, for an id that has a good entry and for one with a word ahead of it, and so does the word in a code span alone; a note with a command and no such word stays a note" \
  || bad "V7646-AC3 the word in small letters — CIAC-89 '$(g23_all "$J23" CIAC-89)' (want '$G23_P3 & $G23_R89A & $G23_R89N'), CIAC-91 '$(g23_all "$J23" CIAC-91)' (want '$G23_R91')"
[ "$(g23_all "$J23" CIAC-93)" = "$G23_P3" ] && [ -z "$(g23_all "$J23" CIAC-94)" ] && [ "$(g23_all "$J23" CIAC-95)" = "$G23_NAMES" ] \
  && ok "V7646-AC3 the word in small letters, CONTROL — it marks no entry, and beside an id in plain text it ends none: an entry that says it beside its own marker PASSes, a mention of another id in its text gives no record, and an entry with the word alone has no marker" \
  || bad "V7646-AC3 the word in small letters, CONTROL — CIAC-93 '$(g23_all "$J23" CIAC-93)', CIAC-94 '$(g23_all "$J23" CIAC-94)', CIAC-95 '$(g23_all "$J23" CIAC-95)'"
G23_R43A="$(g23_ref "(in the entry of CIAC-43) **CIAC-43A $G23_SP:** that line. method: \`grep -c -E 'MARK[-]ALPHA' ...")"
G23_R45="$(g23_ref "(in the entry of CIAC-44) **New** **CIAC-45 $G23_SP:** that line. method: \`grep -c -E 'MARK[-]ALPHA' ...")"
[ "$(g23_all "$J23" CIAC-43)" = "$G23_P3 & $G23_R43A" ] && [ "$(g23_all "$J23" CIAC-44)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-45)" = "$G23_R45" ] \
  && ok "V7646-AC3 the word in small letters, under an entry — a line with its id in emphasis is a criterion of its own there too: straight under an entry that ends on its *Graded mark, and indented under one with no such mark, it is an ERROR, and the entry keeps its PASS" \
  || bad "V7646-AC3 the word in small letters, under an entry — CIAC-43 '$(g23_all "$J23" CIAC-43)' (want '$G23_P3 & $G23_R43A'), CIAC-44 '$(g23_all "$J23" CIAC-44)', CIAC-45 '$(g23_all "$J23" CIAC-45)' (want '$G23_R45')"
g23_is "V7646-AC3 marker in a fence" "$J23" CIAC-85 "$(g23_why method-marker-absent)" "an entry whose only marker stands in a fenced block is reported, never passed by as an entry with no method"
G23_R96="$(g23_ref "- The \`CIAC-96\` tag stands ahead of **CIAC-88 $G23_SP:** an id inside a code ...")"
[ "$(g23_all "$J23" CIAC-96)" = "$G23_R96" ] && [ -z "$(g23_all "$J23" CIAC-88)" ] \
  && ok "V7646-AC3 an id in a code span — the line is reported under the first id on it, which stands in a code span" \
  || bad "V7646-AC3 an id in a code span — CIAC-88 '$(g23_all "$J23" CIAC-88)', CIAC-96 '$(g23_all "$J23" CIAC-96)'"
[ "$(g23_all "$J23" CIAC-56)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-57)" = "$(g23_why ciac-unparsed)" ] && [ -z "$(g23_all "$J23" CIAC-98)" ] \
   && [ "$(g23_all "$J23" CIAC-60)" = "PASS/integration-method-succeeded" ] && [ "$(g23_all "$J23" CIAC-61)" = "$(g23_why ciac-unparsed)" ] \
  && ok "V7646-AC3 two ids — a heading, or an id cell, that names two ids grades the first and reports the second; an id in the entry's text is a mention" \
  || bad "V7646-AC3 two ids — CIAC-56 '$(g23_all "$J23" CIAC-56)', CIAC-57 '$(g23_all "$J23" CIAC-57)', CIAC-98 '$(g23_all "$J23" CIAC-98)', CIAC-60 '$(g23_all "$J23" CIAC-60)', CIAC-61 '$(g23_all "$J23" CIAC-61)'"
[ "$(g23_all "$J23" CIAC-75)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-76)" = "$(g23_why ciac-unparsed)" ] && [ "$(g23_all "$J23" CIAC-77)" = "$G23_P3" ] && [ -z "$(g23_all "$J23" CIAC-97)" ] \
  && ok "V7646-AC3 two ids, each with a bracket — a bracket does not end the heading, so the id after it is reported; an id inside a bracket is a mention" \
  || bad "V7646-AC3 two ids, each with a bracket — CIAC-75 '$(g23_all "$J23" CIAC-75)', CIAC-76 '$(g23_all "$J23" CIAC-76)', CIAC-77 '$(g23_all "$J23" CIAC-77)', CIAC-97 '$(g23_all "$J23" CIAC-97)'"
G23_R78="$(g23_ref "- [ ] **CIAC-78–79 $G23_SP:** a range with an en dash. *Method:* \`grep -c -E ...")"
G23_R80="$(g23_ref "- [ ] **CIAC-80—81 $G23_SP:** a range with an em dash. *Method:* \`grep -c -E ...")"
[ "$(g23_all "$J23" CIAC-78)" = "$G23_R78" ] && [ "$(g23_all "$J23" CIAC-80)" = "$G23_R80" ] && [ "$(g23_all "$J23" CIAC-82)" = "$G23_P3" ] \
  && ok "V7646-AC3 a dash after the number — a range written with an en or an em dash is an ERROR, as with a hyphen; a dash after a space is punctuation, and the entry is graded" \
  || bad "V7646-AC3 a dash after the number — CIAC-78 '$(g23_all "$J23" CIAC-78)', CIAC-80 '$(g23_all "$J23" CIAC-80)', CIAC-82 '$(g23_all "$J23" CIAC-82)'"
[ "$(g23_all "$J23" CIAC-58)" = "$G23_R58" ] && [ -z "$(g23_all "$J23" CIAC-59)" ] \
  && ok "V7646-AC3 slash — an id run on with a slash is reported under its first number, and the second is a stated limit: no record names it" \
  || bad "V7646-AC3 slash — CIAC-58 '$(g23_all "$J23" CIAC-58)', CIAC-59 '$(g23_all "$J23" CIAC-59)'"
g23_is "V7646-AC3 ticked box" "$J23" CIAC-70 "$G23_P3" "an entry whose box is ticked is an entry"
g23_is "V7646-AC3 ticked box, scan" "$J23" CIAC-71 "$(g23_why ciac-unparsed)" "the x of a ticked box does not hide the id after it from the scan"
g23_is "V7646-AC3 comment in a fence" "$J23" CIAC-72 "$G23_P3" "a '# comment' line inside a fenced block does not end the section, so the entry after the block is read"
g23_is "V7646-AC3 shorter fence line" "$J23" CIAC-90 "$G23_P3" "a fence line shorter than the one that opened the block closes nothing, so the entry after the block is read"
g23_is "V7646-AC3 heading in a tilde fence" "$J23" CIAC-92 "$G23_P3" "a heading inside a block of tildes does not end the section, so the entry after the block is read"
g23_is "V7646-AC2 nested table" "$J23" CIAC-66 "$G23_LEFT" "a table nested under an entry ends its clause and stays its text: the command in it is named as one that did not run"
g23_is "V7646-AC2 nested table, blank line" "$J23" CIAC-73 "$G23_LEFT" "and so is one after a blank line"
g23_is "V7646-S1 marker in a nested table" "$J23" CIAC-67 "$G23_P3" "a marker in a cell of a nested table is data, and the entry's own marker after the table designates the method"
g23_is "V7646-S1 open label, en dash" "$J23" CIAC-68 "$G23_P3" "the emphasised word Method with an en dash after it designates the method"
g23_is "V7646-S1 three words" "$J23" CIAC-69 "$G23_NAMES" "three words ahead of 'method' are a sentence and not a label"
# The ids the grader emits against the ids the lint's own scan declares, as sets.
G23_EMIT="$(sed -n 's/.*"id":"\(CIAC-[0-9]*[a-z]*\)".*/\1/p' <<<"$J23" | sort -u | tr '\n' ' ')"
G23_DECL="$(awk -F'\t' '$1 == "CIAC-LINT-SET" { print $2 }' <<<"$L23" | tr ' ' '\n' | sort -u | tr '\n' ' ')"
[ "$G23_EMIT" = "$G23_DECL" ] && [ "$(wc -w <<<"$G23_EMIT" | tr -d ' ')" = 88 ] && [ "$RC23" -eq 3 ] \
  && ok "V7646-AC3 count — the grader emits a record for each of the 88 ids the lint's own scan declares, and for no other; the unread ones reach the exit (3)" \
  || bad "V7646-AC3 count — emitted '$G23_EMIT', declared '$G23_DECL', rc $RC23 (want the same 88 ids and rc 3)"

# --- V7646-S1: which marker designates the method. ---
g23_is "V7646-S1 qualified label" "$J23" CIAC-17 "$G23_P3" "a label with a word ahead of 'method' designates the method"
[ "$(g23_all "$J23" CIAC-18)" = "$G23_P3" ] && [ "$(g20_fv "$J23" "$G20_CIAC" CIAC-18 method)" = "$G23_CALPHA expect 3" ] \
  && ok "V7646-S1 bracketed label — a label with a bracket after 'method' designates the method, and the bracket is no part of the emitted method" \
  || bad "V7646-S1 bracketed label — CIAC-18 '$(g23_all "$J23" CIAC-18)', method '$(g20_fv "$J23" "$G20_CIAC" CIAC-18 method)'"
g23_is "V7646-S1 open label" "$J23" CIAC-37 "$G23_P3" "the emphasised word Method with a dash after it designates the method"
g23_is "V7646-S1 plain marker" "$J23" CIAC-38 "$G23_P3" "the word Method and a colon, with no emphasis, designates the method"
g23_is "V7646-S1 mention" "$J23" CIAC-19 "$G23_NAMES" "a label that only mentions a method designates none, so the command it stands beside is reported as one that did not run"
g23_is "V7646-S1 two markers" "$J23" CIAC-20 "$(g23_why method-marker-ambiguous)" "two markers of two kinds are not chosen between"
g23_is "V7646-S1 masked" "$J23" CIAC-21 "$G23_P3" "a marker quoted inside a code span is not a marker"
g23_is "V7646-S1 quoted line" "$J23" CIAC-22 "$G23_P3" "a marker on a quoted line is a note, not a marker"
g23_is "V7646-S1 no marker, a command" "$J23" CIAC-23 "$G23_NAMES" "an entry with no marker that names a command the verifier would run is reported, naming the command"
g23_is "V7646-S1 no marker, no command" "$J23" CIAC-24 "$G23_NOMARK" "an entry with no marker that names no command is the named SKIP"

# --- V7646-AC5: a table row is graded from its whole method cell, and each row is a record. ---
g23_is "V7646-AC5" "$J23" CIAC-26 "FAIL/co-occurrence count=3 (wanted <= 2) & FAIL/co-occurrence count=0 (wanted == 1)" "two rows for one id are two records, and each is graded on the comparator that stands outside its code span"
G23_CELLS="$(grep -F '"id":"CIAC-26"' <<<"$J23" | sed -n 's/.*"method":"\([^"]*\)".*/\1/p' || true)"
[ "$G23_CELLS" = "$G23_CALPHA at most 2"$'\n'"$G23_COMEGA expect 1" ] \
  && ok "V7646-AC5 cell — each record's method is the whole cell, backticks and comparator kept" \
  || bad "V7646-AC5 cell — the emitted methods read '$G23_CELLS'"
# The letter of a lettered id is read in a table row by the rule the declared-id scan uses, so
# the two readers name one id: a letter that ends the id is part of it, and letters that run on
# are not.
G23_TF='PASS/integration-method-succeeded'
[ "$(g23_all "$J23" CIAC-40a)" = "$G23_TF" ] && [ "$(g23_all "$J23" CIAC-40b)" = "$G23_TF" ] && [ -z "$(g23_all "$J23" CIAC-40)" ] \
  && ok "V7646-AC5 lettered rows — two lettered ids in a table are two records, each under its own id and graded, and no record is named CIAC-40" \
  || bad "V7646-AC5 lettered rows — CIAC-40a '$(g23_all "$J23" CIAC-40a)', CIAC-40b '$(g23_all "$J23" CIAC-40b)', CIAC-40 '$(g23_all "$J23" CIAC-40)' (want '$G23_TF' twice and no CIAC-40)"
g23_is "V7646-AC5 lettered rows CONTROL" "$J23" CIAC-41 "$G23_TF" "the row with no letter reads as it did"
g23_is "V7646-AC5 letters that run on" "$J23" CIAC-42 "$G23_TF" "a row whose letters run on after the number is read under the number alone, as the scan declares it"
[ "$(g23_lint "$L23" CIAC-40a)" = "CLEAN -" ] && [ "$(g23_lint "$L23" CIAC-40b)" = "CLEAN -" ] && [ -z "$(g23_lint "$L23" CIAC-40)" ] \
  && ok "V7646-AC5 lettered rows LINT — the lint reads both rows clean under the same two ids, and none under CIAC-40" \
  || bad "V7646-AC5 lettered rows LINT — CIAC-40a '$(g23_lint "$L23" CIAC-40a)', CIAC-40b '$(g23_lint "$L23" CIAC-40b)', CIAC-40 '$(g23_lint "$L23" CIAC-40)'"

[ "$(g23_all "$J23" CIAC-62)" = "$G23_P3 & $G23_F2" ] && [ "$(g23_all "$J23" CIAC-63)" = "$G23_P3" ] && [ "$(g23_all "$J23" CIAC-74)" = "$G23_P3 & $G23_F2" ] \
  && ok "V7646-AC5 a row is not a header — a later row whose predicate says 'the method of the second limb' or 'the predicate of the next row' is graded, and a note row between two criteria moves no column" \
  || bad "V7646-AC5 a row is not a header — CIAC-62 '$(g23_all "$J23" CIAC-62)', CIAC-63 '$(g23_all "$J23" CIAC-63)', CIAC-74 '$(g23_all "$J23" CIAC-74)'"
[ "$(g23_all "$J23" CIAC-64)" = "$(g23_why ciac-unparsed)" ] && [ "$(g23_all "$J23" CIAC-65)" = "$(g23_why ciac-unparsed)" ] \
  && ok "V7646-AC5 no header — a table that opens on a criterion has no method column, so both its rows are reported and neither is read as the header of the other" \
  || bad "V7646-AC5 no header — CIAC-64 '$(g23_all "$J23" CIAC-64)', CIAC-65 '$(g23_all "$J23" CIAC-65)'"

G23_COLS="ERROR/method-columns-ambiguous (more than one column matches Method, and none is read: Method (first) · Method (second)) — nothing was graded: | CIAC-84 | two commands, and no column named for one | \`test -f NO-SUCH-FILE.md\` | \`test -f README.md\` |"
[ "$(g23_all "$J23" CIAC-83)" = "$G23_F2" ] && [ "$(g23_all "$J23" CIAC-84)" = "$G23_COLS" ] \
  && ok "V7646-AC5 two method columns — of two headers that name a method, the one that reads Method is the column; where neither does, the row is an ERROR naming both, never graded on the last" \
  || bad "V7646-AC5 two method columns — CIAC-83 '$(g23_all "$J23" CIAC-83)', CIAC-84 '$(g23_all "$J23" CIAC-84)'"

# --- V7646-AC3: conservation. No line that names an id beside a method marker is without a record. ---
# g23_sweep <plan> [known] — a plan of 48 lines, CIAC-201 to CIAC-248: every place a line can stand
# in, crossed with everything that may stand ahead of its id. Each holds a marker and a command that
# counts 3 against "expect 0", so a PASS or a missing record is a lost criterion. A quote under an
# entry and a nested item each stand under a good entry of their own, CIAC-301 and up. With "known",
# every one of the 48 ids has a good entry too, at the end.
G23_AHEAD=$'\n**New** \n*New* \nNew: \n(b) \n[note](x.md) \n`new` \n**New** **again** '
g23_sweep() {
  local n=200 place ahead line under
  { printf '# vTEST Release Plan — generated\n\n## Cross-Issue Acceptance Criteria\n'
    for place in item margin quote under fence nested; do
      while IFS= read -r ahead; do
        n=$((n + 1)); line="$ahead**CIAC-$n $G23_SP:** a line. *Method:* $G23_CALPHA expect 0."; under="- [ ] **CIAC-$((n + 100)) $G23_SP:** a good entry. *Method:* $G23_CALPHA expect 3."
        case "$place" in
          item)   printf -- '- [ ] %s\n' "$line" ;;
          margin) printf '\n%s\n' "$line" ;;
          quote)  printf '\n> %s\n' "$line" ;;
          under)  printf '%s\n> %s\n' "$under" "$line" ;;
          fence)  printf '\n```\n%s\n```\n' "$line" ;;
          nested) printf '%s\n  - [ ] %s\n' "$under" "$line" ;;
        esac
      done <<< "$G23_AHEAD"
    done
    if [ "${2:-}" = known ]; then for n in $(seq 201 248); do printf -- '\n- [ ] **CIAC-%s %s:** a good entry. *Method:* %s expect 3.\n' "$n" "$G23_SP" "$G23_CALPHA"; done; fi
  } > "$1"
}
# g23_tally <json> — over CIAC-201 to CIAC-248: ids with no record / PASS records / ERROR and FAIL records.
g23_tally() {
  awk '/"id":"CIAC-2[0-4][0-9]"/ { match($0, /"id":"CIAC-[0-9]+"/); id = substr($0, RSTART + 11, 3); if (id < 201 || id > 248) next
         if (!(id in s)) { s[id] = 1; ids++ }
         if ($0 ~ /"verdict":"PASS"/) p++; if ($0 ~ /"verdict":"(ERROR|FAIL)"/) e++ }
       END { printf "%d/%d/%d", 48 - ids, p, e }' <<<"$1"
}
g23_sweep "$MUTD23/sweep.md"; g23_sweep "$MUTD23/sweep-known.md" known
set +e
G23_SW="$("$VERIFY" --format=json --root "$REPO_ROOT" "$MUTD23/sweep.md" 2>/dev/null)"
G23_SWK="$("$VERIFY" --format=json --root "$REPO_ROOT" "$MUTD23/sweep-known.md" 2>/dev/null)"
set -e
[ "$(grep -c -F '*Method:*' "$MUTD23/sweep.md")/$(grep -c -F '*Method:*' "$MUTD23/sweep-known.md")" = "64/112" ] \
  && ok "V7646-AC3 conservation SENSITIVITY — the two generated plans hold 48 lines under test beside 16 good entries, and beside 64" \
  || bad "V7646-AC3 conservation — the generated plans hold $(grep -c -F '*Method:*' "$MUTD23/sweep.md")/$(grep -c -F '*Method:*' "$MUTD23/sweep-known.md") markers (want 64/112)"
[ "$(g23_tally "$G23_SW")" = "0/0/48" ] \
  && ok "V7646-AC3 conservation, a new id — a line in a list, at the margin, in a quote, in a quote under an entry, in a fenced block or nested in an entry, with nothing or any of seven things ahead of its id: none of the 48 ids is without a record, and none reads PASS" \
  || bad "V7646-AC3 conservation, a new id — ids with no record/PASS/ERROR or FAIL: $(g23_tally "$G23_SW") (want 0/0/48)"
[ "$(g23_tally "$G23_SWK")" = "0/48/48" ] \
  && ok "V7646-AC3 conservation, a known id — with a good entry for each of the 48 ids, the ERROR and FAIL records still number the 48 lines, and each good entry PASSes once" \
  || bad "V7646-AC3 conservation, a known id — ids with no record/PASS/ERROR or FAIL: $(g23_tally "$G23_SWK") (want 0/48/48)"

# --- V7646-AC3: a backtick hides nothing. Spans pair by the length of their run, as Markdown pairs them. ---
# g23_row <json> <first> <last> — one letter for each record of CIAC-<first> to CIAC-<last>, in the order
# of the ids: P PASS, F FAIL, S SKIP, N UNRUNNABLE, B ERROR marker-in-backticks, U ERROR ciac-unparsed,
# E another ERROR; a dot is an id with no record, and brackets hold the records of an id with several.
g23_row() {
  awk -v a="$2" -v b="$3" '/"id":"CIAC-[0-9]+"/ { match($0, /"id":"CIAC-[0-9]+"/); id = substr($0, RSTART + 11, RLENGTH - 12) + 0
         match($0, /"verdict":"[A-Z]+"/); v = substr($0, RSTART + 11, RLENGTH - 12)
         c = v == "UNRUNNABLE" ? "N" : substr(v, 1, 1); if (v == "ERROR") c = /marker-in-backticks/ ? "B" : (/ciac-unparsed/ ? "U" : "E")
         s[id] = s[id] c }
       END { for (i = a; i <= b; i++) { c = s[i]; if (c == "") c = "."; if (length(c) > 1) c = "(" c ")"; printf "%s", c } }' <<<"$1"
}
g23_head() { printf '# vTEST Release Plan — generated\n\n## Cross-Issue Acceptance Criteria\n'; }
# g23_cut <tool> <plan> — VRP_JSON for a cut-down plan.
g23_cut() { set +e; VRP_JSON="$("$1" --format=json --root "$REPO_ROOT" "$2" 2>/dev/null)"; set -e; }
# g23_cut_lint <tool> <plan> — LINT_OUT for a cut-down plan.
g23_cut_lint() { set +e; LINT_OUT="$("$1" --ciac-lint --root "$REPO_ROOT" "$2" 2>/dev/null)"; set -e; }
# g23_ticks <plan> — CIAC-401 to CIAC-432: a backtick that is text, in four forms (inside a double run,
# escaped, inside a span that ends on the next line, and with no partner), in four places (ahead of the
# id, between the id and the marker, between the marker and the command, after the command), with the
# id first on its line, then with a word ahead of it. The command counts 3 against "expect 0".
# CIAC-433 to CIAC-436 are the control: a good entry that holds each form after its command.
g23_ticks() {
  local n=400 order place form a b c d
  { g23_head
    for order in id word; do for place in ahead between after end; do for form in 'the ``a`b`` form' 'the \` sign' $'the `a\nb` words' 'the ` sign'; do
      n=$((n + 1)); a=""; b=""; c=""; d=""
      case "$place" in ahead) a="A note on $form" ;; between) b="$form, " ;; after) c="$form, then " ;; end) d=", $form," ;; esac
      if [ "$order" = word ]; then a="${a:+$a, }New: "; elif [ -n "$a" ]; then a="$a"$'\n'; fi
      printf '\n%s**CIAC-%s %s:** %sa line. *Method:* %s%s%s expect 0.\n' "$a" "$n" "$G23_SP" "$b" "$c" "$G23_CALPHA" "$d"
      if [ "$n" -gt 412 ] && [ "$n" -le 416 ]; then printf '\n**CIAC-%s %s:** a good entry. *Method:* %s, %s, expect 3.\n' "$((n + 20))" "$G23_SP" "$G23_CALPHA" "$form"; fi
    done; done; done
  } > "$1"
}
# g23_edges <plan> — CIAC-441 to CIAC-448: a backtick with no partner in one block, and another behind
# the marker of a line in the next. However the two pair, the line is reported.
# CIAC-449 is an entry straight under a quote that holds one.
g23_edges() {
  local n=440 edge
  { g23_head
    for edge in $'A note on the ` sign.\n\n' $'- a note on the ` sign.\n- ' $'### On the ` sign\n' $'A title on the ` sign\n---\n' $'~~~\nthe ` sign\n~~~\n' $'| the ` sign |\n' $'A note on the ` sign.\n> ' $'> ~~~\n> the ` sign\n> ~~~\n> '; do
      n=$((n + 1)); printf '\n%sNew: **CIAC-%s %s:** a line. *Method:* read the ` sign by hand.\n' "$edge" "$n" "$G23_SP"
    done
    printf '\n> A note on the ` sign.\n**CIAC-449 %s:** a good entry. *Method:* %s expect 3.\n' "$G23_SP" "$G23_CALPHA"
  } > "$1"
}
# g23_spans <plan> — the rest of the rule, a line each: CIAC-451, an entry below a line that opens with
# a span in a run of three; 452, a command in a double run; 453, one that holds a backtick, which cannot
# be run as it is written; 454, a command after the clause, behind a backtick with no partner; 455, a
# second id quoted in a double run; 456, a second id behind a backtick with no partner; 457, an entry
# that opens in the middle of a span; 460, a line in a fenced block of four that quotes one of three.
g23_spans() {
  local cmd="${G23_CALPHA//\`/}"
  { g23_head
    printf '\n```a``` opens this line.\n\n- [ ] **CIAC-451 %s:** a good entry. *Method:* %s expect 3.\n' "$G23_SP" "$G23_CALPHA"
    printf -- '- [ ] **CIAC-452 %s:** a good entry. *Method:* ``%s`` expect 3.\n' "$G23_SP" "$cmd"
    printf -- '- [ ] **CIAC-453 %s:** a line. *Method:* ``grep -q -v "A`B" %s``.\n' "$G23_SP" "$FIX_MARK"
    printf -- '- [ ] **CIAC-454 %s:** a good entry. *Method:* %s expect 3.\n  - then the ` sign, and %s.\n' "$G23_SP" "$G23_CALPHA" "$G23_COMEGA"
    printf -- '- [ ] **CIAC-455** ``CIAC-458`x`` %s: a good entry. *Method:* %s expect 3.\n' "$G23_SP" "$G23_CALPHA"
    printf -- '- [ ] **CIAC-456** ` CIAC-459 %s: a line. *Method:* %s expect 0.\n' "$G23_SP" "$G23_CALPHA"
    printf '\n````\n```\na sample\n```\n**CIAC-460 %s:** in a block. *Method:* %s expect 3.\n\n````\n' "$G23_SP" "$G23_CALPHA"
    printf '\nA note on `the\n**CIAC-457 %s:** a line. *Method:* read it` by hand.\n' "$G23_SP"
  } > "$1"
}
# g23_bare <plan> — what stands in backticks is reported as anything else is. CIAC-501 to CIAC-504, a
# word ahead of the id and a stray backtick on each side of an end this reader does not know: two
# cells of a row, a title over one dash, a heading that opens a list item, a quote at the margin under
# one in an item. 505 to 510, three of those ends inside an entry with no method, which is not to PASS
# on the one it finds there. 511 and 512, a stray backtick on each side of the marker in one paragraph,
# with a word ahead of the id and with the id first. 513 to 515, an id in backticks and its marker on
# the next line, the reverse, and both in one span. 516 and 517, a line in an entry that names the
# entry's id and then another, both plain. 518 and 519, a second id in backticks in a heading; 520 and
# 521, a second id in a heading behind a colon in backticks. 522 and 523, an id in emphasis in
# backticks beside the word in small letters, on a line in an entry.
g23_bare() {
  local cmd="*Method:* $G23_CALPHA expect" stray='the ` sign'
  { g23_head
    printf '\n| Area | Criterion | Check |\n|---|---|---|\n| reader | **CIAC-501 %s:** %s | %s 0, not the ` key |\n' "$G23_SP" "$stray" "$cmd"
    printf '\n%s\n-\nNew: **CIAC-502 %s:** a line. %s 0, not the ` key.\n' "$stray" "$G23_SP" "$cmd"
    printf -- '\n- ### %s\n  New: **CIAC-503 %s:** a line. %s 0, not the ` key.\n' "$stray" "$G23_SP" "$cmd"
    printf -- '\n- an item\n  > %s\n> New: **CIAC-504 %s:** a line. %s 0, not the ` key.\n' "$stray" "$G23_SP" "$cmd"
    printf -- '\n- [ ] **CIAC-505 %s:** a line.\n\n  Area | Criterion | Check\n  ---|---|---\n  the ` key | **CIAC-506 %s:** %s | %s 3\n' "$G23_SP" "$G23_SP" "$stray" "$cmd"
    printf -- '\n- [ ] **CIAC-507 %s:** a line.\n  - ### %s\n    New: **CIAC-508 %s:** a line, not the ` key. %s 3.\n' "$G23_SP" "$stray" "$G23_SP" "$cmd"
    printf -- '\n- [ ] **CIAC-509 %s:** a line.\n  %s\n  -\n  New: **CIAC-510 %s:** a line, not the ` key. %s 3.\n' "$G23_SP" "$stray" "$G23_SP" "$cmd"
    printf '\nNew: **CIAC-511 %s:** %s. %s 0, not the ` key.\n\n**CIAC-512 %s:** %s. %s 0, not the ` key.\n' "$G23_SP" "$stray" "$cmd" "$G23_SP" "$stray" "$cmd"
    printf '\nNew `CIAC-513`: a line.\n%s 0.\n\nNew CIAC-514: a line.\n`*Method:*` %s expect 0.\n\nNew `CIAC-515: a line.\n*Method:*` %s expect 0.\n' "$cmd" "$G23_CALPHA" "$G23_CALPHA"
    printf -- '\n- [ ] **CIAC-516 %s:** a line.\n  Unlike CIAC-516, CIAC-517 %s: a line. %s 3.\n' "$G23_SP" "$G23_SP" "$cmd"
    printf -- '- [ ] **CIAC-518, `CIAC-519` %s:** a good entry. %s 3.\n' "$G23_SP" "$cmd"
    printf -- '- [ ] **CIAC-520 `a:b` CIAC-521 %s:** a good entry. %s 3.\n' "$G23_SP" "$cmd"
    printf -- '- [ ] **CIAC-522 %s:** a good entry. %s 3.\n  New `**CIAC-523 %s:**` a line. method: %s expect 0.\n' "$G23_SP" "$cmd" "$G23_SP" "$G23_CALPHA"
  } > "$1"
}
# g23_quoted <plan> — when a label in the backticks of an entry is a word. CIAC-531 and 532, a quoted
# label stands free, in four spellings, beside the marker; 533, it stands alone. 534 to 537, a second
# marker that counts 3 as it says, below one that does not: that one stands between two stray
# backticks; between two literal ones, so it is in no code; behind a line end in its code; and, glued to
# a span on each side, behind a heading that opens a list item. 538, a command that searches for the
# label; 539 and 540, the same search as the lint help words it, with the count that is there and with one more.
g23_quoted() {
  local good="*Method:* $G23_CALPHA expect 3." bad="*Method:* $G23_CALPHA expect 0" n
  n="$(grep -c -F '*Method:*' "$REPO_ROOT/$FIX_MARK")"
  { g23_head
    printf -- '- [ ] **CIAC-531 %s:** the `*Method:*` label is read. %s\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-532 %s:** a label (`**Method (amended):**`), the word `Method:`, and ``*Method:*``, too. %s\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-533 %s:** the `*Method:*` label, and no more.\n' "$G23_SP"
    printf -- '- [ ] **CIAC-534 %s:** the ` sign. %s, not the ` key.\n  %s\n' "$G23_SP" "$bad" "$good"
    printf -- '- [ ] **CIAC-535 %s:** a line. \\`*Method:*`` %s expect 0.\n  %s\n' "$G23_SP" "$G23_CALPHA" "$good"
    printf '\n**CIAC-536 %s:** the `\n*Method:*` label. %s\n' "$G23_SP" "$good"
    printf -- '\n- [ ] **CIAC-537 %s:** a line.\n  - ### The ` sign\n    `a`*Method:*%s expect 0, the ` key. %s\n' "$G23_SP" "$G23_CALPHA" "$good"
    printf -- "- [ ] **CIAC-538 %s:** a line. *Method:* \`grep -c '*Method:*' %s\` expect %s.\n" "$G23_SP" "$FIX_MARK" "$n"
    printf -- "- [ ] **CIAC-539 %s:** a good entry. *Method:* \`grep -c '[*][M]ethod:[*]' %s\` expect %s.\n" "$G23_SP" "$FIX_MARK" "$n"
    printf -- "- [ ] **CIAC-540 %s:** a line. *Method:* \`grep -c '[*][M]ethod:[*]' %s\` expect %s.\n" "$G23_SP" "$FIX_MARK" "$((n + 1))"
  } > "$1"
}
# g23_inner <plan> — CIAC-551 to CIAC-557: a good entry with a stray backtick ahead of an end this reader
# knows, and its marker behind it: a blank line, a list item, a heading, the rule under a title, a nested
# table row and a fenced block; and an entry straight under a quote that holds one. Paired over that
# end, two backticks would hide the marker.
g23_inner() {
  local good="*Method:* $G23_CALPHA expect 3." n=550 end
  { g23_head
    for end in $'the ` sign.\n\n  ' $'the ` sign.\n  - ' $'a line.\n  ### The ` sign\n  ' $'a line.\n  The ` sign\n  ---\n  ' $'the ` sign.\n  | a | b |\n  ' $'the ` sign.\n  ~~~\n  a\n  ~~~\n  '; do
      n=$((n + 1)); printf -- '\n- [ ] **CIAC-%s %s:** %s%s\n' "$n" "$G23_SP" "$end" "$good"
    done
    printf '\n> A note on the ` sign.\n**CIAC-557 %s:** a good entry. %s\n' "$G23_SP" "$good"
  } > "$1"
}
g23_ticks "$MUTD23/ticks.md"; g23_edges "$MUTD23/edges.md"; g23_spans "$MUTD23/spans.md"
# g23_left <plan> — an entry in bold and a list item further left. CIAC-561 and 562, indented in a list item,
# with no method, and the method of the next item, on its first line and on the line under it. The rest are
# graded: 563, at the margin, and 564, indented, each with its method in a list under it; 565, indented,
# with a method of its own ahead of the next item; 566, with a list in a fenced block ahead of its method.
# 567, a method of its own and one in the next item, is two markers. 568, the method opens the next item.
g23_left() {
  local good="*Method:* $G23_CALPHA expect 3."
  { g23_head
    printf -- '- a\n  **CIAC-561 %s:** by eye.\n- holds. %s\n' "$G23_SP" "$good"
    printf -- '\n- a\n  **CIAC-562 %s:** by eye.\n- holds.\n  %s\n' "$G23_SP" "$good"
    printf -- '\n**CIAC-563 %s:** a line.\n- %s\n' "$G23_SP" "$good"
    printf -- '\n- a\n  **CIAC-564 %s:** a line.\n  - %s\n' "$G23_SP" "$good"
    printf -- '\n- a\n  **CIAC-565 %s:** a line. %s\n- b\n' "$G23_SP" "$good"
    printf -- '\n- a\n  **CIAC-566 %s:** a line.\n~~~\n- b\n~~~\n  %s\n' "$G23_SP" "$good"
    printf -- '\n- a\n  **CIAC-567 %s:** a line. %s\n- holds. %s\n' "$G23_SP" "$good" "$good"
    printf -- '\n- a\n  **CIAC-568 %s:** by eye.\n- %s\n' "$G23_SP" "$good"
  } > "$1"
}
# g23_put <first> <entry>... — entries from CIAC-<first> on: what stands ahead of the id, an @, and the lines
# below the entry's own. The method counts 3 as it says, so an entry that takes one PASSes.
g23_put() {
  local n="$1" e; shift
  for e in "$@"; do printf '\n%s**CIAC-%s %s:** a line.\n%s\n' "${e%%@*}" "$n" "$G23_SP" "${e#*@}"; n=$((n + 1)); done
}
# g23_behind <plan> — the one marker stands behind something that is not the entry. A list item: 571 to 575
# under an entry in bold, one that opens with an id, one a space in, one below a label line with the method on
# the line under it, one the item of the marker is nested in, and one with an id beside the item of the marker;
# 576 to 578 under a list entry, one a space in, one nested, one two spaces in under a number. Another
# criterion on a line of the paragraph: 579 to 585, its id in bold, with a dash inside the bold and behind it,
# with no hyphen and with words, in italics, and plain with a colon; 586, in a heading nested in the entry.
# A heading beside the entry: 587 to 590, three spaces in, one, two under a number, and two behind a tab.
# What is refused on purpose, and stated: 591, words ahead of the marker in its item; 592, a wrapped line that
# starts like a list number; 593, a paragraph below a list; 594, a label that is spelled like an id. 595, a line
# that opens no entry, and a heading a space in under it.
g23_behind() {
  local good="*Method:* $G23_CALPHA expect 3."
  { g23_head
    g23_put 571 "@- [ ] **INT-1 (#7):** holds. $good" "@ - holds. $good" $'@**Integration ACs:**\n- holds.\n  '"$good" $'@- holds.\n  - '"$good" $'@- [ ] **INT-1 (#7):** holds.\n- '"$good" \
      "- [ ] @ - [ ] **INT-1 (#7):** holds. $good" "- [ ] @  - [ ] **INT-1 (#7):** holds. $good" "1. @  - holds. $good"
    g23_put 579 "@**INT-1 (#7):** holds. $good" "@**INT-1 — a title.** $good" "@**INT-1** — holds. $good" "@**AC1 holds.** $good" "@*INT-1 (#7):* holds. $good" "@INT-1 (#7): holds. $good" "@INT-1a: holds. $good" \
      $'- [ ] @  ### INT-1 (#7)\n  holds. '"$good"
    g23_put 587 $'@   ### The next part\n   holds. '"$good" $'- [ ] @ ### The next part\n holds. '"$good" $'1. @  ### The next part\n  holds. '"$good" $'-\t@  ### The next part\n  holds. '"$good"
    g23_put 591 "- [ ] @  - For the reader: $good" "- [ ] @  2026. It holds. $good" $'- [ ] @  - a file\n\n  '"$good" "- [ ] @  **UTF-8:** holds. $good" $'New @ ### A note\n holds. '"$good"
  } > "$1"
}
# g23_own <plan> — beside each of those, a form whose method is the entry's. 601 to 604, a list under an entry in
# bold: the marker opens its item, by itself, beside a field, a space further in, and beside one behind a tab.
# 605 to 609, an id that is a word of the sentence: in bold, in italics, plain with a bracket and no colon, glued
# to a word, and the entry's own. 610 to 612, a list entry: a checkbox ahead of the marker, a field list, and a
# heading nested in the entry. 613, an item under a number. 614 and 615, another criterion in a quote and in a
# fenced block ahead of the method; 616, one in the next item, which the method stands ahead of.
g23_own() {
  local good="*Method:* $G23_CALPHA expect 3."
  { g23_head
    g23_put 601 "@- $good" $'@- *Predicate:* holds.\n- '"$good" $'@- *Predicate:* holds.\n - '"$good" $'@-\t*Predicate:* holds.\n  - '"$good" \
      "@**AC-2** of #7 holds. $good" "@*AC-2* of #7 holds. $good" "@AC-2 (#7) holds. $good" "@**S3-only** edits hold. $good" "@**CIAC-609's two edits** hold. $good" \
      "- [ ] @  - [ ] $good" $'- [ ] @  - *Predicate:* holds.\n  - '"$good" $'- [ ] @  ### Both edits\n  '"$good" "1. @   - $good" \
      $'- [ ] @  > **INT-1 (#7):** holds.\n\n  '"$good" $'- [ ] @~~~\n**INT-1 (#7):** holds.\n~~~\n  '"$good" "@$good"$'\n- [ ] **INT-1 (#7):** by eye.'
  } > "$1"
}
# g23_halves <plan> — CIAC-621, a line that opens no entry, its label left open in backticks. 622 to 624, a label
# that is no quoted word, ahead of the entry's method, and the command there counts 3 against "expect 0": only its
# end stands in code; a letter stands straight ahead of its backtick; one stands straight behind. 625 and 626,
# the one marker, with its start in code and with its end. 627, an entry with no marker, over a quoted line that
# names CIAC-628 and has one.
g23_halves() {
  local good="*Method:* $G23_CALPHA expect 3." cmd="$G23_CALPHA expect 0." open='``*Method (`x):*`' half='*Method (`x):*`'
  { g23_head
    printf '\nNew **CIAC-621 %s:** a line, `*Method* — %s`.\n' "$G23_SP" "${cmd//\`/}"
    printf -- '\n- [ ] **CIAC-622 %s:** a line, %s , %s %s\n' "$G23_SP" "$open" "$cmd" "$good"
    printf -- '- [ ] **CIAC-623 %s:** a line, b`*Method:*` %s %s\n- [ ] **CIAC-624 %s:** a line, `*Method:*`b %s %s\n' "$G23_SP" "$cmd" "$good" "$G23_SP" "$cmd" "$good"
    printf -- '- [ ] **CIAC-625 %s:** a line. `*Method (`x):* %s expect 3.\n- [ ] **CIAC-626 %s:** a line. %s %s expect 3.\n' "$G23_SP" "$G23_CALPHA" "$G23_SP" "$half" "$G23_CALPHA"
    printf -- '- [ ] **CIAC-627 %s:** a line.\n  > CIAC-628 is graded by *Method:* read by hand.\n' "$G23_SP"
  } > "$1"
}
g23_bare "$MUTD23/bare.md"; g23_quoted "$MUTD23/quoted.md"; g23_inner "$MUTD23/inner.md"; g23_left "$MUTD23/left.md"
# g23_clause <plan> — where the clause ends, and what opens an item. 631 to 633, a method with no command, and
# another criterion on the next line: its id in bold, plain with a colon, and under an entry in bold. 634 and 635,
# the entry's own command ahead of such a line, one that holds and one that fails, and the other way round there.
# 636 is refused on purpose, and stated: the clause wraps at a word that is spelled like an id. 637, a clause over
# two lines of its own; 638, one that wraps at an id that is a word of the sentence. 639 to 643, the marker first in
# an item: in bold with a dash, with a bracket, in underscores, and with one star and with a colon. 644, one in bold
# behind words of its item.
g23_clause() {
  local good="$G23_CALPHA expect 3." bad="$G23_CALPHA expect 0."
  { g23_head
    g23_put 631 "- [ ] @  *Method:* reading both diffs."$'\n  **INT-1 (#7):** holds. '"$good" "- [ ] @  *Method:* reading both diffs."$'\n  INT-1 (#7): holds. '"$good" "@*Method:* reading both diffs."$'\n**INT-1 (#7):** holds. '"$good" \
      "- [ ] @  *Method:* $good"$'\n  **INT-1 (#7):** holds. '"$bad" "- [ ] @  *Method:* $bad"$'\n  **INT-1 (#7):** holds. '"$good" \
      $'- [ ] @  *Method:* the count that\n  **ADR-208** (the rule) asks for: '"$good" $'- [ ] @  *Method:* the count of\n  the marks: '"$good" $'- [ ] @  *Method:* the count by which\n  **AC-2** of #7 holds: '"$good"
    g23_put 639 "- [ ] @  - **Method** — $good" "- [ ] @  - **Method** (as run): $good" "- [ ] @  - __Method__ — $good" "- [ ] @  - *Method* — $good" "- [ ] @  - **Method:** $good" "- [ ] @  - For the reader. **Method** — $good"
  } > "$1"
}
g23_behind "$MUTD23/behind.md"; g23_own "$MUTD23/own.md"; g23_halves "$MUTD23/halves.md"; g23_clause "$MUTD23/clause.md"
G23_TWANT='FFFB FFFB FFFS FFFF UUUU UUUU UUUU UUUU PPPP'; G23_TWANT="${G23_TWANT// /}"
g23_cut "$VERIFY" "$MUTD23/ticks.md"; G23_TJ="$VRP_JSON"
[ "$(grep -c -F '**CIAC-' "$MUTD23/ticks.md")/$(grep -c -F '*Method:*' "$MUTD23/ticks.md")" = "36/36" ] && [ "$(g23_row "$G23_TJ" 433 436)" = PPPP ] \
  && ok "V7646-AC3 backticks CONTROL — a good entry that holds a backtick in a double run, an escaped one, a span over a line end or one with no partner after its command PASSes" \
  || bad "V7646-AC3 backticks CONTROL — $(grep -c -F '**CIAC-' "$MUTD23/ticks.md") ids and $(grep -c -F '*Method:*' "$MUTD23/ticks.md") markers (want 36/36), and the four good entries read '$(g23_row "$G23_TJ" 433 436)'"
[ "$(g23_row "$G23_TJ" 401 416)" = "${G23_TWANT:0:16}" ] \
  && ok "V7646-AC3 backticks, the id first — with a backtick that is text in any of three forms, wherever it stands, the criterion is graded and FAILs; one with no partner ahead of the marker is an ERROR that says the marker stands in backticks, and one that hides the command alone is a SKIP that says no command is there" \
  || bad "V7646-AC3 backticks, the id first — CIAC-401 to CIAC-416 read '$(g23_row "$G23_TJ" 401 416)' (want '${G23_TWANT:0:16}')"
[ "$(g23_row "$G23_TJ" 417 432)" = "${G23_TWANT:16:16}" ] \
  && ok "V7646-AC3 backticks, a word first — whatever the form and wherever it stands, each of the 16 lines that no entry reads is an ERROR" \
  || bad "V7646-AC3 backticks, a word first — CIAC-417 to CIAC-432 read '$(g23_row "$G23_TJ" 417 432)' (want '${G23_TWANT:16:16}')"
g23_is "V7646-AC3 backticks, the reading" "$G23_TJ" CIAC-404 "$(g23_why marker-in-backticks)" "the ERROR names its reason"
g23_cut_lint "$VERIFY" "$MUTD23/ticks.md"
[ "$(g23_lint "$LINT_OUT" CIAC-404)" = "FLAG marker-in-backticks" ] && [ "$(g23_lint "$LINT_OUT" CIAC-420)" = "FLAG ciac-unparsed" ] && [ "$(g23_lint "$LINT_OUT" CIAC-433)" = "CLEAN -" ] \
  && ok "V7646-AC3 backticks LINT — the lint flags the entry and the line for the reason the grader gives, and reads the control clean" \
  || bad "V7646-AC3 backticks LINT — CIAC-404 '$(g23_lint "$LINT_OUT" CIAC-404)', CIAC-420 '$(g23_lint "$LINT_OUT" CIAC-420)', CIAC-433 '$(g23_lint "$LINT_OUT" CIAC-433)'"
g23_cut "$VERIFY" "$MUTD23/edges.md"; G23_EJ="$VRP_JSON"
[ "$(g23_row "$G23_EJ" 441 449)" = UUUUUUUUP ] \
  && ok "V7646-AC3 backticks, the edges — with a stray backtick on each side of a blank line, the start of a list item, a heading, a title's rule, a fence, a table row or the edge of a quote, the line behind that edge is an ERROR, and an entry straight under a quote PASSes" \
  || bad "V7646-AC3 backticks, the edges — CIAC-441 to CIAC-449 read '$(g23_row "$G23_EJ" 441 449)' (want 'UUUUUUUUP')"
g23_cut "$VERIFY" "$MUTD23/spans.md"; G23_SJ="$VRP_JSON"
[ "$(g23_row "$G23_SJ" 451 460)" = "PPSNPBBUUU" ] \
  && ok "V7646-AC3 backticks, the rest of the rule — a line that opens with a span in a run of three opens no fence; a command in a double run is graded, and one that holds a backtick is never run; a command behind a backtick with no partner is named; a second id in a heading is declared, quoted in a double run or behind a backtick with no partner; an entry that opens in the middle of a span is an ERROR, and so is a line in a block of four that quotes a block of three" \
  || bad "V7646-AC3 backticks, the rest of the rule — CIAC-451 to CIAC-460 read '$(g23_row "$G23_SJ" 451 460)' (want 'PPSNPBBUUU')"

# --- V7646-AC3: backticks decide which command an entry is graded on, and never whether a line is reported. ---
g23_cut "$VERIFY" "$MUTD23/bare.md"; G23_BJ="$VRP_JSON"
[ "$(g23_row "$G23_BJ" 501 504)" = UUUU ] \
  && ok "V7646-AC3 in backticks, a word first — with a stray backtick on each side of an end this reader does not know (two cells of a row, a title over one dash, a heading that opens a list item, a quote under a quote), the line is an ERROR" \
  || bad "V7646-AC3 in backticks, a word first — CIAC-501 to CIAC-504 read '$(g23_row "$G23_BJ" 501 504)' (want 'UUUU')"
[ "$(g23_row "$G23_BJ" 505 510)" = SUSUSU ] \
  && ok "V7646-AC3 in backticks, inside an entry — behind three such ends, an entry with no method never PASSes on the one of the criterion it finds there, and that criterion is an ERROR" \
  || bad "V7646-AC3 in backticks, inside an entry — CIAC-505 to CIAC-510 read '$(g23_row "$G23_BJ" 505 510)' (want 'SUSUSU')"
[ "$(g23_row "$G23_BJ" 511 515)" = UBUUU ] \
  && ok "V7646-AC3 in backticks, the marker or the id — a marker between two stray backticks is an ERROR with a word ahead of the id and with the id first; so is an id in backticks above its marker, the reverse, and both in one span" \
  || bad "V7646-AC3 in backticks, the marker or the id — CIAC-511 to CIAC-515 read '$(g23_row "$G23_BJ" 511 515)' (want 'UBUUU')"
[ "$(g23_row "$G23_BJ" 516 517)" = SU ] \
  && ok "V7646-AC3 a plain id after the entry's own — a line that names the entry's id and then another, with no emphasis, takes the marker beside it" \
  || bad "V7646-AC3 a plain id after the entry's own — CIAC-516 and CIAC-517 read '$(g23_row "$G23_BJ" 516 517)' (want 'SU')"
[ "$(g23_row "$G23_BJ" 518 523)" = PUPUPU ] \
  && ok "V7646-AC3 in backticks, beside a good entry — a second id in the heading, an id behind a colon in backticks and an id in emphasis on a line in the entry are each an ERROR, and each entry keeps its PASS" \
  || bad "V7646-AC3 in backticks, beside a good entry — CIAC-518 to CIAC-523 read '$(g23_row "$G23_BJ" 518 523)' (want 'PUPUPU')"
g23_cut "$VERIFY" "$MUTD23/quoted.md"; G23_QJ="$VRP_JSON"
[ "$(g23_row "$G23_QJ" 531 533)" = PPS ] \
  && ok "V7646-S1 a quoted label stands free — alone in its backticks, in any of four spellings, a label is a word: the entry is graded on its marker, and with no marker it is the named SKIP" \
  || bad "V7646-S1 a quoted label stands free — CIAC-531 to CIAC-533 read '$(g23_row "$G23_QJ" 531 533)' (want 'PPS')"
[ "$(g23_row "$G23_QJ" 534 537)" = BEBB ] \
  && ok "V7646-S1 no quoted label, no PASS — an entry whose first marker stands between two stray backticks, between two literal ones, behind a line end in its code, or glued to a span on each side is an ERROR, and is never graded on its second" \
  || bad "V7646-S1 no quoted label, no PASS — CIAC-534 to CIAC-537 read '$(g23_row "$G23_QJ" 534 537)' (want 'BEBB')"
[ "$(g23_row "$G23_QJ" 538 540)" = BPF ] && [ "$(grep -c -F '*Method:*' "$REPO_ROOT/$FIX_MARK")" -gt 1 ] && [ "$(grep -c -F "grep -c '[*][M]ethod:[*]' <file>" <<<"$("$VERIFY" --help 2>&1)")" = 1 ] \
  && ok "V7646-S1 a search for the label — a command that spells the label is an ERROR, and spelled as the lint help says it runs and is graded: the count that is there PASSes, one more FAILs" \
  || bad "V7646-S1 a search for the label — CIAC-538 to CIAC-540 read '$(g23_row "$G23_QJ" 538 540)' (want 'BPF'), over $(grep -c -F '*Method:*' "$REPO_ROOT/$FIX_MARK") labels"
g23_cut "$VERIFY" "$MUTD23/inner.md"; G23_NJ="$VRP_JSON"
[ "$(g23_row "$G23_NJ" 551 557)" = PPPPPPP ] \
  && ok "V7646-AC3 the edges of a paragraph — a stray backtick ahead of a blank line, a list item, a heading, a title's rule, a nested table row, a fenced block or the end of a quote does not pair with one behind it, so the marker of the entry is read and the entry PASSes" \
  || bad "V7646-AC3 the edges of a paragraph — CIAC-551 to CIAC-557 read '$(g23_row "$G23_NJ" 551 557)' (want 'PPPPPPP')"

# --- V7646-AC3: a line that carries a quote on without its sign is quoted. ---
# g23_lazy <plan> — CIAC-461, an entry with no marker above a quoted criterion, CIAC-462, that goes on
# without the sign; 463 and 464, the same, where the entry's own method is in small letters. The rest is
# the control: 465, an entry straight under a quote; 466 to 468, an entry whose marker stands behind a
# quote in a nested item, after a blank line and after a nested table row; 469, an entry whose id a
# heading under a quote names again.
g23_lazy() {
  local quote='  > a quoted note' good="*Method:* $G23_CALPHA expect 3."
  { g23_head
    printf -- '- [ ] **CIAC-461 %s:** a line.\n  > New: **CIAC-462 %s:** a quoted line\n  that goes on. %s\n' "$G23_SP" "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-463 %s:** a line. method: %s expect 0.\n  > New: **CIAC-464 %s:** a quoted line\n  that goes on. %s\n' "$G23_SP" "$G23_CALPHA" "$G23_SP" "$good"
    printf '\n> a quoted note\n**CIAC-465 %s:** a good entry. %s\n\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-466 %s:** a good entry.\n%s\n  - %s\n' "$G23_SP" "$quote" "$good"
    printf -- '- [ ] **CIAC-467 %s:** a good entry.\n%s\n\n  %s\n' "$G23_SP" "$quote" "$good"
    printf -- '- [ ] **CIAC-468 %s:** a good entry.\n%s\n  | a | b |\n  %s\n' "$G23_SP" "$quote" "$good"
    printf -- '- [ ] **CIAC-469 %s:** a good entry. %s\n\n> a note. *Method:* read by hand.\n### CIAC-469, a title\n' "$G23_SP" "$good"
  } > "$1"
}
g23_lazy "$MUTD23/lazy.md"; g23_cut "$VERIFY" "$MUTD23/lazy.md"; G23_ZJ="$VRP_JSON"
[ "$(g23_row "$G23_ZJ" 461 464)" = EUEU ] \
  && ok "V7646-AC3 a quote that goes on — an entry with no marker does not take the marker of a quoted criterion whose next line has no sign: the entry is an ERROR that names the command, and the quoted criterion is an ERROR of its own" \
  || bad "V7646-AC3 a quote that goes on — CIAC-461 to CIAC-464 read '$(g23_row "$G23_ZJ" 461 464)' (want 'EUEU')"
[ "$(g23_row "$G23_ZJ" 465 469)" = PPPPP ] \
  && ok "V7646-AC3 a quote that goes on CONTROL — an entry straight under a quote is still an entry, a nested item, a blank line and a table row end the quote above the entry's marker, and a heading ends the quote above it" \
  || bad "V7646-AC3 a quote that goes on CONTROL — CIAC-465 to CIAC-469 read '$(g23_row "$G23_ZJ" 465 469)' (want 'PPPPP')"

# --- V7646-AC3: every id on a line inside an entry is asked, not the first alone. ---
# g23_ids <plan> — an entry, then a line in it that names the entry's id first and another after it:
# CIAC-471 and 472, the entry has no marker; 473 and 474, it has one; 475 and 476, the word is in small
# letters, and so in 477 and 478, where the entry has none; 479 to 481, two other ids, the second in
# emphasis. CIAC-482, the other id, 483, stands in a code span. CIAC-484 is the control: the line
# names the entry's own id again, and no other.
g23_ids() {
  local good="*Method:* $G23_CALPHA expect 3." none="a line."
  { g23_head
    printf -- '- [ ] **CIAC-471 %s:** %s\n  Unlike CIAC-471, **CIAC-472 %s:** a line. %s\n' "$G23_SP" "$none" "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-473 %s:** %s\n  Unlike CIAC-473, **CIAC-474 %s:** a line. *Method:* read by hand.\n' "$G23_SP" "$good" "$G23_SP"
    printf -- '- [ ] **CIAC-475 %s:** %s\n  Unlike CIAC-475, **CIAC-476 %s:** a line. method: read by hand.\n' "$G23_SP" "$good" "$G23_SP"
    printf -- '- [ ] **CIAC-477 %s:** %s\n  Unlike CIAC-477, **CIAC-478 %s:** a line. method: %s expect 0.\n' "$G23_SP" "$none" "$G23_SP" "$G23_CALPHA"
    printf -- '- [ ] **CIAC-479 %s:** %s\n  Unlike CIAC-479 and CIAC-480, **CIAC-481 %s:** a line. %s\n' "$G23_SP" "$none" "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-482 %s:** an entry.\n  CIAC-482 is not `CIAC-483`. %s\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-484 %s:** a good entry.\n  CIAC-484 is read here. %s\n' "$G23_SP" "$good"
  } > "$1"
}
g23_ids "$MUTD23/ids.md"; g23_cut "$VERIFY" "$MUTD23/ids.md"; G23_IJ="$VRP_JSON"
[ "$(g23_row "$G23_IJ" 471 481)" = SUPUPUSUS.U ] \
  && ok "V7646-AC3 every id on a line — a line that names the entry's own id and then another takes the marker beside it, with or without a marker in the entry and with the word in small letters: the entry never PASSes on it, and the ERROR has the other id, the one in emphasis where there are two" \
  || bad "V7646-AC3 every id on a line — CIAC-471 to CIAC-481 read '$(g23_row "$G23_IJ" 471 481)' (want 'SUPUPUSUS.U')"
[ "$(g23_row "$G23_IJ" 482 483)" = SU ] \
  && ok "V7646-AC3 every id on a line — another id in a code span takes the marker beside it as one in plain text does: the entry never PASSes on it, and the ERROR has the other id" \
  || bad "V7646-AC3 every id on a line — CIAC-482 and CIAC-483 read '$(g23_row "$G23_IJ" 482 483)' (want 'SU')"
[ "$(g23_row "$G23_IJ" 484 484)" = P ] \
  && ok "V7646-AC3 every id on a line CONTROL — a line that names the entry's own id again takes nothing from the entry" \
  || bad "V7646-AC3 every id on a line CONTROL — CIAC-484 reads '$(g23_row "$G23_IJ" 484 484)' (want 'P')"

# --- V7646-AC3: ten rules whose loss drops an ERROR, or gives a PASS where none is due. ---
# A note stands between the first four, since the text a line opens runs on over a fenced block.
# g23_ten <plan> — CIAC-486 and 487, the word written "_method:" and "methods:"; 488, a marker above
# the id in one fenced block; 489, an id in backticks in one; 490 and 491, two ids in a heading with a
# bracket inside a bracket; 492, a sign after the number that opens no entry; 493 and 494, a criterion
# quoted inside an entry; 495, an entry above a line that names CIAC-495a; 496, an entry that names its
# own id again, above a quoted marker.
g23_ten() {
  local good="*Method:* $G23_CALPHA expect 3." fail="$G23_CALPHA expect 0."
  { g23_head
    printf '\nNew CIAC-486 %s: a line. _method: %s\n\nNew CIAC-487 %s: a line. methods: %s\n' "$G23_SP" "$fail" "$G23_SP" "$fail"
    printf '\nA note.\n\n```\n*Method:* %s\nNew CIAC-488: the line this grades.\n```\n\nA note.\n\n```\nNew `CIAC-489`: a line. *Method:* %s\n```\n\nA note.\n\n' "$fail" "$fail"
    printf -- '- [ ] **CIAC-490 (a (nested) note) and CIAC-491 %s:** a good entry. %s\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-492! A line:** not an entry. %s\n' "$good"
    printf -- '- [ ] **CIAC-493 %s:** a good entry. %s\n  > New: **CIAC-494 %s:** a line. *Method:* %s expect 0.\n' "$G23_SP" "$good" "$G23_SP" "$G23_COMEGA"
    printf -- '- [ ] **CIAC-495 %s:** a line.\n  CIAC-495a: its other half. %s\n' "$G23_SP" "$good"
    printf -- '- [ ] **CIAC-496 %s:** a good entry. %s\n  CIAC-496 also names %s.\n  > *Method:* read by hand.\n' "$G23_SP" "$good" "$G23_COMEGA"
  } > "$1"
}
g23_ten "$MUTD23/ten.md"; g23_cut "$VERIFY" "$MUTD23/ten.md"; G23_XJ="$VRP_JSON"
[ "$(g23_row "$G23_XJ" 486 492)" = UUUUPUU ] \
  && ok "V7646-AC3 ten rules, the ERROR — six lines nothing reads are each an ERROR: beside '_method:' and 'methods:', below a marker in one fenced block, quoted in backticks in a fence, behind a bracket in a bracket, and with a sign after the number that opens no entry" \
  || bad "V7646-AC3 ten rules, the ERROR — CIAC-486 to CIAC-492 read '$(g23_row "$G23_XJ" 486 492)' (want 'UUUUPUU')"
[ "$(g23_row "$G23_XJ" 493 496)" = NUSN ] && [ -n "$(g23_all "$G23_XJ" CIAC-495a)" ] \
  && ok "V7646-AC3 ten rules, no PASS — an entry names the command of a criterion quoted inside it, takes no method from a line that names its id with a letter, and names the command beside its own id above a quoted marker" \
  || bad "V7646-AC3 ten rules, no PASS — CIAC-493 to CIAC-496 read '$(g23_row "$G23_XJ" 493 496)' (want 'NUSN'), CIAC-495a '$(g23_all "$G23_XJ" CIAC-495a)'"

# --- V7646-S1: a method on or behind a list item further left is not the entry's. ---
g23_cut "$VERIFY" "$MUTD23/left.md"; G23_VJ="$VRP_JSON"
[ "$(g23_row "$G23_VJ" 561 568)" = EEPPPPEE ] && [ "$(g23_all "$G23_VJ" CIAC-568)" = "$(g23_why method-marker-absent)" ] && [ "$(g23_all "$G23_VJ" CIAC-561)" = "$(g23_why method-marker-absent)" ] \
  && [ "$(g23_all "$G23_VJ" CIAC-562)" = "$(g23_why method-marker-absent)" ] && [ "$(g23_all "$G23_VJ" CIAC-567)" = "$(g23_why method-marker-ambiguous)" ] \
  && ok "V7646-S1 a list item further left — an entry in bold with no method, indented in a list item, is an ERROR and never PASSes on the method of the next item; one with its method in a list under it, or ahead of the next item, is graded, and one with a second marker in the next item is still two markers" \
  || bad "V7646-S1 a list item further left — CIAC-561 to CIAC-568 read '$(g23_row "$G23_VJ" 561 568)' (want 'EEPPPPEE'), CIAC-561 '$(g23_all "$G23_VJ" CIAC-561)', CIAC-567 '$(g23_all "$G23_VJ" CIAC-567)'"
# --- V7646-S1: a method belongs to what it stands behind, and an entry never PASSes on another's. ---
g23_cut "$VERIFY" "$MUTD23/behind.md"; G23_HJ="$VRP_JSON"
g23_cut "$VERIFY" "$MUTD23/own.md"; G23_OJ="$VRP_JSON"
[ "$(grep -c -F '**CIAC-' "$MUTD23/behind.md")/$(grep -c -F "expect 3." "$MUTD23/behind.md")/$(grep -c -E '\*\*CIAC-[0-9]+ ' "$MUTD23/own.md")/$(grep -c -F "expect 3." "$MUTD23/own.md")" = 25/25/16/16 ] && [ "$(grep -c '"id":"CIAC-' <<<"$G23_HJ" || true)" = 25 ] \
  && ok "V7646-S1 behind SENSITIVITY — 25 entries that hold one good method each, behind something else, give 25 records, and 16 stand beside them with a method of their own" \
  || bad "V7646-S1 behind SENSITIVITY — the two plans do not hold 25 and 16 entries with a method each, or $(grep -c '"id":"CIAC-' <<<"$G23_HJ" || true) of 25 have a record"
[ "$(g23_row "$G23_OJ" 601 616)" = PPPPPPPPPPPPPPPP ] \
  && ok "V7646-S1 the entry's own method — first in an item of its list, behind a sentence that names another id, under a heading nested in it, and below a quoted or fenced criterion, the entry is graded" \
  || bad "V7646-S1 the entry's own method — CIAC-601 to CIAC-616 read '$(g23_row "$G23_OJ" 601 616)' (want 16 times 'P')"
# g23_absent <what> <first> <last> — every entry of the range reads the one ERROR, by its reason.
g23_absent() {
  local n bad=""
  for ((n = $2; n <= $3; n++)); do [ "$(g23_all "$G23_HJ" "CIAC-$n")" = "$(g23_why method-marker-absent)" ] || bad="$bad CIAC-$n reads '$(g23_all "$G23_HJ" "CIAC-$n")';"; done
  if [ -z "$bad" ]; then ok "V7646-S1 $1"; else bad "V7646-S1 $1 —$bad want method-marker-absent"; fi
}
g23_absent "behind a list item — in it, nested in it, on the line below it or in the item beside one with an id, at the margin or further in: the method is not the entry's, and the entry is an ERROR" 571 578
g23_absent "behind another criterion — its id opens a line in bold, in italics, plain with a colon, or in a heading nested in the entry: the method is that criterion's, and the entry is an ERROR" 579 586
[ "$(g23_row "$G23_HJ" 587 590)" = SSSS ] \
  && ok "V7646-S1 under the next heading — one a few spaces in ends an entry as one at the margin does, unless it stands in the entry's list item: the entry has no method and is a SKIP" \
  || bad "V7646-S1 under the next heading — CIAC-587 to CIAC-590 read '$(g23_row "$G23_HJ" 587 590)' (want 'SSSS')"
g23_absent "refused on purpose — words ahead of the marker in its item, a wrapped line that starts like a list number, a paragraph below a list, and a label spelled like an id: each is an ERROR, never a silence" 591 594
[ "$(g23_row "$G23_HJ" 595 595)" = U ] \
  && ok "V7646-S1 the report — a line that opens no entry is reported with the method below a heading a space in: no rule here cuts the report short" \
  || bad "V7646-S1 the report — CIAC-595 reads '$(g23_row "$G23_HJ" 595 595)' (want 'U')"
g23_cut_lint "$VERIFY" "$MUTD23/behind.md"; G23_HL="$LINT_OUT"; g23_cut_lint "$VERIFY" "$MUTD23/own.md"; G23_OL="$LINT_OUT"
[ "$(grep -c -E '^CIAC-LINT.*FLAG.method-marker-absent' <<<"$G23_HL" || true)" = 24 ] && [ "$(lint_sum "$G23_HL")" = "declared=25 parsed=25 clean=0 declared-deferral=0 flagged=25" ] && [ "$(lint_sum "$G23_OL")" = "declared=16 parsed=16 clean=16 declared-deferral=0 flagged=0" ] \
  && ok "V7646-S1 LINT — the lint flags each of the 25 and reads the 16 clean" \
  || bad "V7646-S1 LINT — behind '$(lint_sum "$G23_HL")', $(grep -c -E '^CIAC-LINT.*FLAG.method-marker-absent' <<<"$G23_HL" || true) of 24 by the reason; own '$(lint_sum "$G23_OL")'"
# --- V7646-S1: a clause ends where another criterion starts, and emphasis ahead of a marker is no word. ---
g23_cut "$VERIFY" "$MUTD23/clause.md"; G23_CJ="$VRP_JSON"
[ "$(g23_row "$G23_CJ" 631 638)" = SSSPFSPP ] && [ "$(g23_all "$G23_CJ" CIAC-634)" = "PASS/co-occurrence count=3 (== 3)" ] \
  && ok "V7646-S1 the clause ends at another criterion — a method with no command is a SKIP and takes none from the line below it; the entry's own command is graded, and the other one is not named as its own; a clause over two lines, or with an id as a word, is read whole" \
  || bad "V7646-S1 the clause ends at another criterion — CIAC-631 to CIAC-638 read '$(g23_row "$G23_CJ" 631 638)' (want 'SSSPFSPP'), CIAC-634 '$(g23_all "$G23_CJ" CIAC-634)'"
[ "$(g23_row "$G23_CJ" 639 644)" = PPPPPE ] && [ "$(g23_all "$G23_CJ" CIAC-644)" = "$(g23_why method-marker-absent)" ] \
  && ok "V7646-S1 emphasis opens an item — a marker in bold with a dash or a bracket, or in underscores, is first in its item as one with a star or a colon is, and one behind words is not" \
  || bad "V7646-S1 emphasis opens an item — CIAC-639 to CIAC-644 read '$(g23_row "$G23_CJ" 639 644)' (want 'PPPPPE'), CIAC-644 '$(g23_all "$G23_CJ" CIAC-644)'"
g23_cut_lint "$VERIFY" "$MUTD23/clause.md"
[ "$(lint_sum "$LINT_OUT")" = "declared=14 parsed=14 clean=9 declared-deferral=0 flagged=5" ] && [ "$(grep -E '^CIAC-LINT.*FLAG.no-runnable-command' <<<"$LINT_OUT" | grep -o -E 'CIAC-[0-9]+' | tr '\n' ' ' || true)" = "CIAC-631 CIAC-632 CIAC-633 CIAC-636 " ] \
  && ok "V7646-S1 the clause LINT — the lint flags each of the four that no longer has a command" \
  || bad "V7646-S1 the clause LINT — '$(lint_sum "$LINT_OUT")', no-runnable-command on '$(grep -E '^CIAC-LINT.*FLAG.no-runnable-command' <<<"$LINT_OUT" | grep -o -E 'CIAC-[0-9]+' | tr '\n' ' ' || true)' (want 631, 632, 633 and 636)"
# --- V7646-AC3: a marker half in code is one in code, and a quoted line answers for its own id. ---
g23_cut "$VERIFY" "$MUTD23/halves.md"
[ "$(g23_row "$VRP_JSON" 621 628)" = UBBBBBSU ] \
  && ok "V7646-AC3 half in code — a line with its label left open in backticks is reported; a marker with only its start or its end in code, or with a letter against its backtick, makes the entry an ERROR; an entry with no marker is a SKIP beside a quoted line that names another id, which has its own ERROR" \
  || bad "V7646-AC3 half in code — CIAC-621 to CIAC-628 read '$(g23_row "$VRP_JSON" 621 628)' (want 'UBBBBBSU')"
# --- V7646-AC3: a plan with Windows line ends reads as it does with Unix ones. ---
# g23_recs <json> — the per-issue and cross-issue records, as they are emitted.
g23_recs() { grep -E '"id":"(CI)?AC-' <<<"$1" || true; }
G23_BAD=""; G23_N=0
for g23f in "$REPO_ROOT/$FIX_MARK" "$REPO_ROOT/release/tools/tests/fixtures/verify-plan-expected-count.md" "$MUTD23/inner.md" "$MUTD23/ids.md" "$MUTD23/lazy.md" "$MUTD23/bare.md"; do
  g23c="$MUTD23/crlf-${g23f##*/}"; awk '{ printf "%s\r\n", $0 }' "$g23f" > "$g23c"
  g23_cut "$VERIFY" "$g23f"; g23w="$(g23_recs "$VRP_JSON")"; g23_cut "$VERIFY" "$g23c"
  [ -n "$g23w" ] && [ "$(g23_recs "$VRP_JSON")" = "$g23w" ] && [ "$(grep -c $'\r$' "$g23c")" = "$(wc -l < "$g23f" | tr -d ' ')" ] || G23_BAD="$G23_BAD ${g23f##*/}"
  G23_N=$((G23_N + $(grep -c . <<<"$g23w")))
done
[ -z "$G23_BAD" ] && [ "$G23_N" -gt 150 ] \
  && ok "V7646-AC3 Windows line ends — six plans saved with CR LF give the records they give with LF, per-issue rows and criteria alike ($G23_N records)" \
  || bad "V7646-AC3 Windows line ends — over $G23_N records, these plans read differently with CR LF:$G23_BAD"

# --- V7646-AC3: a byte that is not UTF-8 below the criteria loses none of them. ---
# In a UTF-8 locale an awk may stop at a line with such a byte. The runner's own locale can be another, so the
# arm looks for one, and says so by name where there is none. g23_u8 — the first UTF-8 locale of this machine.
g23_u8() { locale -a 2>/dev/null | awk 'tolower($0) ~ /utf-?8$/ && !n++ { print }' || true; }
G23_U8="$(g23_u8)"
# g23_byte <tool> <plan> — the records of a plan in that locale, or in the runner's own where there is none.
g23_byte() { set +e; if [ -n "$G23_U8" ]; then VRP_JSON="$(LC_ALL="$G23_U8" "$1" --format=json --root "$REPO_ROOT" "$2" 2>/dev/null)"; else VRP_JSON="$("$1" --format=json --root "$REPO_ROOT" "$2" 2>/dev/null)"; fi; set -e; }
{ cat "$MUTD23/own.md"; printf '\n## Notes\n\na byte \351 that is not UTF-8\n'; } > "$MUTD23/byte.md"
awk '{ printf "%s\r\n", $0 }' "$MUTD23/own.md" > "$MUTD23/byte-crlf.md"; printf '\r\n## Notes\r\n\r\na byte \351 that is not UTF-8\r\n' >> "$MUTD23/byte-crlf.md"
g23_byte "$VERIFY" "$MUTD23/byte.md"; G23_BR="$(g23_recs "$VRP_JSON")"
g23_byte "$VERIFY" "$MUTD23/byte-crlf.md"; G23_BW="$(g23_recs "$VRP_JSON")"
if [ "$G23_BR" = "$(g23_recs "$G23_OJ")" ] && [ "$G23_BW" = "$G23_BR" ] && [ "$(grep -c '"id":"CIAC-' <<<"$G23_BR" || true)" = 16 ]; then
  if [ -n "$G23_U8" ]; then ok "V7646-AC3 a byte that is not UTF-8 — in the notes below the criteria, with LF and with CR LF, it takes none of the 16 records away in $G23_U8"
  else ok "V7646-AC3 a byte that is not UTF-8 — NOT GRADED in a UTF-8 locale, this machine has none; in the runner's own locale the 16 records stand"; fi
else bad "V7646-AC3 a byte that is not UTF-8 — of 16 records $(grep -c '"id":"CIAC-' <<<"$G23_BR" || true) stand with LF and $(grep -c '"id":"CIAC-' <<<"$G23_BW" || true) with CR LF (locale '${G23_U8:-none}')"; fi

# --- The lint reads each entry as the grader does. ---
G23_BAD=""; G23_N=0
G23_LWANT='1=CLEAN -|2=CLEAN -|3=CLEAN -|4=CLEAN -|5=CLEAN -|6=FLAG fence-in-clause|7=FLAG unclosed-span|8=FLAG method-clause-empty|9=FLAG command-after-clause|10=FLAG command-after-clause|11=FLAG command-after-clause|12=CLEAN -|13a=CLEAN -|13b=CLEAN -|14=CLEAN -|15=CLEAN -|16=CLEAN -|17=CLEAN -|18=CLEAN -|19=FLAG method-marker-absent|20=FLAG method-marker-ambiguous|21=CLEAN -|22=CLEAN -|23=FLAG method-marker-absent|24=FLAG method-marker-absent|25=FLAG unbackticked-command|26=CLEAN - & CLEAN -|27=FLAG unbackticked-command|28=FLAG no-method|29=FLAG ciac-unparsed|30=FLAG ciac-unparsed|31=FLAG ciac-unparsed|32=CLEAN -|33=FLAG no-runnable-command|34=FLAG method-clause-empty|35=CLEAN -|36=CLEAN -|37=CLEAN -|38=CLEAN -|40a=CLEAN -|40b=CLEAN -|41=CLEAN -|42=CLEAN -|43=CLEAN - & FLAG ciac-unparsed|44=CLEAN -|45=FLAG ciac-unparsed|50=CLEAN - & FLAG ciac-unparsed & FLAG ciac-unparsed & FLAG ciac-unparsed & FLAG ciac-unparsed & FLAG ciac-unparsed & FLAG ciac-unparsed|51=FLAG ciac-unparsed|52=FLAG ciac-unparsed|53=FLAG ciac-unparsed|54=FLAG ciac-unparsed|55=CLEAN - & FLAG ciac-unparsed & FLAG ciac-unparsed|56=CLEAN -|57=FLAG ciac-unparsed|58=FLAG ciac-unparsed|60=CLEAN -|61=FLAG ciac-unparsed|62=CLEAN - & CLEAN -|63=CLEAN -|64=FLAG ciac-unparsed|65=FLAG ciac-unparsed|66=FLAG command-after-clause|67=CLEAN -|68=CLEAN -|69=FLAG method-marker-absent|70=CLEAN -|71=FLAG ciac-unparsed|72=CLEAN -|73=FLAG command-after-clause|74=CLEAN - & CLEAN -|75=CLEAN -|76=FLAG ciac-unparsed|77=CLEAN -|78=FLAG ciac-unparsed|80=FLAG ciac-unparsed|82=CLEAN -|83=CLEAN -|84=FLAG method-columns-ambiguous|85=FLAG method-marker-absent|86=FLAG method-marker-absent|87=FLAG ciac-unparsed|96=FLAG ciac-unparsed|90=CLEAN -|92=CLEAN -|89=CLEAN - & FLAG ciac-unparsed & FLAG ciac-unparsed|91=FLAG ciac-unparsed|93=CLEAN -|95=FLAG method-marker-absent'
while IFS= read -r g23w; do
  G23_N=$((G23_N + 1))
  [ "$(g23_lint "$L23" "CIAC-${g23w%%=*}")" = "${g23w#*=}" ] || G23_BAD="$G23_BAD CIAC-${g23w%%=*}=[$(g23_lint "$L23" "CIAC-${g23w%%=*}")] want [${g23w#*=}];"
done <<< "$(tr '|' '\n' <<<"$G23_LWANT")"
[ -z "$G23_BAD" ] && [ "$G23_N" -eq 88 ] && [ "$LRC23" -eq 3 ] && [ "$(lint_sum "$L23")" = "declared=88 parsed=102 clean=49 declared-deferral=0 flagged=53" ] \
  && ok "V7646 LINT — the authoring lint names each unreadable entry by the reason the grader gives, flags a command after the clause, and reads the other entries clean: 53 flags over 102 records of 88 ids" \
  || bad "V7646 LINT — $G23_N ids read, rc $LRC23, summary '$(lint_sum "$L23")', mismatches:${G23_BAD:- none}"
[ "$(g23_lint "$L23" CIAC-25)" = "$(g23_lint "$L23" CIAC-27)" ] && [ "$(g13_verdict "$J23" CIAC-25)" = ERROR ] && [ "$(g13_verdict "$J23" CIAC-27)" = ERROR ] \
  && ok "V7646-AC5 LINT — the same unbackticked words are flagged in a table row as in a list item, and the grader, which runs them, reads ERROR for both" \
  || bad "V7646-AC5 LINT — CIAC-25 '$(g23_lint "$L23" CIAC-25)' $(g13_verdict "$J23" CIAC-25), CIAC-27 '$(g23_lint "$L23" CIAC-27)' $(g13_verdict "$J23" CIAC-27)"

# --- V7646-AC4: recorded plans whose readings move, each because the old one read less than the criterion. ---
# One row per plan: the plan, then each id with the opening of its new reading ("none" = no
# record). Each reason holds whatever the tree now contains, so the replay cannot rot with it.
g23_plan() {
  local plan="$1" want got id bad=""; shift
  vrp_run "$VERIFY" "release/releases/plans/$plan"
  for want in "$@"; do
    id="${want%%=*}"; want="${want#*=}"; got="$(g23_all "$VRP_JSON" "$id")"
    case "${got:-none}" in "$want"*) : ;; *) bad="$bad $id reads '${got:-none}' (want '$want…');" ;; esac
  done
  if [ -z "$bad" ] && grep -q '"verdict":"' <<<"$VRP_JSON"; then ok "V7646-AC4 replay — $plan: $# recorded criteria read as the design lists them"; else bad "V7646-AC4 replay — $plan:${bad:- no records}"; fi
}
g23_plan v3.89-template-system-governance-wave-1_RELEASE_PLAN.md 'CIAC-1=ERROR/criterion-unreadable:method-marker-absent' 'CIAC-2=ERROR/criterion-unreadable:method-marker-absent'
g23_plan v3.91_RELEASE_PLAN.md 'CIAC-1=SKIP/no-method-marker' 'CIAC-2=SKIP/no-method-marker' 'CIAC-3=SKIP/no-method-marker'
g23_plan v3/v3.99_RELEASE_PLAN.md 'CIAC-3=ERROR/criterion-unreadable:fence-in-clause'
g23_plan v4/v4.37_RELEASE_PLAN.md 'CIAC-3=none' 'CIAC-3a=SKIP/documented-decision-method' 'CIAC-3b=SKIP/documented-decision-method'
g23_plan v4/v4.42_RELEASE_PLAN.md 'CIAC-5=ERROR/criterion-unreadable:method-marker-ambiguous'
[ "$VRP_RC" -eq 3 ] \
  && ok "V7646-AC4 replay — v4.42 is a plan whose run now fails: its fifth criterion carries two markers, and the old run passed it by as a method with no command" \
  || bad "V7646-AC4 replay — v4.42 exits $VRP_RC (want 3)"

# --- Seeded failures: one rule removed at a time, over the entries of the fixture it bears on. ---
# g23_only <plan> <id>... — the fixture in <plan>, cut down to the ids named. An entry is read with
# what follows it, so the cut is by block, not by line: a block starts at a line at the margin that
# names an id, or at a fenced block, and runs to the next one; it stays when any id on that line, or
# in that fence, is named. Blank lines, table headers, level-2 headings, a fence that names no id
# and everything ahead of the first block always stay.
g23_only() {
  local plan="$1"; shift
  awk -v keep=" $* " '
    function named(l,   id, r, any) {
      any = 0
      while (match(l, /CIAC-[0-9]+/)) {
        id = substr(l, RSTART, RLENGTH); r = l = substr(l, RSTART + RLENGTH); any = 1
        if (r ~ /^[a-z]([^A-Za-z0-9]|$)/) id = id substr(r, 1, 1)
        if (index(keep, " " id " ")) return 2
      }
      return any
    }
    BEGIN { on = 1 }
    fence { B[++n] = $0; k = named($0); if (k > got) got = k
            if (index($0, run) == 1) { fence = 0; if (got != 1) for (i = 1; i <= n; i++) print B[i] }; next }
    /^(```|~~~)/ { fence = 1; run = $0; sub(/[^`~].*$/, "", run); n = 0; got = 0; B[++n] = $0; on = 0; next }
    /^$/ { print; next }
    /^## / || (/^[|]/ && !named($0)) { print; on = /^## /; next }
    /^[^ ]/ && (k = named($0)) { on = (k == 2) }
    on { print }' "$REPO_ROOT/$FIX_MARK" > "$plan"
}
# g23_kill <label> <stem> <sites> <ids> <want> <stands> <what> <sed-expr>... — both tools grade the
# fixture cut down to <ids> and <stands>. On the shipped tool each id reads as it does in the whole
# fixture; on the mutant every id in <ids> reads exactly <want>, or its own line of a <want> of
# several lines, and <stands>, the entries the rule does not touch, read as they do green.
g23_kill() {
  local label="V7646-$1" stem="g23-$2" sites="$3" ids="$4" want="$5" stands="$6" what="$7" id got bad=""
  shift 7
  m23 "$label" "$stem" "$sites" "$@"
  [ "$MUT_TOOK" = 1 ] || return 0
  g23_only "$MUTD23/$stem.md" $ids $stands
  g23_cut "$VERIFY" "$MUTD23/$stem.md"
  for id in $ids $stands; do got="$(g23_all "$VRP_JSON" "$id")"; [ "$got" = "$(g23_all "$J23" "$id")" ] || bad="$bad $id reads '$got' in the cut-down plan and '$(g23_all "$J23" "$id")' in the whole fixture;"; done
  g23_cut "$MUT_PATH" "$MUTD23/$stem.md"
  mutant_ran "$label" || return 0
  for id in $ids; do
    got="$(g23_all "$VRP_JSON" "$id")"; [ "$got" = "${want%%$'\n'*}" ] || bad="$bad $id reads '$got' (want '${want%%$'\n'*}');"
    want="${want#*$'\n'}"
  done
  for id in $stands; do got="$(g23_all "$VRP_JSON" "$id")"; [ "$got" = "$(g23_all "$J23" "$id")" ] || bad="$bad $id moved too: '$got';"; done
  if [ -z "$bad" ]; then ok "$label detected — $what"; else bad "$label SURVIVED —$bad"; fi
}
G23_LIMBS='UNRUNNABLE/partial-execution: limbs run 1 of 2: limb 1 grep PASS count=3 (== 3); limb 2 grep did not run (only the designated command runs) — a command that did not run is not a pass'
G23_UNP="$(g23_why ciac-unparsed)"; G23_AMB="$(g23_why method-marker-ambiguous)"
g23_kill "AC1 M1" m1-first-word 2 CIAC-1 'UNRUNNABLE/partial-execution: limbs run 1 of 2: limb 1 python3 did not run (outside the verb set); limb 2 grep PASS count=3 (== 3) — a command that did not run is not a pass' CIAC-3 \
  "anchored on the first 'method' word again, the entry is graded on the text ahead of its marker" 's/^      K1 = .*$/      K1 = "method[*:]*"/' 's/if \(nm > 1\) \{ rec/if (nm > 99) { rec/'
g23_kill "AC2 M2" m2-own-line-only 1 "CIAC-2 CIAC-4 CIAC-5" "$G23_NAMES" CIAC-3 \
  "read on the entry's own line alone, a marker on a later line is not found" 's/i <= n; i\+\+\) if \(OW\[i\]\) markers/i <= 1; i++) if (OW[i]) markers/'
g23_kill "AC2 M3" m3-no-continuation 1 CIAC-3 "$(g23_why method-clause-empty)" CIAC-2 \
  "with the clause ended at its marker's line, the lines that carry the command are lost" 's/^(        )(joined = 1; gi = index)/\1break; \2/'
g23_kill "AC2 M4" m4-fence-ends-clause 1 CIAC-6 "$G23_DD; after its method clause ended the entry also names $G23_CALPHA, which did not run" CIAC-3 \
  "with a fence read as the end of the clause, the entry is a SKIP and its command never graded" 's/if \(FN\[k\]\) \{ unb = "fence-in-clause"; break \}/if (FN[k]) break/'
g23_kill "AC2 M5" m5-open-span 1 CIAC-7 "$G23_DD" CIAC-3 \
  "with the open span not counted, the entry is a SKIP that reads as a documented decision" 's/ && joined && CS_LEFT\) unb/ \&\& 0) unb/'
g23_kill "AC2 M6" m6-empty-clause 1 "CIAC-8 CIAC-34" "$G23_DD" CIAC-6 \
  "with an empty clause accepted, a marker with nothing after it reads as a documented decision" 's/if \(unb == "" && method == ""\) unb/if (0) unb/'
g23_kill "AC2 M7" m7-leftover-unnamed 1 "CIAC-9 CIAC-10 CIAC-11" "$G23_P3" CIAC-23 \
  "with the commands after the clause not named, the three entries PASS beside a command that never ran" 's/if \[ -n "\$left" \]; then verdict_observed="\$\(leftover_outcome/if false; then verdict_observed="$(leftover_outcome/'
g23_kill "AC2 M8" m8-clause-runs-on 1 "CIAC-9 CIAC-10 CIAC-11" "$G23_LIMBS" CIAC-3 \
  "with no blank line, list item or quoted line ending the clause, the later command is read as a second limb of the method" 's/if \(L\[k\] == "" \|\| L\[k\] ~ LI \|\| !OW\[k\]\) break$/if (0) break/'
g23_kill "AC2 M9" m9-graded-mark 1 CIAC-12 "$G23_LIMBS" CIAC-3 \
  "with the graded mark not ending the clause, the control command after it is read as part of the method" 's/gi = index\(substr\(M\[mi\], mcol\), "\*Graded"\)/gi = 0/'
g23_kill "AC2 M10" m10-sibling-item 1 CIAC-14 "$G23_LEFT" CIAC-9 \
  "with a list item beside the entry read into it, that item's command is named against the entry" 's/^        if \(!gap && cur_bul && ind <= cur_ind && line ~ LI\) part = 0$//'
g23_kill "AC2 M11" m11-heading 1 CIAC-35 "$G23_LIMBS" CIAC-32 \
  "with a heading read into the entry above it, the command under the heading joins the method" 's/^        if \(line ~ \(\(id == ""\) \? .*\) part = 0$//'
g23_kill "AC2 M12" m12-table-row 1 CIAC-36 "${G23_LEFT/"$G23_COMEGA"/$G23_CALPHA}" "CIAC-35 CIAC-29" \
  "with a table row read into the entry above it, the command in the row is named against the entry" 's/^        if \(line ~ .*\\\|\/ && \(!cur_bul \|\| ind <= cur_ind\)\) part = 0$//'
g23_kill "AC2 M13" m13-paragraph 1 CIAC-24 "$G23_P3" CIAC-5 \
  "with a paragraph after a blank line read into the entry above it, that paragraph's marker grades an entry that has none" 's/^        if \(gap && \(!cur_bul \|\| ind <= cur_ind\)\) part = 0$//'
g23_kill "AC3 M14" m14-bold-only 1 CIAC-14 "$(g23_ref "- [ ] CIAC-14 $G23_SP: a list item whose id is not bold. *Method:* \`grep -c -E ...")" CIAC-15 \
  "with emphasis required, the unbolded list item is refused" 's/\(!OP_BUL && !bold\)/!bold/'
g23_kill "AC3 M15" m15-prose-opens 1 CIAC-2 "ERROR/criterion-unreadable:method-marker-absent (this criterion carries no Method marker, so no method is designated, and it names $G23_COMEGA, which did not run: nothing was graded) & $G23_F2" CIAC-14 \
  "with neither a list mark nor emphasis required, the prose line that opens on an id is a second record" 's/ \|\| \(!OP_BUL && !bold\)//'
g23_kill "AC3 M16" m16-letter-dropped 1 "CIAC-13a CIAC-13b" "$(g23_ref "- [ ] **CIAC-13a $G23_SP:** the first of two lettered ids. *Method:* \`grep -c ...")"$'\n'"$(g23_ref "- [ ] **CIAC-13b $G23_SP:** the second of two lettered ids. *Method:* \`grep -c ...")" CIAC-14 \
  "with the letter not read as part of the id, both lettered entries are refused" 's/match\(s, \/\^CIAC-\[0-9\]\+\[a-z\]\?\/\)/match(s, \/^CIAC-[0-9]+\/)/'
g23_kill "AC3 M17" m17-ordered-item 1 CIAC-15 "$(g23_ref "3. **CIAC-15 $G23_SP:** an ordered list item. *Method:* \`grep -c -E ...")" CIAC-14 \
  "with only bullets read as list marks, the ordered item is refused" 's/^      LI = .*$/      LI = "^[ \\t]*[-*+][ \\t]"/'
g23_kill "AC3 M18" m18-bold-head 1 CIAC-16 "$(g23_ref "**CIAC-16 covers both files:** a bold head that closes on a colon. *Method:* \`grep -c -E ...")" CIAC-1 \
  "with every id followed by a word read as prose, the bold head is refused" 's/ && !\(bold == 2 && r ~ .*\)\) return ""$/) return ""/'
g23_kill "AC3 M19" m19-bold-sentence 1 CIAC-1 "$G23_NOMARK & $G23_P3" CIAC-16 \
  "with an id followed by a word read as an entry, the bold sentence is a second record" 's/^      if \(r ~ \/\^ \[a-z\]\/ .*return ""$//'
g23_kill "AC3 M20" m20-undeclared 1 "CIAC-29 CIAC-30 CIAC-31" "" CIAC-14 \
  "with no record given to a declared id the parser did not read, three criteria leave no trace" 's/ : ;; \*\) printf .* "ciac-unparsed" ;; esac$/ : ;; *) : ;; esac/'
g23_kill "AC3 M21" m21-scan-skips-quotes 1 CIAC-30 "" CIAC-31 \
  "with quoted lines left out of the scan, the id declared on one leaves no trace" 's/^    \{ s = \$0; sub/    \/^>\/ { next } { s = $0; sub/'
g23_kill "AC3 M22" m22-scan-reads-sentences 1 CIAC-99 "$G23_UNP" CIAC-30 \
  "with an id read out of the middle of a sentence, prose declares a criterion" 's/ && substr\(s, 1, RSTART - 1\) !~ \/\[A-Za-z\]\/\)/)/'
g23_kill "AC3 M23" m23-any-fence-closes 1 "CIAC-32 CIAC-33 CIAC-34 CIAC-35" "$(g23_ref "- [ ] **CIAC-32 $G23_SP:** the first entry after that block. *Method:* \`grep -c ...")"$'\n'"$(g23_ref "- [ ] **CIAC-33 $G23_SP:** the second entry after that block; it names no ...")"$'\n'"$(g23_ref "- [ ] **CIAC-34 $G23_SP:** the third entry after that block. *Method:*")"$'\n'"$(g23_ref "- [ ] **CIAC-35 $G23_SP:** an entry that a heading ends. *Method:* \`grep -c -E ...")" CIAC-31 \
  "with a fence closed by either character, every entry after the block is a fenced line, and none is graded" 's/else if \(c == fch && k >= flen\) infence = 0/else infence = 0/'
g23_kill "S1 M24" m24-one-word-label 1 CIAC-17 "$G23_NAMES" CIAC-18 \
  "with no word allowed ahead of 'method' in a label, the qualified label designates nothing" 's/^(      K1 = "\[\*_\]\+)\(\[a-z\]\[a-z0-9-\]\*\[ \\t\]\+\)\?\(\[a-z\]\[a-z0-9-\]\*\[ \\t\]\+\)\?/\1/'
g23_kill "S1 M25" m25-mention-designates 1 CIAC-19 "$G23_P3" CIAC-23 \
  "with any words allowed after 'method', a label that only mentions one designates the command beside it" 's/^(      K1 = .*methods\?).*$/\1[^:]*:[*_]+"/'
g23_kill "S1 M26" m26-no-open-label 1 CIAC-37 "$G23_NAMES" CIAC-38 \
  "with the open label not read, the entry designates nothing" 's/^      K2 = .*$/      K2 = "@@@"/'
g23_kill "S1 M27" m27-no-plain-marker 1 CIAC-38 "$G23_NAMES" CIAC-37 \
  "with the plain marker not read, the entry designates nothing" 's/^      K3 = .*$/      K3 = "@@@"/'
g23_kill "S1 M28" m28-first-marker-wins 1 CIAC-20 "$G23_P3" CIAC-21 \
  "with the first of two markers chosen, the entry PASSes on one of its two methods" 's/if \(nm > 1\) \{ rec/if (nm > 99) { rec/'
g23_kill "S1 M29" m29-spans-unmasked 1 CIAC-21 "$G23_AMB" CIAC-22 \
  "with code spans not masked, the quoted marker is counted as a second one" 's/M\[n\] = K\[k\];/M[n] = l;/'
g23_kill "S1 M30" m30-quoted-marker 1 CIAC-22 "$G23_AMB" CIAC-21 \
  "with quoted lines read for markers, the note's marker is counted as a second one" 's/if \(OW\[i\]\) markers/if (OW[i] || L[i] ~ \/^[ \\t]*>\/) markers/'
g23_kill "S1 M31" m31-unmarked-command 1 "CIAC-19 CIAC-23" "$G23_NOMARK" CIAC-9 \
  "with an unmarked entry's command not named, the entry is a SKIP that says nothing of it" 's/if \[ -n "\$left" \]; then (verdict_observed="\$\(printf .*carries no Method marker)/if false; then \1/'
g23_kill "AC5 M32" m32-first-span-only 1 CIAC-26 "ERROR/count-without-comparator:grep (ran: count=3, but not graded — no comparator was read: the method states none in the comparator vocabulary; the exit status of a search says only whether it matched) & ERROR/count-without-comparator:grep (ran: count=0, but not graded — no comparator was read: the method states none in the comparator vocabulary; the exit status of a search says only whether it matched)" CIAC-1 \
  "with a table cell cut to its first code span, the comparator is lost, and neither row's count is graded" 's/^      rec\(id, issues, "integration", method, pred\)$/      if (match(method, \/`[^`]*`\/)) method = substr(method, RSTART + 1, RLENGTH - 2); rec(id, issues, "integration", method, pred)/'
g23_kill "AC5 M33" m33-one-row-an-id 1 CIAC-26 "FAIL/co-occurrence count=3 (wanted <= 2)" CIAC-27 \
  "with one row kept for an id, the second row leaves no trace" 's/^      rec\(id, issues, "integration", method, pred\)$/      if (!seen[id]++) rec(id, issues, "integration", method, pred)/'
g23_kill "AC5 M36" m36-row-letter-dropped 1 "CIAC-40a CIAC-40b" "$G23_UNP" CIAC-41 \
  "with the letter not read in a table row, both rows are named CIAC-40, and neither lettered id has a record of its own" 's/^(      r = substr\(rowline, RSTART \+ RLENGTH\);) if .*$/\1/'
if [ "$MUT_TOOK" = 1 ]; then
  g23_cut_lint "$MUT_PATH" "$MUTD23/g23-m36-row-letter-dropped.md"
  [ "$(g23_lint "$LINT_OUT" CIAC-40a)" = "FLAG ciac-unparsed" ] && [ "$(g23_lint "$LINT_OUT" CIAC-40b)" = "FLAG ciac-unparsed" ] && [ "$(g23_lint "$LINT_OUT" CIAC-41)" = "CLEAN -" ] \
    && ok "V7646-AC5 M36 detected by the lint — it flags both lettered ids as unparsed, and the row with no letter stays clean" \
    || bad "V7646-AC5 M36 SURVIVED the lint — CIAC-40a '$(g23_lint "$LINT_OUT" CIAC-40a)', CIAC-40b '$(g23_lint "$LINT_OUT" CIAC-40b)', CIAC-41 '$(g23_lint "$LINT_OUT" CIAC-41)'"
fi
g23_kill "AC5 M37" m37-row-letters-run-on 1 CIAC-42 "$G23_UNP" CIAC-41 \
  "with the character after the letter not read, a row whose letters run on takes a letter the scan does not declare" 's/^(      r = substr\(rowline, RSTART \+ RLENGTH\); if \(r ~ \/\^\[a-z\])\(\[\^A-Za-z0-9\]\|\$\)/\1/'
# M34 — the bracket no longer part of a label: the verdict stands and the emitted method shows it.
m23 "V7646-S1 M34" g23-m34-bracket-in-method 1 's/\(\[ \\t\]\*\\\\\(\[\^\)\]\*\\\\\)\)\?//'
if [ "$MUT_TOOK" = 1 ]; then
  g23_only "$MUTD23/m34.md" CIAC-18
  g23_cut "$MUT_PATH" "$MUTD23/m34.md"
  if mutant_ran "V7646-S1 M34"; then
    G23_M34="$(g20_fv "$VRP_JSON" "$G20_CIAC" CIAC-18 method)"
    case "$G23_M34" in "(amended):"*) ok "V7646-S1 M34 detected — with the bracket not read as part of the label, it stands at the head of the emitted method" ;;
      *) bad "V7646-S1 M34 SURVIVED — CIAC-18's method reads '$G23_M34'" ;; esac
  fi
fi
# M35 — a table row exempt from the lint's unbackticked rule again.
m23 "V7646-AC5 M35" g23-m35-table-exempt 1 's/^  if \[ -z "\$spans" \]; then _ciac_lint_say FLAG unbackticked-command/  if [ -z "$spans" ] \&\& [ "${entry#CIAC-}" != "$entry" ]; then _ciac_lint_say FLAG unbackticked-command/'
if [ "$MUT_TOOK" = 1 ]; then
  g23_only "$MUTD23/m35.md" CIAC-25 CIAC-27
  g23_cut_lint "$MUT_PATH" "$MUTD23/m35.md"
  [ "$(g23_lint "$LINT_OUT" CIAC-25)" = "FLAG unbackticked-command" ] && [ "$(g23_lint "$LINT_OUT" CIAC-27)" = "FLAG no-comparator:grep" ] \
    && ok "V7646-AC5 M35 detected — with a table row exempt, the row's words are read as a command and flagged for having no comparator, while the same words in a list item are flagged as unbackticked" \
    || bad "V7646-AC5 M35 SURVIVED — CIAC-25 '$(g23_lint "$LINT_OUT" CIAC-25)', CIAC-27 '$(g23_lint "$LINT_OUT" CIAC-27)'"
fi
# The rule that reports a line nothing reads, and the marks that keep a line from opening an entry.
g23_kill "AC3 M38" m38-refused-unreported 1 "CIAC-50 CIAC-51" "$G23_P3"$'\n' CIAC-14 \
  "with no record given to a line nothing reads, six criteria vanish behind the good entry for their id, and one behind the word ahead of it" 's/^        else if \(!E\[i\] && !R\[i\] && .*$//'
if [ "$MUT_TOOK" = 1 ]; then
  g23_cut "$MUT_PATH" "$MUTD23/sweep.md"; G23_T1="$(g23_tally "$VRP_JSON")"
  g23_cut "$MUT_PATH" "$MUTD23/sweep-known.md"; G23_T2="$(g23_tally "$VRP_JSON")"
  [ "$G23_T1" = "42/0/6" ] && [ "$G23_T2" = "0/48/3" ] \
    && ok "V7646-AC3 M38 detected by the conservation arm — 42 of the 48 new ids have no record, and with a good entry for each id only the 3 lines that open an entry are reported" \
    || bad "V7646-AC3 M38 SURVIVED the conservation arm — new ids $G23_T1 (want 42/0/6), known ids $G23_T2 (want 0/48/3)"
fi
g23_kill "AC3 M39" m39-refused-without-marker 1 CIAC-55 "$G23_P3 & $G23_R55N & $(g23_ref "- **CIAC-55 amended at review.** A note with no marker.") & $G23_R55Q" CIAC-54 \
  "with no marker asked for, a bold sentence about a criterion is reported as one" 's/ && unread\(i, 1, 1\)\) rec/) rec/'
g23_kill "AC3 M40" m40-id-at-the-head 1 CIAC-55 "$G23_P3 & $G23_R55Q" CIAC-54 \
  "with an id read only at the head of its line, a criterion with words ahead of it leaves no trace beside the good entry for its id" 's/^      while \(match\(m, \/CIAC-\[0-9\]\+\/\)\) \{$/      while (match(m, \/CIAC-[0-9]+\/) \&\& substr(bare(i), 1, index(bare(i), "CIAC-") - 1) !~ \/[A-Za-z]\/) {/'
g23_kill "AC3 M41" m41-one-id-a-heading 1 "CIAC-57 CIAC-61" "" "CIAC-56 CIAC-60" \
  "with only the first id of a heading or a cell read, the second leaves no trace" 's/^      while \(match\(t, \/CIAC-\[0-9\]\+\/\)\) .*$//'
g23_kill "AC3 M55" m55-head-ends-at-bracket 1 CIAC-76 "" "CIAC-75 CIAC-57 CIAC-77" \
  "with the heading ended at its first bracket, the id after it leaves no trace" 's/while \(match\(m, .*\) \{ m = blank/while (0) { m = blank/'
g23_kill "AC3 M42" m42-head-runs-on 1 CIAC-98 "$G23_UNP" CIAC-57 \
  "with the heading not ended at its bracket or colon, an id in the entry's text declares a criterion" 's/if \(match\(m, \/\[\(:\]\/\)\) t = /if (0) t = /'
g23_kill "AC3 M43" m43-comment-ends-section 1 CIAC-72 "" CIAC-14 \
  "with a comment line inside a fenced block read as a heading, the entry after the block leaves no trace" 's/ && i > fend\) \{$/) {/'
g23_kill "AC3 M44" m44-ticked-scan 1 CIAC-71 "" CIAC-70 \
  "with the box not set aside, the x of a ticked one hides the id from the scan" 's/^(    \{ s = \$0;) sub\(.*\)$/\1/'
g23_kill "AC3 M45" m45-ticked-entry 1 CIAC-70 "$(g23_ref "- [x] **CIAC-70 $G23_SP:** a ticked box. *Method:* \`grep -c -E 'MARK[-]ALPHA' ...")" CIAC-14 \
  "with only an empty box read, the ticked entry is refused" 's/sub\(\/\^\\\[\[ xX\]\\\]\[ \\t\]\+\/, "", s\)/sub(\/^\\[ \\][ \\t]+\/, "", s)/'
G23_R50="$G23_P3 & $G23_R50A & $G23_R50H & $G23_R50W & $G23_R50S & $G23_R50U & $G23_R50N"
g23_kill "AC3 M46" m46-id-runs-on 1 "CIAC-50 CIAC-58" "${G23_R50/"$G23_R50H"/$G23_F0}"$'\n'"$G23_P3" CIAC-14 \
  "with a slash or a hyphen allowed after the number, both headings open an entry under the first number" 's/^(      if \(r !~ \/\^\(\[ \\t\*_\(\),\.:;)\]/\1\\\/-]/'
g23_kill "AC3 M47" m47-possessive 1 CIAC-50 "${G23_R50/"$G23_R50S"/$G23_F0}" CIAC-14 \
  "with an apostrophe allowed after the number, 'CIAC-50's second limb' opens an entry" 's/^(      if \(r !~ \/\^\(\[ \\t\*_\(\),\.:;)\]/\1\\047]/'
g23_kill "AC3 M56" m56-dash-range 1 "CIAC-78 CIAC-80" "$G23_P3" CIAC-82 \
  "with an en or an em dash allowed after the number, a range PASSes on its first number and says nothing of the rest" 's/^(      if \(r !~ \/\^\(\[ \\t\*_\(\),\.:;\])/\1|–|—/'
g23_kill "AC3 M57" m57-any-id-in-an-entry 1 "CIAC-86 CIAC-87" "$G23_P3"$'\n' CIAC-14 \
  "with the id a line names not compared with the entry's, the entry PASSes on another criterion's method, and that criterion leaves no trace" 's/other = \(x != id\)/other = 0/'
g23_kill "AC3 M58" m58-fenced-marker 1 CIAC-85 "$G23_NOMARK" CIAC-24 \
  "with a marker in a fenced block not seen, the entry is a SKIP that says it has none" 's/^      if \(nm == 0 && hid && !nid\) .*$//'
g23_kill "AC3 M59" m59-ids-in-spans 1 "CIAC-88" "$G23_R96" CIAC-14 \
  "with an id in a code span not seen by the report, the line is reported under the id after it, and the id it opens with leaves no trace" 's/^      m = bare\(i\); first/      m = K[i]; first/'
g23_kill "AC3 M60" m60-shorter-fence 1 CIAC-90 "" CIAC-14 \
  "with any fence line of the same character closing the block in the section reader, the heading inside it ends the section" 's/if \(m >= k\) return/if (m >= 3) return/'
g23_kill "AC3 M61" m61-shorter-fence-entry 1 CIAC-90 "$(g23_ref "- [ ] **CIAC-90 $G23_SP:** the entry after that block. *Method:* \`grep -c -E ...")" CIAC-14 \
  "with the same allowed in the entry reader, the entry after the block is a fenced line, and is not graded" 's/else if \(c == fch && k >= flen\)/else if (c == fch)/'
g23_kill "AC3 M62" m62-tilde-fence 1 CIAC-92 "" CIAC-90 \
  "with a block of tildes not followed, the heading inside it ends the section" 's/^(        if \(i > fend && L\[i\] ~ \/\^\[ \\t\]\*)\(```\|~~~\)/\1```/'
g23_kill "AC3 M63" m63-small-letters-unread 1 "CIAC-89 CIAC-91" "$G23_P3"$'\n' "CIAC-93 CIAC-95" \
  "with the word in small letters not asked for, a second criterion under a graded id and one with a word ahead of its id leave no trace" 's/ && unread\(i, 1, 1\)\) rec/ \&\& unread(i, 1, 0)) rec/'
g23_kill "AC3 M64" m64-small-letters-a-marker 1 "CIAC-93 CIAC-94" "$G23_P3"$'\n'"$(g23_ref "(in the entry of CIAC-93) The method: of CIAC-94 is a mention in its text.")" "CIAC-89 CIAC-95" \
  "with the word counted as a marker everywhere, a mention in an entry's text ends the entry there and reads as a criterion" 's/ LW\[i\] = \(tolower\(m\) ~ K4\) \}$/ LW[i] = (tolower(m) ~ K4); if (LW[i]) HM[i] = 1 }/'
g23_kill "AC3 M65" m65-small-letters-in-a-span 1 CIAC-89 "$G23_P3 & $G23_R89A" CIAC-91 \
  "with the word in a code span not seen by the report, a note that has it there leaves no trace" 's/LW\[i\] = \(tolower\(m\) ~ K4\) \}$/LW[i] = (tolower(K[i]) ~ K4) }/'
g23_kill "AC3 M66" m66-part-of-a-word 1 CIAC-89 "$G23_P3 & $G23_R89A & $(g23_ref "- **CIAC-89 at review.** A note that names \`grep -c -E 'MARK[-]ALPHA' ...") & $G23_R89N" CIAC-91 \
  "with the word read inside a longer one, a note that says 'submethod:' is reported" 's/^      K4 = .*$/      K4 = "methods?:"/'
g23_kill "AC3 M67" m67-small-letters-in-an-entry 1 "CIAC-43 CIAC-44 CIAC-45" "$G23_P3"$'\n'"$G23_LIMBS"$'\n' "CIAC-93 CIAC-94 CIAC-95" \
  "with the word not asked for where an entry's text ends, one criterion leaves no trace, and the command of the other is taken into the clause above it" 's/unread\(k, other, bare\(k\) ~ .*\)\) return 0$/unread(k, other, 0)) return 0/'
g23_kill "AC3 M68" m68-plain-id-ends-an-entry 1 "CIAC-93 CIAC-94" "$G23_P3"$'\n'"$(g23_ref "(in the entry of CIAC-93) The method: of CIAC-94 is a mention in its text.")" "CIAC-43 CIAC-95" \
  "with emphasis not asked for, a mention of an id in an entry's text reads as a criterion" 's/unread\(k, other, bare\(k\) ~ .*\)\) return 0$/unread(k, other, 1)) return 0/'
g23_kill "AC2 M48" m48-nested-table-ends 1 "CIAC-66 CIAC-73 CIAC-67" "$G23_P3"$'\n'"$G23_P3"$'\n'"$G23_NOMARK" CIAC-36 \
  "with every table row ending the entry above it, a nested table hides the command in it and the marker after it" 's/^(        if \(line ~ .*\\\|\/) && \(!cur_bul \|\| ind <= cur_ind\)\) part = 0$/\1) part = 0/'
g23_kill "AC2 M49" m49-row-in-clause 1 CIAC-66 "$G23_LIMBS" CIAC-73 \
  "with a nested table row not ending the clause, the command in it is read as part of the method" 's/ \|\| !OW\[k\]\) break$/ || (!OW[k] \&\& L[k] !~ \/^[ \\t]*[|]\/)) break/'
g23_kill "S1 M50" m50-marker-in-a-cell 1 CIAC-67 "$G23_AMB" CIAC-22 \
  "with the rows of a nested table read for markers, the one in a cell is counted as a second" 's/if \(OW\[i\]\) markers/if (OW[i] || L[i] ~ \/^[ \\t]*[|]\/) markers/'
g23_kill "S1 M51" m51-no-en-dash 1 CIAC-68 "$G23_NAMES" CIAC-37 \
  "with the en dash not read after an open label, the entry designates nothing" 's/^(      K2 = .*—)\|–/\1/'
g23_kill "S1 M52" m52-any-words 1 CIAC-69 "$G23_P3" CIAC-17 \
  "with a third word allowed ahead of 'method', a sentence designates the command after it" 's/^(      K1 = "\[\*_\]\+)(\(\[a-z\]\[a-z0-9-\]\*\[ \\t\]\+\)\?)/\1\2\2/'
g23_kill "AC5 M53" m53-header-anywhere 1 CIAC-74 "$G23_P3 & $G23_DD" CIAC-41 \
  "with a header looked for on every row, a note row that says 'method' moves the column, and the row after it is graded on its predicate" 's/head_row = \(block_row == 1\)/head_row = 1/'
g23_kill "AC5 M54" m54-id-row-a-header 1 "CIAC-64 CIAC-65" "$G23_UNP"$'\n'"$G23_TF" CIAC-41 \
  "with a first row that opens on an id read as a header, its words choose the column the next row is graded on" 's/^(      if \(\$0 ~ .*CIAC-\[0-9\]\/\)) head_row = 0$/\1 head_row = 1/'
# The code-span rule: one piece of it removed at a time, over the generated plans.
# g23_tick_kill <label> <stem> <sites> <plan> <first> <last> <want> <what> <sed-expr>... — the mutant's
# readings of CIAC-<first> to CIAC-<last> in a generated plan, one letter a record (g23_row). What the
# shipped tool reads there is asserted above.
g23_tick_kill() {
  local label="V7646-$1" stem="g23-$2" sites="$3" plan="$MUTD23/$4.md" a="$5" b="$6" want="${7// /}" what="$8" got
  shift 8
  m23 "$label" "$stem" "$sites" "$@"
  [ "$MUT_TOOK" = 1 ] || return 0
  g23_cut "$MUT_PATH" "$plan"
  mutant_ran "$label" || return 0
  got="$(g23_row "$VRP_JSON" "$a" "$b")"
  if [ "$got" = "$want" ]; then ok "$label detected — $what"; else bad "$label SURVIVED — CIAC-$a to CIAC-$b read '$got' (want '$want')"; fi
}
g23_tick_kill "AC3 M69" m69-any-run-closes 1 ticks 401 432 'BFFB BFFB SFFS FFFF UUUU UUUU UUUU UUUU' \
  "with a span closed by a run of any length, the double run round a backtick is not one span, and what follows it is misread" 's/\{ if \(RLENGTH == n\) \{/{ if (RLENGTH > 0) {/'
g23_tick_kill "AC3 M70" m70-escape-ignored 1 ticks 401 432 'FBFB FBFB FSFS FFFF UUUU UUUU UUUU UUUU' \
  "with the backslash not read, an escaped backtick opens a span and hides what follows it" 's/\\\\"\) \{ x = match\(s, .*$/\\\\") { x = "\\\\"; CS_MASK = CS_MASK x; CS_PLAIN = CS_PLAIN x; s = substr(s, 2); continue }/'
g23_tick_kill "AC3 M71" m71-line-by-line 1 ticks 401 432 'FFFF FFBB FFFS FFFF UUUU UUUU UUUU UUUU' \
  "with every line paired by itself, a span over a line end leaves a backtick on each" 's/^(        if \(open && \()alone/\11/'
g23_tick_kill "AC3 M73" m73-hidden-marker-passed-over 1 spans 451 460 PPSNPESUUU \
  "with a marker in code passed over, one entry is an ERROR that names no reason for it, and one a SKIP that says it has none" 's/^      if \(nc\) \{ rec\(.*$//'
# The edges of a paragraph, one at a time: a backtick ahead of the edge pairs with one behind it, and the
# marker of a good entry stands in code.
g23_tick_kill "AC3 M74" m74-over-a-blank-line 1 inner 551 557 BPPPPPP \
  "paired over a blank line, two backticks hide the entry's marker" 's/alone = \(l ~ \/\^\[ \\t\]\*\$\/ \|\| /alone = (/'
g23_tick_kill "AC3 M75" m75-over-a-table-a-fence-a-quote 1 inner 551 557 PPPPBBB \
  "paired over a nested table row, over a fenced block or out of a quote, the same" 's/ \|\| own\(i\) != own\(i - 1\)\)\) \{/)) {/'
g23_tick_kill "AC3 M76" m76-over-a-heading 1 inner 551 557 PPBPPPP \
  "paired over a heading, the same" 's/ \|\| l ~ \/\^\[ \\t\]\*#\+\(\[ \\t\]\|\$\)\/ \|\|/ ||/'
g23_tick_kill "AC3 M77" m77-over-a-rule 1 inner 551 557 PPPBPPP \
  "paired over the rule under a title, the same" 's/ \|\| l ~ \/\^\[ \\t\]\*\(=\+\|--\+.*$/)/'
g23_tick_kill "AC3 M78" m78-over-a-list-item 1 inner 551 557 PBPPPPP \
  "paired over the start of a list item, the same" 's/^(        if \(open && \(alone) \|\| l ~ LI/\1/'
g23_tick_kill "AC3 M83" m83-span-opens-a-fence 1 spans 451 459 UUUUUUUUU \
  "with a line that opens with a span in a run of three read as a fence, every line below it is a fenced one" 's/ && \(infence \|\| line !~ .*\)\) \{$/) {/'
g23_tick_kill "AC3 M84" m84-clause-as-written 1 spans 451 459 PSSNPBBUU \
  "with the clause handed on as it is written, a command in a double run is not found" 's/^      code_spans\(method\); method = CS_PLAIN$/      code_spans(method)/'
g23_tick_kill "AC3 M85" m85-altered-command 1 spans 451 459 PPPNPBBUU \
  "with an apostrophe put for the backtick in a command and nothing said of it, a command the author did not write runs, and PASSes" 's/^    if \(i\) \{ sub\(.*$//'
g23_tick_kill "AC3 M86" m86-command-hidden 1 spans 451 459 PPSPPBBUU \
  "with the command behind a backtick that has no partner not looked for, the entry PASSes and does not name it" 's/code_spans\(s\); if \(!CS_LEFT\) return CS_SPANS/code_spans(s); return CS_SPANS/'
g23_tick_kill "AC3 M87" m87-quoted-id-undeclared 1 bare 518 521 P.PU \
  "with an id in backticks in a heading not declared, the second of two ids leaves no trace" 's/t = substr\(t, 1, RSTART - 1\) \} else next$/t = substr(m, 1, RSTART - 1) } else next/'
g23_tick_kill "AC3 M88" m88-quoted-colon-ends-a-heading 1 bare 518 521 PUP. \
  "with a colon in backticks read as the end of the heading, the id behind it leaves no trace" 's/if \(match\(m, \/\[\(:\]\/\)\) t = /if (match(t, \/[(:]\/)) t = /'
g23_tick_kill "AC3 M90" m90-block-of-four 1 spans 451 460 PPSNPBBUUP \
  "with the opening run of four read as three and one more, the block is not seen, and a line quoted in it is graded" 's/```\+\[\^`\]\+`/```+[^`]*`/'
g23_tick_kill "AC3 M91" m91-quote-ends-at-its-sign 1 lazy 461 469 P.P.PPPPP \
  "with a line that has no sign read as the entry's own, both entries PASS on the quoted criterion's method" 's/ \|\| goes_on\(i\)\) Q\[i\]/) Q[i]/'
g23_tick_kill "AC3 M92" m92-entry-in-the-quote 1 lazy 461 469 EUEUEPPPP \
  "with an entry straight under a quote read as part of it, its marker is not its own" 's/return Q\[i - 1\] && O\[i\] == "" &&/return Q[i - 1] \&\&/'
g23_tick_kill "AC3 M93" m93-item-in-the-quote 1 lazy 461 469 EUEUPEPPP \
  "with a nested item read as part of the quote above it, the entry's marker is lost" 's/^(    function goes_on.*) && B\[i\] !~ LI \}$/\1 }/'
g23_tick_kill "AC3 M94" m94-over-the-blank-line 1 lazy 461 469 EUEUPPEPP \
  "with a quote that goes on over a blank line, the same" 's/^(    function goes_on.*\[ \\t\]\*\()\$\|/\1/'
g23_tick_kill "AC3 M95" m95-row-in-the-quote 1 lazy 461 469 EUEUPPPEP \
  "with a table row read as part of the quote above it, the same" 's/^(    function goes_on.*\(\$)\|\\\|/\1/'
g23_tick_kill "AC3 M110" m110-heading-in-the-quote 1 lazy 461 469 'EUEUPPPP(PU)' \
  "with a heading read as part of the quote above it, the marker in the quote is given to the id in the heading" 's/^(    function goes_on.*)\|#\+\[ \\t\]\)/\1)/'
g23_tick_kill "AC3 M96" m96-first-id-alone 1 ids 471 484 'P.(PU).(PU).E.P..P.P' \
  "with the first id on a line asked alone, two entries PASS on another criterion's method, and no record has the other's id" 's/\(x = names\(k, id\)\) == ""/(x = names(k)) == ""/'
g23_tick_kill "AC3 M97" m97-first-other-id 1 ids 471 484 SUPUPUSUSU.SUP \
  "with emphasis not asked for, the ERROR has the id of the mention" 's/ && \(not == "" \|\| c == "\*" \|\| c == "_"\)\) return id/) return id/'
g23_tick_kill "AC3 M98" m98-small-letters-later-id 1 ids 471 484 SUPUPUE.S.USUP \
  "with the word in small letters not asked for beside a later id, one entry is an ERROR that names the other's command, and the other leaves no trace" 's/ : x "\(\[\^0-9a-z\]\|\$\)"\)/ : "@")/'
g23_tick_kill "AC3 M99" m99-under-the-first-id 1 ids 471 484 '(SU).(PU).(PU).(SU).(SU)..(SU).P' \
  "with the line reported under its first id, the ERROR has the entry's own" 's/\(id = \(i in N\) \? N\[i\] : names\(i\)\)/(id = names(i))/'
g23_tick_kill "AC3 M100" m100-underscore-method 1 ten 486 496 .UUUPUUNUSN \
  "with '_method:' not read, the line leaves no trace" 's/^(      K4 = .*)_\*methods/\1methods/'
g23_tick_kill "AC3 M101" m101-methods 1 ten 486 496 U.UUPUUNUSN \
  "with 'methods:' not read, the line leaves no trace" 's/^(      K4 = .*method)s\?:/\1:/'
g23_tick_kill "AC3 M102" m102-fence-from-the-line 1 ten 486 496 UU.UPUUNUSN \
  "with a fenced line judged from itself on, the marker above it is not seen" 's/for \(k = F\[i\] \? F\[i\] : \(Q\[i\] \? Q\[i\] : i\);/for (k = Q[i] ? Q[i] : i;/'
g23_tick_kill "AC3 M104" m104-one-bracket 1 ten 486 496 UUUUP.UNUSN \
  "with one bracket set aside and no more, the id behind a bracket in a bracket is not declared" 's/while \(match\(m, (.*)\) \{ m = blank/if (match(m, \1) { m = blank/'
g23_tick_kill "AC3 M105" m105-any-sign-opens 1 ten 486 496 UUUUPUPNUSN \
  "with a line refused only for the signs a range or a longer id is written with, any other sign opens an entry, and it PASSes" 's/^      if \(r !~ \/\^\(\[ \\t\*_\(\),.*$/      if (r ~ \/^[A-Za-z0-9\\\/\\047-]\/ || index(r, "\\342\\200") == 1) return ""/'
g23_tick_kill "AC3 M106" m106-quote-the-entrys-own 1 ten 486 496 'UUUUPUUPUS(PU)' \
  "with a quoted line read as the entry's own text, the entry ends at it and PASSes beside a command that did not run" 's/return !F\[i\] && !Q\[i\] &&/return !F[i] \&\&/'
g23_tick_kill "AC3 M107" m107-quote-ends-an-entry 1 ten 486 496 UUUUPUUPUSN \
  "with a quoted line allowed to end the entry, the same" 's/if \(!own\(k\) \|\| \(x = names/if ((x = names/'
g23_tick_kill "AC3 M108" m108-letter-dropped 1 ten 486 496 UUUUPUUNUEN \
  "with the letter dropped from the id a line names, CIAC-495 takes the marker of CIAC-495a, and is an ERROR for it where it has none" 's/^        if \(r ~ \/\^\[a-z\]\(\[\^A-Za-z0-9\]\|\$\)\/\) id = id substr\(r, 1, 1\)$//'
g23_tick_kill "AC3 M109" m109-quoted-marker-ends-it 1 ten 486 496 'UUUUPUUNUS(PU)' \
  "with a quoted marker counted below the entry's own id, the entry ends there and PASSes beside a command that did not run" 's/ && \(all \|\| own\(k\)\)\) return 1/) return 1/'
# What stands in backticks is reported: one reader at a time takes it for hidden again.
g23_tick_kill "AC3 M111" m111-id-in-backticks-unseen 1 bare 501 523 'U...P.E.P.UB.U.SUPUPUN.' \
  "with an id in backticks not seen by the report, nine criteria leave no trace, two entries with no method PASS on one of theirs, and a third is an ERROR for the one in its list" 's/^      m = bare\(i\); first/      m = K[i]; first/'
g23_tick_kill "AC3 M112" m112-marker-in-backticks-unseen 1 bare 501 523 '....SUSUSU.BU..SUPUPUPU' \
  "with a marker in backticks not seen by the report, seven criteria leave no trace" 's/\{ m = bare\(i\); HM\[i\]/{ m = K[i]; HM[i]/'
g23_tick_kill "AC3 M113" m113-emphasis-in-backticks-unseen 1 bare 522 523 N. \
  "with emphasis in backticks not seen, a criterion on a line in an entry leaves no trace, and its command is named against the entry" 's/unread\(k, other, bare\(k\) ~/unread(k, other, K[k] ~/'
g23_tick_kill "AC3 M114" m114-later-plain-id 1 bare 516 517 P. \
  "with the first id on the line kept although it is the entry's own, the entry PASSes on the method of the id after it, and that id leaves no trace" 's/if \(first == "" \|\| first == not\) first = id/if (first == "") first = id/'
g23_kill "AC3 M115" m115-entry-unnamed 1 CIAC-87 "$(g23_ref "New: **CIAC-87 $G23_SP:** that line. *Method:* \`grep -c -E 'MARK[-]ALPHA' ...")" CIAC-86 \
  "with the entry not named, a record for a line inside one does not say where to look" 's/, \(\(i in IN\) \? .* : ""\) heading\(B\[i\]\)\)$/, heading(B[i]))/'
# The quoted label: what makes one, a condition at a time.
g23_tick_kill "S1 M116" m116-no-quoted-label 1 quoted 531 540 BBBBEBBBPF \
  "with no label in backticks a word, an entry that quotes one is an ERROR" 's/if \(!stands_free\(i, a, z\)\) \{/if (1) {/'
g23_tick_kill "S1 M117" m117-label-not-in-code 1 quoted 531 540 PPSBPBBBPF \
  "with the pairing not asked, a marker between two literal backticks is passed over, and the entry PASSes on its second" 's/^      if \(substr\(M\[i\], a, 1\) != "x" .*$//'
g23_tick_kill "S1 M118" m118-label-apart-from-its-backtick 1 quoted 531 540 PPSBEPBBPF \
  "with the backticks not asked to stand against the label, one behind a line end is passed over" 's/^      if \(l !~ .* \|\| r !~ .*\) return 0$//'
g23_tick_kill "S1 M119" m119-label-glued-to-a-word 1 quoted 531 540 PPSBEBEBPF \
  "with a letter allowed straight outside the backticks, a marker between two code spans is passed over, and the entry is refused for its second, not for that one" 's/^      if \(\(l r\) ~ .*\) return 0$//'
g23_tick_kill "S1 M121" m121-the-next-items-method 1 left 561 568 EEPPPPEP \
  "with the item further left not looked for, an entry with no method PASSes on the method that opens the next item" 's/^        if \(indent\(L\[i\]\) < indent\(L\[1\]\)\) return 1$//'
# What the one marker stands behind, a condition at a time. The mutants read the plan "behind" or the plan "own".
g23_tick_kill "S1 M122" m122-behind-not-asked 1 behind 571 595 'PPPPPPPP PPPPPPPP SSSS PPPP U' \
  "with nothing asked, each of these entries PASSes on a method that is not its own" 's/^      if \(behind\(\)\) .*$//'
g23_tick_kill "S1 M123" m123-heading-at-the-margin 1 behind 587 590 PPPP \
  "with a heading that is indented not read as one, the entry above it PASSes on the method below it" 's/ : "\^ \? \? \?#/ : "^#/'
g23_tick_kill "S1 M124" m124-any-heading 1 own 610 613 PPSP \
  "with a heading nested in an entry read as the end of it, the entry loses its own method" 's/ && \(!cur_bul \|\| ind < inner\(B\[i\]\)\)\) part = 0$/) part = 0/'
g23_tick_kill "S1 M125" m125-heading-past-the-sign 1 behind 587 590 SPPP \
  "with every heading right of the list sign read as nested, the entry PASSes on the method below the next heading" 's/ind < inner\(B\[i\]\)/ind <= cur_ind/'
g23_tick_kill "S1 M126" m126-a-tab-is-a-space 1 behind 587 590 SSSP \
  "with a tab behind the list sign read as one space, a heading beside the entry is read as nested in it" 's/4 - w % 4 : 1/1 : 1/'
g23_tick_kill "S1 M127" m127-the-report-cut-short 1 behind 595 595 . \
  "with the same rule for the report, the block of a line that opens no entry ends early, and its method is no longer reported" 's/\(\(id == ""\) \? "/((0) ? "/'
g23_tick_kill "S1 M128" m128-another-id-not-asked 1 behind 571 595 'EEEEPEEE PPPPPPPP SSSS EEEP U' \
  "with the id of another criterion not looked for, the entry PASSes on that criterion's method" 's/^        if \(opens_other\(L\[i\]\)\) return 1$//'
g23_tick_kill "S1 M129" m129-an-id-behind-a-list-sign 1 behind 571 578 EEEEPEEE \
  "with a list sign not set aside, the id behind it is not seen" 's/^      sub\(.*, "", l\)$/      sub(\/^[ \\t]*\/, "", l)/'
g23_tick_kill "S1 M130" m130-an-id-behind-a-checkbox 1 behind 571 578 EEEEPEEE \
  "with a checkbox not set aside, the id behind it is not seen" 's/^(      sub\(\/\^\[ .*\)\?)\(\\\[\[ xX\]\\\]\[ \\t\]\+\)\?(\/, "", l\))$/\1\2/'
g23_tick_kill "S1 M131" m131-an-id-in-a-heading 1 behind 579 586 EEEEEEEP \
  "with a heading not read, one that opens with another id leaves its method to the entry" 's/^      head = sub\([^;]*; /      head = 0; /'
g23_tick_kill "S1 M132" m132-emphasis-that-goes-on 1 behind 579 594 'PPEPPEEE SSSS EEEP' \
  "with an id and more in one emphasis not read as a name, the entry PASSes on that criterion's method" 's/^      if \(emph && l !~ .*$//'
g23_tick_kill "S1 M133" m133-an-id-alone-in-emphasis 1 behind 579 586 EEPEEEEE \
  "with an id alone in emphasis and a dash behind it not read as a name, the entry PASSes on that criterion's method" 's/^      if \(emph && l ~ .*$//'
g23_tick_kill "S1 M134" m134-a-plain-id 1 behind 579 586 EEEEEPPE \
  "with a plain id and a colon not read as a name, the entry PASSes on that criterion's method" 's/^      if \(!emph && l ~ .*$//'
g23_tick_kill "S1 M135" m135-a-bracket-ahead-of-the-colon 1 behind 579 586 EEEEEPEE \
  "with no bracket allowed ahead of the colon, a plain id with its issue is not read as a name" 's/^(      if \(!emph && l ~ \/\^\[ \\t\]\*).*(\[ \\t\]\*:\/\) return 1)$/\1\2/'
g23_tick_kill "S1 M136" m136-an-id-with-a-letter 1 behind 579 586 EEEEEEPE \
  "with no small letter allowed behind the number, INT-1a is not read as an id" 's/\[0-9\]\[a-z\]\?\/\)\) return 0$/[0-9]\/)) return 0/'
g23_tick_kill "S1 M137" m137-the-entrys-own-id 1 own 605 609 PPPPE \
  "with the entry's own id read as another's, an entry that names itself is refused" 's/if \(id == cur_id \|\| /if (/'
g23_tick_kill "S1 M138" m138-an-id-glued-to-a-word 1 own 605 609 PPPEP \
  "with a word that starts like an id read as one, an entry is refused for it" 's/if \(id == cur_id \|\| .*\) return 0$/if (id == cur_id) return 0/'
g23_tick_kill "S1 M139" m139-any-id-in-emphasis 1 own 605 609 EEPPP \
  "with any id in emphasis read as a name, a sentence about one refuses the entry" 's/^      if \(emph && l !~ .*$/      if (emph) return 1/'
g23_tick_kill "S1 M140" m140-any-plain-id 1 own 605 609 PPEPP \
  "with any plain id read as a name, a sentence about one refuses the entry" 's/^      if \(!emph && l ~ .*$/      if (!emph) return 1/'
g23_tick_kill "S1 M141" m141-nested-in-another-item 1 behind 571 578 EEEPEEEE \
  "with the nesting not asked, an entry PASSes on the method of an item in its list" 's/^        if \(i < mi && .*$//'
g23_tick_kill "S1 M142" m142-an-item-with-words-ahead 1 behind 571 594 'EPEEEEEP EEEEEEEE SSSS PPPE' \
  "with the marker not asked to open its item, an entry PASSes on the method behind the words of an item" 's/^      if \(li && .*$//'
g23_tick_kill "S1 M143" m143-a-fenced-line-counts 1 own 613 616 PPEP \
  "with a fenced line read as a line of the entry, a criterion quoted in a block refuses the entry" 's/^        if \(FN\[i\]\) continue$//'
g23_tick_kill "S1 M144" m144-a-checkbox-ahead 1 own 610 613 EPPP \
  "with a checkbox read as words, a marker behind one does not open its item" 's/^(      if \(li && .*\[ \\t\]\+)\(.*\)\?(\[\*_\]\*\$\/\) return 1)$/\1\2/'
g23_tick_kill "S1 M153" m153-the-clause-runs-on 1 clause 631 638 PPPNFPPP \
  "with the clause not ended at the line of another criterion, an entry whose method names no command PASSes on that criterion's" 's/^        if \(opens_other\(L\[k\]\)\) .*$//'
g23_tick_kill "S1 M154" m154-anothers-command-as-its-own 1 clause 631 638 SSSNFSPP \
  "with only the clause ended there, the other criterion's command is named as one of the entry's that did not run" 's/^(        if \(opens_other\(L\[k\]\)\) )\{ k = n \+ 1; break \}$/\1break/'
g23_tick_kill "S1 M155" m155-emphasis-is-a-word 1 clause 639 644 EEEPPE \
  "with the emphasis ahead of a marker read as a word, one in bold with a dash does not open its item" 's/^(      if \(li && .*)\[\*_\]\*(\$\/\) return 1)$/\1\2/'
# The rules of a marker in code, and of the line that hides one, that no arm above holds.
g23_tick_kill "AC3 M146" m146-an-open-label-in-code 1 halves 621 628 .BBBBBSU \
  "with a label left open looked for outside code only, the line that holds one in backticks vanishes" 's/\|\| m ~ K2 \|\|/|| K[i] ~ K2 ||/'
g23_tick_kill "AC3 M147" m147-a-label-that-starts-outside 1 halves 621 628 UPBBBBSU \
  "with only the end of a label asked for, one that starts outside code is a word, and the entry PASSes on its second" 's/if \(substr\(M\[i\], a, 1\) != "x" \|\| /if (/'
g23_tick_kill "AC3 M148" m148-a-letter-ahead 1 halves 621 628 UBPBBBSU \
  "with a letter allowed straight ahead of the backtick, the label is a word, and the entry PASSes on its second" 's/if \(\(l r\) ~ /if (r ~ /'
g23_tick_kill "AC3 M149" m149-a-letter-behind 1 halves 621 628 UBBPBBSU \
  "with a letter allowed straight behind the backtick, the label is a word, and the entry PASSes on its second" 's/if \(\(l r\) ~ /if (l ~ /'
g23_tick_kill "AC3 M150" m150-a-marker-that-starts-in-code 1 halves 621 628 UBBBPBSU \
  "with only the end of a marker asked for, one that starts in code designates the method" 's/if \(substr\(M\[i\], a, 1\) == "x" \|\| /if (/'
g23_tick_kill "AC3 M151" m151-a-marker-that-ends-in-code 1 halves 621 628 UEBBBSSU \
  "with only the start of a marker asked for, one that ends in code designates a method with no command, a SKIP" 's/ \|\| substr\(M\[i\], z, 1\) == "x"\) nc\+\+/) nc++/'
g23_tick_kill "AC3 M152" m152-anothers-quoted-marker 1 halves 621 628 UBBBBBEU \
  "with a quoted line that names an id not told apart, the entry above it is an ERROR for a method that is not its own" 's/if \(nm == 0 && hid && !nid\)/if (nm == 0 \&\& hid)/'
# Windows line ends, left on.
m23 "V7646-AC3 M120" g23-m120-carriage-return-kept 1 's/^    \{ n = split\(\$0, P, "\\r"\); .*$/    { L[NR] = $0 }/'
if [ "$MUT_TOOK" = 1 ]; then
  g23_cut "$MUT_PATH" "$MUTD23/crlf-inner.md"; G23_M120="$(g23_row "$VRP_JSON" 551 551)"
  g23_cut "$MUT_PATH" "$MUTD23/crlf-${FIX_MARK##*/}"
  if mutant_ran "V7646-AC3 M120"; then
    [ "$G23_M120" = B ] && [ "$(g23_all "$VRP_JSON" CIAC-24)" = "$G23_P3" ] \
      && ok "V7646-AC3 M120 detected — with the line end left on, a blank line ends no paragraph and no entry: a good entry is an ERROR, and one with no method PASSes on the method of the paragraph under it" \
      || bad "V7646-AC3 M120 SURVIVED — CIAC-551 reads '$G23_M120' (want 'B') and CIAC-24 '$(g23_all "$VRP_JSON" CIAC-24)' (want '$G23_P3')"
  fi
fi
# The byte that is not UTF-8: the line end matched on every line again. Whether that loses a record is a property
# of the awk that runs it, so the arm asks this one first, and where it reads past such a byte says so by name.
m23 "V7646-AC3 M145" g23-m145-every-line-matched 1 's/^    \{ n = split\(\$0, P, "\\r"\); .*$/    { gsub(\/\\r\/, ""); L[NR] = $0 }/'
if [ "$MUT_TOOK" = 1 ]; then
  G23_STOPS=""; [ -z "$G23_U8" ] || [ "$(printf 'a\351\nb\n' | LC_ALL="$G23_U8" awk '{ gsub(/\r/, "") } END { print NR }' 2>/dev/null || true)" = 2 ] || G23_STOPS=1
  g23_byte "$MUT_PATH" "$MUTD23/byte.md"; G23_BN="$(grep -c '"id":"CIAC-' <<<"$VRP_JSON" || true)"
  if [ -n "$G23_STOPS" ] && [ "$G23_BN" = 0 ]; then ok "V7646-AC3 M145 detected — with every line matched, this awk stops at the byte in $G23_U8, and all 16 criteria are lost"
  elif [ -z "$G23_STOPS" ] && [ "$G23_BN" = 16 ]; then ok "V7646-AC3 M145 NOT APPLICABLE — $([ -n "$G23_U8" ] && echo "this awk reads past such a byte in $G23_U8" || echo "this machine has no UTF-8 locale"), so the mutant loses nothing here either"
  else bad "V7646-AC3 M145 SURVIVED — $G23_BN of 16 records stand (this awk stops at the byte: '${G23_STOPS:-no}')"; fi
fi
# ===========================================================================
# G24 — A COUNT IS COMPARED WITH SOMETHING THE ROW STATES, OR IT IS NOT GRADED
#       (V7899-AC1..AC4).
#
# A count whose method stated no comparator was graded on grep's exit status, which says only
# whether a line matched: a zero that held read FAIL, and three hits beside an Expected "0"
# read PASS. Such a count is now graded on the value its row's Expected cell opens with, and
# where that cell opens with none, or goes on in a form the closed grammar does not read, the
# row is an ERROR that gives the count and says what was not read. A cross-issue criterion has
# no Expected cell, so its method states the comparator or it is an ERROR.
#
# The fixture varies the Expected cell and little else. The control twin's rows state their
# comparator in the method, or run a command whose exit status is its claim, and read as they
# always did. Four rows whose commands need a file of three lines and a folder run in a small
# root of their own. Each seeded failure removes one rule of the grammar or one step of the
# grading, is proved to apply at exactly its sites, and names the reading it moves to.
# ===========================================================================
echo
echo "G24 — #7899: a count is compared with something the row states, or it is not graded (V7899-AC1/AC2/AC3/AC4)"
FIX_EXP="release/tools/tests/fixtures/verify-plan-expected-count.md"
FIX_EXPC="release/tools/tests/fixtures/verify-plan-expected-count-control.md"
G24_READ='read from the opening of the Expected cell'
G24_UNREAD='; the Expected cell opens with a value and was not read'
G24_TWO='more than one column matches Expected, and none is read: Expected baseline · Expected result'
# g24_want <reading> — a reading in full. "P 3 >= 2" and "F 3 == 0" are a count graded on the
# Expected cell; "U 3" a cell that is not readable; "C 3" and "S 3" a count and a search with
# no comparator read anywhere, and "c 3" and "s 3" the same for a cross-issue criterion, which has
# no such cell to name; "2 3" is a count beside two Expected columns; "N == 0 grep" is a stated
# comparator on a command that prints no count; and ":<text>" is the text itself.
g24_want() {
  local k c op w
  case "$1" in :*) printf '%s' "${1#:}"; return 0 ;; esac
  read -r k c op w <<<"$1"
  case "$k" in
    P) printf 'PASS/count=%s (%s %s, %s)' "$c" "$op" "$w" "$G24_READ" ;;
    F) printf 'FAIL/count=%s (wanted %s %s, %s)' "$c" "$op" "$w" "$G24_READ" ;;
    U) printf 'ERROR/expected-unreadable:grep (ran: count=%s, but not graded — the Expected cell opens with a value and does not go on in the readable form, so no comparator was read; the words that may follow a value are hits, matches, lines, occurrences and rows)' "$c" ;;
    2) printf 'ERROR/expected-columns-ambiguous:grep (ran: count=%s, but not graded — the method states no comparator, and %s)' "$c" "$G24_TWO" ;;
    N) printf 'ERROR/comparator-without-count:%s (the method states %s %s and this command prints no count to compare: write the count, grep -c, with the comparator, or state no comparator, and the exit status of the command grades)' "$w" "$c" "$op" ;;
    C|S|c|s) op=' and the Expected cell opens with no value'; case "$k" in c|s) op="" ;; esac
       case "$k" in C|c) k=count ;; *) k=search ;; esac
       printf 'ERROR/%s-without-comparator:grep (ran: count=%s, but not graded — no comparator was read: the method states none in the comparator vocabulary%s; the exit status of a search says only whether it matched)' "$k" "$c" "$op" ;;
  esac
}
# g24_miss <json> <id=reading>... — each row that does not read exactly its reading; empty when all do.
g24_miss() {
  local json="$1" row got want; shift
  for row in "$@"; do
    got="$(g23_all "$json" "${row%%=*}")"; want="$(g24_want "${row#*=}")"
    [ "$got" = "$want" ] || printf " %s reads '%s' (want '%s');" "${row%%=*}" "$got" "$want"
  done
}
# g24_rows <label> <json> <what> <id=reading>... — every row against its exact reading, as one arm.
g24_rows() {
  local label="$1" json="$2" what="$3" bad; shift 3
  bad="$(g24_miss "$json" "$@")"
  if [ -z "$bad" ]; then ok "$label — $what ($# rows)"; else bad "$label —$bad"; fi
}
# g24_only <plan> <id>... — the fixture in <plan>, holding only the rows and entries named. A table
# row is read on its own, so its reading does not change. Each seeded failure then grades the few
# rows it names: grading all of them every time would double the suite's run time.
g24_only() {
  local plan="$1"; shift
  awk -v keep=" $* " '
    /^[|] AC-[0-9]+ [|]/ { if (!index(keep, " " $2 " ")) next }
    /^- \[ \] [*][*]CIAC-/ { id = $4; sub(/^[*]*/, "", id); if (!index(keep, " " id " ")) next }
    { print }' "$REPO_ROOT/$FIX_EXP" > "$plan"
}
# g24_kill <label> <stem> <sites> <stands> <what> <id=reading>... -- <sed-expr>... — on the mutant
# each row reads exactly its reading, and <stands>, a row the rule does not touch, reads as it does green.
g24_kill() {
  local label="V7899-$1" stem="g24-$2" sites="$3" stands="$4" what="$5" bad rows
  shift 5; rows=()
  while [ "$1" != "--" ]; do rows+=("$1"); shift; done
  shift
  m23 "$label" "$stem" "$sites" "$@"
  [ "$MUT_TOOK" = 1 ] || return 0
  g24_only "$MUTD22/$stem.md" "$stands" "${rows[@]%%=*}"
  set +e; VRP_JSON="$("$MUT_PATH" --format=json --root "$REPO_ROOT" "$MUTD22/$stem.md" 2>/dev/null)"; set -e
  mutant_ran "$label" || return 0
  bad="$(g24_miss "$VRP_JSON" "${rows[@]}")"
  [ "$(g23_all "$VRP_JSON" "$stands")" = "$(g23_all "$J24" "$stands")" ] || bad="$bad $stands moved too: '$(g23_all "$VRP_JSON" "$stands")';"
  if [ -z "$bad" ]; then ok "$label detected — $what"; else bad "$label SURVIVED —$bad"; fi
}
# The small root: a file of three lines, a folder holding one file, a delivered set of two paths,
# and a plan of eight rows, four of them scope assertions.
G24D="$MUTD22/g24root"; mkdir -p "$G24D/sub" "$G24D/plan"
printf 'one\ntwo\nthree\n' > "$G24D/d.txt"; printf 'x\n' > "$G24D/sub/only"
printf 'M\td.txt\nM\tsub/only\n' > "$G24D/diff.tsv"
cat > "$G24D/plan/p.md" <<'PLAN24'
# vTEST Release Plan — rows that need their own files

## Verification Plan

### #981 — commands over a small tree

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `wc -l d.txt` | 3 |
| AC-2 | `grep -eq d.txt` | 0 |
| AC-3 | `ls d.txt` | 0 |
| AC-4 | `ls sub` | 1 |
| AC-5 | `git diff --name-only origin/main...HEAD -- sub/` expect 1 | 0 |
| AC-6 | `git diff --name-only origin/main...HEAD -- sub/` expect 1 | 1 |
| AC-7 | `git diff --name-only origin/main...HEAD -- sub/` expect 1 | 1–3 |
| AC-8 | `git diff --name-only origin/main...HEAD -- sub/` expect 1, then `python3 tools/check.py` | 0 |
PLAN24
# g24_root <tool> — VRP_JSON for the small root's plan.
g24_root() { set +e; VRP_JSON="$("$1" --format=json --root "$G24D" --fcm-diff-file "$G24D/diff.tsv" "$G24D/plan/p.md" 2>/dev/null)"; set -e; }

vrp_run "$VERIFY" "$FIX_EXP"; J24="$VRP_JSON"; RC24="$VRP_RC"
vrp_run "$VERIFY" "$FIX_EXPC"; J24C="$VRP_JSON"; RC24C="$VRP_RC"
g24_root "$VERIFY"; J24R="$VRP_JSON"
lint_run "$VERIFY" "$FIX_EXP"; L24="$LINT_OUT"
lint_run "$VERIFY" "$FIX_EXPC"; L24C="$LINT_OUT"

# --- G24-0: DENOMINATOR FIRST — the fixtures still plant what the arms grade, and the counted strings. ---
G24_DEN="$(grep -c -E '^[|] AC-[0-9]+ ' "$REPO_ROOT/$FIX_EXP" || true)/$(grep -c -E '^EXP-ALPHA ' "$REPO_ROOT/$FIX_EXP" || true)/$(grep -c -E '^EXP-BETA ' "$REPO_ROOT/$FIX_EXP" || true)/$(grep -c -E '^EXP-GAMMA ' "$REPO_ROOT/$FIX_EXP" || true)/$(grep -c -F 'EXP-OMEGA' "$REPO_ROOT/$FIX_EXP" || true)/$(grep -c -E '^[|] AC-[0-9]+ ' "$REPO_ROOT/$FIX_EXPC" || true)"
[ "$G24_DEN" = "111/3/2/1/0/5" ] && [ "$(acs_of "$J24")" = 111 ] && [ "$RC24" -eq 3 ] \
  && ok "G24-0 SENSITIVITY — the fixture declares and emits 111 rows over a data section holding the four strings on 3, 2, 1 and 0 lines, its FAIL and ERROR rows reach the exit (3), and the control twin declares 5 rows" \
  || bad "G24-0 the fixtures declare $G24_DEN (want 111/3/2/1/0/5), emitted $(acs_of "$J24") rows, rc $RC24 (want 111 and 3)"

# --- V7899-AC1..AC3: the count is compared with the value the Expected cell opens with. ---
g24_rows "V7899-AC1" "$J24" "a count of 0 beside an Expected 0 is the expected result, and PASSes on that comparison" "AC-1=P 0 == 0"
g24_rows "V7899-AC2" "$J24" "a count of 3 beside an Expected 0 FAILs, giving the count and what it was compared with" "AC-2=F 3 == 0"
g24_rows "V7899-AC3" "$J24" "the same two readings with the zero emphasised, and with the word and a unit" "AC-3=P 0 == 0" "AC-4=F 3 == 0"

# --- V7899-AC4: prose and cells outside the grammar have a named verdict, never the exit status. ---
g24_rows "V7899-AC4 prose" "$J24" "an Expected cell that opens with no value leaves nothing to compare: a count and a search are each an ERROR by its own name, and a word that only begins like 'none' is prose" \
  "AC-5=C 3" "AC-6=S 3" "AC-7=C 3"
g24_rows "V7899-AC4 unreadable" "$J24" "a cell that opens with a value and goes on as a list, a phrase, a sum or a range is an ERROR, never graded on part of what it says" \
  "AC-8=U 3" "AC-9=U 3" "AC-10=U 3" "AC-11=U 3" "AC-12=U 3" "AC-13=U 3"
g24_rows "V7899-AC4 readable" "$J24" "a comparator sign, a word comparator with a unit, 'none', a capital letter, and a plain search beside a zero are read" \
  "AC-14=P 3 >= 2" "AC-15=P 0 == 0" "AC-16=F 3 <= 2" "AC-17=P 0 == 0" "AC-18=P 3 == 3"
g24_rows "V7899-AC4 how the cell goes on" "$J24" "text that makes the opening value part of a list, or the value before the change, or a heading's number, is an ERROR" \
  "AC-28=U 3" "AC-29=U 3" "AC-30=U 3" "AC-31=U 1" "AC-32=U 0"
g24_rows "V7899-AC4 a full stop or a colon, read" "$J24" "a cell that states its comparator may end the value with a full stop or a colon, and so may any cell that says nothing more" \
  "AC-33=P 3 >= 1" "AC-34=F 3 >= 9" "AC-35=F 3 <= 2" "AC-36=P 3 >= 3" "AC-37=P 3 == 3" "AC-38=P 3 >= 1" "AC-39=P 3 == 3"
g24_rows "V7899-AC4 a full stop or a colon, not read" "$J24" "a bare number before a full stop and more text, a decimal, a full stop with no space after it, and a second value after it are each an ERROR" \
  "AC-40=U 3" "AC-41=U 3" "AC-42=U 3" "AC-43=U 3" "AC-44=U 3" "AC-45=U 3" "AC-46=U 3" "AC-67=U 3"
g24_rows "V7899-AC4 a second bound" "$J24" "a second bound is an ERROR wherever it stands: in a bracket, after emphasis, after 'and' or 'but', after a dash, or as a bare sign and a number; so is a bracket that never closes" \
  "AC-47=U 3" "AC-48=U 3" "AC-49=U 3" "AC-50=U 3" "AC-51=U 3" "AC-52=U 3" "AC-53=U 3" "AC-54=U 3" "AC-55=U 3" "AC-56=U 3" "AC-57=U 3" "AC-68=U 3" "AC-95=U 3"
g24_rows "V7899-AC4 a second bound anywhere" "$J24" "'at least 1; total at most 2' states two bounds and one is not graded for both: a comparator word, a comparator sign or a bare < or > and its number is found at any place after the value, in a note, and ahead of a control clause" \
  "AC-70=U 3" "AC-71=U 3" "AC-72=U 3" "AC-73=U 3" "AC-74=U 3" "AC-97=U 3" "AC-98=U 3" "AC-99=U 3" "AC-101=U 3"
g24_rows "V7899-AC4 a second bound, two finer forms" "$J24" "emphasis between the comparator and its number does not hide a second bound, and only the whole word 'control' ends the search" \
  "AC-102=U 3" "AC-103=U 3"
g24_rows "V7899-AC4 entities" "$J24" "a sign written as an entity reads as the sign does: '&ge; 2' as '≥ 2', and '&le; 2', '&lt; 3' and '&gt; 1' after a value as a second bound" \
  "AC-105=P 3 >= 2" "AC-14=P 3 >= 2" "AC-104=U 3" "AC-101=U 3" "AC-106=U 3" "AC-97=U 3" "AC-107=U 3" "AC-98=U 3"
g24_rows "V7899-AC4 a control clause" "$J24" "a zero written with its control, '0 · control: <command> → ≥1', is still read, with the label emphasised or not; under any other label the control's bound is a second bound" \
  "AC-75=P 0 == 0" "AC-76=P 0 == 0" "AC-79=U 0"
g24_rows "V7899-AC4 not a second bound" "$J24" "a lone = inside a note, an arrow and a number, a number that is not a bound, and a number after a tag leave the value standing" \
  "AC-77=P 0 == 0" "AC-78=P 3 >= 1" "AC-80=P 3 >= 1" "AC-81=P 3 == 3" "AC-100=P 3 == 3"
g24_rows "V7899-AC4 a second value" "$J24" "a second bare value is found at the start of the text after the first, with 'and' and emphasis ahead of it" "AC-96=U 3"
g24_rows "V7899-AC4 or" "$J24" "'1 (or more)' is a value that its own note takes back: an ERROR, never a FAIL on exactly 1" "AC-82=U 3"
g24_rows "V7899-AC4 units" "$J24" "'rows' and 'row' may follow a value as 'hits' and 'lines' do" "AC-86=P 3 == 3" "AC-87=P 1 == 1"
g24_rows "V7899-AC4 a remark" "$J24" "a bracketed remark, a labelled number from before the change, and words after a dash or a semicolon leave the value standing" \
  "AC-58=P 3 >= 1" "AC-59=P 3 >= 1" "AC-60=P 3 >= 1" "AC-61=P 3 == 3" "AC-62=P 3 == 3" "AC-63=P 3 >= 1" "AC-64=P 3 == 3" "AC-65=P 3 >= 1" "AC-66=P 3 == 3" "AC-69=P 3 == 3"

# --- The method's comparator grades, and a disagreement between the two cells is an ERROR. ---
G24_CONF='comparator-conflict (count=3: the method cell states >= 1, which reads PASS; the Expected cell states == 0, which reads FAIL)'
G24_PY='limb %s python3 did not run (outside the verb set)'
g24_rows "V7899-AC4 two cells" "$J24" "a readable Expected value that grades the count the other way is a conflict, on one command and on a designated one; one the grammar does not read is named; one that agrees adds nothing" \
  "AC-19=:ERROR/$G24_CONF" "AC-20=:ERROR/limbs run 1 of 2: limb 1 grep ERROR $G24_CONF; $(printf "$G24_PY" 2)" \
  "AC-21=:PASS/count=3 (>= 1)$G24_UNREAD" "AC-22=:PASS/count=3 (== 3)"
g24_rows "V7899-AC4 exit status" "$J24" "a quiet search and a file test print no count, so the exit status grades and the record says the Expected value was not read" \
  "AC-23=:PASS/command-succeeded$G24_UNREAD" "AC-24=:PASS/command-succeeded$G24_UNREAD" "AC-83=:PASS/command-succeeded$G24_UNREAD" "AC-84=:PASS/command-succeeded$G24_UNREAD"
g24_rows "V7899-AC4 a FAIL names it too" "$J24" "a count that FAILs the method's comparator says the Expected value was not read" "AC-85=:FAIL/count=3 (wanted >= 9)$G24_UNREAD"
g24_rows "V7899-AC4 no count to compare" "$J24" "a comparator on a quiet search or a file test compares nothing: 'grep -q' with 'expect 0' is an ERROR that says what to write, alone, as a designated command and in a cross-issue criterion, where it read PASS with the phrase in the file" \
  "AC-88=N == 0 grep" "AC-89=N >= 1 test" "AC-90=:ERROR/limbs run 1 of 2: limb 1 grep $(g24_want 'N == 0 grep' | sed 's,^ERROR/,ERROR ,'); $(printf "$G24_PY" 2)" "CIAC-4=N == 0 grep"
g24_rows "V7899-AC4 two Expected columns" "$J24" "where two headers match Expected neither column is read: a row that needs the value is an ERROR naming both headers, alone and as a designated command; a row that does not is graded and says so" \
  "AC-91=2 3" "AC-92=:PASS/count=3 (>= 1); $G24_TWO" "AC-93=:PASS/command-succeeded; $G24_TWO" \
  "AC-94=:ERROR/limbs run 1 of 2: limb 1 grep $(g24_want '2 3' | sed 's,^ERROR/,ERROR ,'); limb 2 grep did not run (only the designated command runs)"

g24_cols() { printf ':ERROR/method-columns-ambiguous (more than one column matches Method, and none is read: %s) — nothing was graded: | %s | `test -f NO-SUCH-FILE.md` | `test -f README.md` | the file is there |' "$1" "$2"; }
G24_ONEC="$(g24_cols 'Verification method (first) · Verification method (second)' AC-109)"
G24_BOTH="$(g24_cols 'Verification method · Method' AC-110)"
g24_rows "V7899-AC4 two method columns" "$J24" "of two headers that match the method column, the one that reads Verification Method or Method is read; where neither does, or both do, the row is an ERROR naming them; a class column beside Method changes nothing" \
  "AC-108=:FAIL/command-exit-1" "AC-109=$G24_ONEC" "AC-110=$G24_BOTH" "AC-111=:PASS/command-succeeded"

# --- A method naming several commands: the cell speaks for the first command only. ---
G24_C3="$(g24_want 'C 3')"; G24_C3="${G24_C3#ERROR/}"
g24_rows "V7899-AC4 several commands" "$J24" "a designated count with nothing to compare is the row's ERROR; the Expected cell is read when the designated command is the first one named, and not when another stands ahead of it" \
  "AC-25=:ERROR/limbs run 1 of 2: limb 1 grep ERROR $G24_C3; limb 2 grep did not run (only the designated command runs)" \
  "AC-26=:ERROR/limbs run 1 of 2: $(printf "$G24_PY" 1); limb 2 grep ERROR $G24_C3" \
  "AC-27=:UNRUNNABLE/partial-execution: limbs run 1 of 2: limb 1 grep PASS count=0 (== 0, $G24_READ); $(printf "$G24_PY" 2) — a command that did not run is not a pass"

# --- The cross-issue route has no Expected cell, and the lint says so at authoring. ---
g24_rows "V7899-AC4 cross-issue" "$J24" "a cross-issue search and a cross-issue count that state no comparator are each an ERROR by its own name, alone and in a method of two commands, and none names an Expected cell, which a criterion does not have" \
  "CIAC-1=s 3" "CIAC-2=c 3" "CIAC-3=:ERROR/limbs run 1 of 2: limb 1 grep $(g24_want 'c 3' | sed 's,^ERROR/,ERROR ,'); $(printf "$G24_PY" 2)"
[ "$(g23_lint "$L24" CIAC-1)" = "FLAG no-comparator:grep" ] && [ "$(g23_lint "$L24" CIAC-2)" = "FLAG no-threshold:grep" ] && [ "$(g23_lint "$L24" CIAC-4)" = "FLAG comparator-without-count:grep" ] \
   && [ "$(g23_lint "$L24C" CIAC-1)" = "CLEAN -" ] && [ "$(g23_lint "$L24C" CIAC-2)" = "CLEAN -" ] \
  && ok "V7899-AC4 LINT — the lint flags the search, the count and the quiet search beside a comparator before they are graded, and reads the quiet search and the count with its comparator clean" \
  || bad "V7899-AC4 LINT — CIAC-1 '$(g23_lint "$L24" CIAC-1)', CIAC-2 '$(g23_lint "$L24" CIAC-2)', CIAC-4 '$(g23_lint "$L24" CIAC-4)', control CIAC-1 '$(g23_lint "$L24C" CIAC-1)', CIAC-2 '$(g23_lint "$L24C" CIAC-2)'"

# --- Four commands over the small root. ---
G24_LS="$(sed -n 's/.*"id":"AC-4".*"verdict":"\([A-Z]*\)".*/\1/p' <<<"$J24R")/$(g13_observed "$J24R" AC-4)"
g24_rows "V7899-AC4 small root" "$J24R" "a line count is compared with the Expected value; a q that is the argument of -e is a pattern and not the quiet flag, so its zero is compared; a file listing is graded on its exit status" \
  "AC-1=P 3 == 3" "AC-2=P 0 == 0" "AC-3=:PASS/command-succeeded$G24_UNREAD"
case "$G24_LS" in "ERROR/"*"no-comparator:ls"*) ok "V7899-AC4 folder listing — a folder listing beside an Expected 1 is ERROR no-comparator:ls: its output is never read as a count" ;;
  *) bad "V7899-AC4 folder listing — AC-4 reads '$G24_LS' (want ERROR no-comparator:ls)" ;; esac
G24_SCOPE='over 2 changed path(s) in the release diff'
G24_SCONF="comparator-conflict (count=1: the method cell states == 1, which reads PASS; the Expected cell states == 0, which reads FAIL) $G24_SCOPE: sub/only"
g24_rows "V7899-AC4 a scope row" "$J24R" "a scope assertion compares its two cells as every other row does: a conflict is an ERROR, alone and beside another command, a value that agrees adds nothing, and one that is not readable is named" \
  "AC-5=:ERROR/$G24_SCONF" "AC-6=:PASS/scope count=1 (== 1) $G24_SCOPE: sub/only" "AC-7=:PASS/scope count=1 (== 1) $G24_SCOPE$G24_UNREAD: sub/only" \
  "AC-8=:ERROR/limbs run 1 of 2: limb 1 git ERROR $G24_SCONF; $(printf "$G24_PY" 2)"

# --- V7899-AC4: a command in a column that is not the method column. ---
# g24_cmdcol <plan> — five per-issue tables: a method in words beside a "Run Command" column, the same table
# without that column, a Command column that is the method column, a column with the word that is the
# Expected column, and a method in words beside a column headed Command and nothing more.
g24_cmdcol() {
  { printf '# vTEST Release Plan — generated\n\n## Verification Plan\n\n**#981 — generated**\n\n'
    printf '| AC | Method | **Run Command** | Expected |\n|---|---|---|---|\n| AC-201 | read the file by hand | `test -f NO-SUCH-FILE.md` | the file is there |\n| AC-202 | `test -f README.md` | `test -f NO-SUCH-FILE.md` | the file is there |\n\n'
    printf '| AC | Method | Expected |\n|---|---|---|\n| AC-203 | read the file by hand | the file is there |\n\n'
    printf '| AC | Command | Expected |\n|---|---|---|\n| AC-204 | read the file by hand | the file is there |\n\n'
    printf '| AC | Method | Expected command output |\n|---|---|---|\n| AC-205 | read the file by hand | the file is there |\n\n'
    printf '| AC | Method | Command |\n|---|---|---|\n| AC-206 | read the file by hand | `test -f NO-SUCH-FILE.md` |\n'
  } > "$1"
}
g24_cmdcol "$MUTD23/cmdcol.md"; g23_cut "$VERIFY" "$MUTD23/cmdcol.md"; G24_CJ="$VRP_JSON"
G24_NOCMD='SKIP/no-executable-command-in-method'; G24_CGOT=""
for g24c in 201 202 203 204 205 206; do G24_CGOT="$G24_CGOT|$(g23_all "$G24_CJ" "AC-$g24c")"; done
[ "$G24_CGOT" = "|$G24_NOCMD (not read: the column headed Run Command, which is not the method column)|PASS/command-succeeded|$G24_NOCMD|$G24_NOCMD|$G24_NOCMD|$G24_NOCMD (not read: the column headed Command, which is not the method column)" ] \
  && ok "V7899-AC4 a Command column — a row whose method is in words stays a SKIP, and names the column with the word Command that was not read; a row whose method has a command, and a table where that column is the method or the Expected column, say nothing of it" \
  || bad "V7899-AC4 a Command column — AC-201 to AC-206 read '$G24_CGOT'"

# --- CONTROL: the twin reads as it did before the Expected cell was read. ---
g24_rows "V7899 CONTROL" "$J24C" "a comparator stated in the method grades, and a quiet search and a file test are graded on their exit status, with nothing added to the reading" \
  "AC-1=:PASS/count=3 (== 3)" "AC-2=:PASS/count=3 (>= 1)" "AC-3=:PASS/count=0 (== 0)" "AC-4=:PASS/command-succeeded" "AC-5=:PASS/command-succeeded" \
  "CIAC-1=:PASS/integration-method-succeeded" "CIAC-2=:PASS/co-occurrence count=3 (>= 1)"
[ "$RC24C" -eq 0 ] && ok "V7899 CONTROL — the control twin exits 0" || bad "V7899 CONTROL — the control twin exits $RC24C (want 0)"

# --- Seeded failures: one rule removed at a time, over the same fixture. ---
G24_CS="PASS/command-succeeded$G24_UNREAD"
g24_kill "AC2 M1" m1-exit-status-grades 1 AC-24 \
  "with grep's exit 0 read as its claim again, three hits beside an Expected 0 PASS, a zero that holds FAILs, and a search, a count in a list of commands and a cross-issue search PASS beside prose" \
  "AC-1=:FAIL/command-exit-1$G24_UNREAD" "AC-2=:$G24_CS" "AC-4=:$G24_CS" "AC-5=:PASS/command-succeeded" "AC-6=:PASS/command-succeeded" "AC-22=N == 3 grep" "CIAC-1=:PASS/integration-method-succeeded" \
  "AC-25=:UNRUNNABLE/partial-execution: limbs run 1 of 2: limb 1 grep PASS command-succeeded; limb 2 grep did not run (only the designated command runs) — a command that did not run is not a pass" \
  -- 's/(grep\) .*e0=)quiet/\1claim/'
g24_kill "AC4 M2" m2-no-conflict 1 AC-2 "with the two cells not compared, a row that says both 'at least 1' and 0 PASSes" \
  "AC-19=:PASS/count=3 (>= 1)" -- 's/if \[ "\$xv" != "\$mv" \]/if false/'
g24_kill "AC4 M3" m3-unread-not-named 1 AC-23 "with an Expected value that was not read left unnamed, the record is silent about it" \
  "AC-21=:PASS/count=3 (>= 1)" -- 's/note="\$\(expected_unread "\$er" "\$6"\)"/note=""/'
g24_kill "AC4 M4" m4-any-limb-reads-cell 1 AC-27 "with the cell read for a command that is not the first named, the row FAILs on a value written for another command" \
  "AC-26=:FAIL/limbs run 1 of 2: $(printf "$G24_PY" 1); limb 2 grep FAIL count=3 (wanted == 0, $G24_READ)" -- 's/if \[ "\$before" -gt 0 \]; then/if false; then/'
g24_kill "AC4 M5" m5-limb-never-reads-cell 1 AC-1 "with the cell not handed to a method of several commands, its first command has nothing to compare with" \
  "AC-27=:ERROR/limbs run 1 of 2: limb 1 grep $(g24_want 'c 0' | sed 's,^ERROR/,ERROR ,'); $(printf "$G24_PY" 2)" -- 's/grade_limbs "\$limbs" "\$expected"; return/grade_limbs "$limbs"; return/'
g24_kill "AC4 M6" m6-tail-not-tested 1 AC-30 "with the opening of the text after the value not tested, a list and a value from before the change are graded on their first number" \
  "AC-8=F 3 == 0" "AC-28=P 3 == 3" "AC-29=P 3 == 3" "AC-54=P 3 >= 1" -- 's/^  if expected_tail_stops "\$r"; then/  if false; then/'
g24_kill "AC4 M7" m7-note-label 1 AC-29 "with a bracketed pre-state label not read, the value before the change is graded" \
  "AC-30=P 3 == 3" -- 's/ \|\| expected_prestate "\$\{note#\(\}"//'
g24_kill "AC4 M8" m8-note-bound 1 AC-54 "with a lone = that opens a bracket not read, 'at least 1 (= 3)' is graded on its first bound" \
  "AC-95=P 3 >= 1" -- 's/ \|\| expected_tail_stops "\$\{note#\(\}" note//'
g24_kill "AC4 M9" m9-open-note 1 AC-47 "with an unclosed bracket accepted, the rest of the cell is taken for a remark" \
  "AC-68=P 3 >= 1" -- 's/if \[ "\$note" = "\$r" \] \|\| expected_prestate/if expected_prestate/'
g24_kill "AC4 M10" m10-none-with-text 1 AC-17 "with 'none' read as a zero whatever follows, 'none (all present)' PASSes a count of 0" \
  "AC-32=P 0 == 0" -- 's/^  if \[ "\$word" = none \] && \[ -n "\$\{r%\.\}" \]; then/  if false; then/'
g24_kill "AC4 M11" m11-bare-number-stop 1 AC-42 "with a full stop opening the unread text after a bare number, a heading's number is graded" \
  "AC-31=P 1 == 1" "AC-40=P 3 == 3" "AC-41=P 3 == 3" -- 's/elif \[ "\$stated" = 1 \] && \[ -z "\$note" \]/elif [ -z "$note" ]/'
g24_kill "AC4 M12" m12-stated-stop 1 AC-37 "with no full stop or colon read after a stated comparator, the form release plans use is an ERROR" \
  "AC-33=U 3" "AC-34=U 3" "AC-35=U 3" "AC-36=U 3" -- 's/^  elif \[ "\$stated" = 1 \] .*re_stop \]\]; then/  elif false; then/'
g24_kill "AC4 M13" m13-stop-needs-space 1 AC-42 "with no space needed after the full stop, a value run into the next word is graded" \
  "AC-67=P 3 >= 1" -- "s/re_stop='\\^\\[\\.:\\]\\(\\[\\[:space:\\]\\]\\|\\\$\\)'/re_stop='^[.:]'/"
g24_kill "AC4 M14" m14-step-over 1 AC-47 "with nothing stepped over ahead of a second value, a space, emphasis and the word 'and' hide it" \
  "AC-28=P 3 == 3" "AC-54=P 3 >= 1" "AC-96=P 3 == 3" -- 's/^  if \[\[ "\$t" =~ \$re_lead \]\]; then .*$//'
g24_kill "AC4 M15" m15-lone-equals 1 AC-48 "with no test for a sign at the start, a lone = and its number is taken for a remark" \
  "AC-54=P 3 >= 1" "AC-95=P 3 >= 1" -- 's/^  if \[\[ "\$t" =~ \$re_bound \]\]; then return 0; fi$//'
g24_kill "AC4 M16" m16-bare-signs 1 AC-71 "with == and a bare < not read as bounds, 'at least 1; total < 3' PASSes a count of 3" \
  "AC-97=P 3 >= 1" "AC-99=P 3 >= 1" -- 's/\|==\|<\)\[/)[/'
g24_kill "AC4 M17" m17-note-is-a-remark 1 AC-62 "with a bracket held to the rules for the text after it, a remark that opens with a number is an ERROR" \
  "AC-58=U 3" "AC-59=U 3" -- 's/^  if \[ "\$\{2:-\}" = note \]; then return 1; fi$//'
g24_kill "AC4 M18" m18-second-value 1 AC-29 "with a second value after the first not read as one, a list is graded on its first number" \
  "AC-8=F 3 == 0" "AC-28=P 3 == 3" "AC-44=P 3 >= 1" -- 's/^  \[\[ "\$t" =~ \$re_more \]\] \|\| expected_prestate/  expected_prestate/'
g24_kill "AC4 M19" m19-tail-label 1 AC-30 "with a pre-state label after the value not read, the value before the change is graded" \
  "AC-29=P 3 == 3" "AC-43=U 3" "AC-46=P 3 == 3" -- 's/^  (\[\[ "\$t" =~ \$re_more \]\]) \|\| expected_prestate "\$t"$/  \1/'
g24_kill "AC4 M20" m20-label-with-number 1 AC-30 "with a label that carries its own number read as naming the first one, '(was 0)' makes the row an ERROR" \
  "AC-61=U 3" "AC-63=U 3" -- 's/ && ! \[\[ "\$t" =~ \$re_num \]\]$//'
g24_kill "AC4 M21" m21-case-kept 1 AC-14 "with letter case kept, a capital hides the comparator" \
  "AC-18=C 3" -- "s/^  s=\"\\\$\\(printf '%s' \"\\\$1\" \\| tr .*\$/  s=\"\$1\"/"
g24_kill "AC4 M22" m22-emphasis-kept 4 AC-1 "with emphasis kept, an emphasised value is prose" \
  "AC-4=C 3" "AC-15=S 0" -- "s/^(  while :; do case \"\\\$s\" in )'\\*'\\*\\|'_'\\*\\|'\`'\\*\\)/\\1'@'*)/"
g24_kill "AC4 M23" m23-word-prefix 1 AC-17 "with a longer word read for its first letters, 'nonetheless' opens the cell with a value" \
  "AC-7=U 3" -- 's/^    case "\$s" in \[a-z0-9-\]\*\) return 0 ;; esac$//'
g24_kill "AC4 M24" m24-terminators 1 AC-33 "with a semicolon the only mark that ends the value, a dash leaves the cell unreadable" \
  "AC-64=U 3" "AC-65=U 3" -- "s/re_term='\\^\\(;\\|,\\|—\\|–\\|·\\)'/re_term='^(;)'/"
g24_kill "AC4 M25" m25-spaced-dash 1 AC-66 "with a spaced dash not read as ending the value, the cell is unreadable" \
  "AC-69=U 3" -- 's/^  elif \[ "\$r" != "\$s" \] && .*re_dash \]\]; then/  elif false; then/'
g24_kill "AC4 M28" m28-cell-named 1 AC-5 "with the text not told that a criterion has no Expected cell, the three records send the reader to one" \
  "CIAC-1=S 3" "CIAC-2=C 3" "CIAC-3=:ERROR/limbs run 1 of 2: limb 1 grep ERROR $G24_C3; $(printf "$G24_PY" 2)" -- 's/^  case "\$site" in integration\*\) nocell="" ;; esac$//'
g24_kill "AC4 M29" m29-no-bound-search 1 AC-54 "with no search for a second bound, each cell that states two PASSes a count of 3 on the first" \
  "AC-47=P 3 >= 1" "AC-70=P 3 >= 1" "AC-71=P 3 >= 1" "AC-72=P 3 >= 1" "AC-73=P 3 >= 1" "AC-74=P 3 >= 1" "AC-79=P 0 == 0" -- 's/^  if expected_second_bound "\$r"; then .*$//'
g24_kill "AC4 M30" m30-control-clause 1 AC-79 "with the search run into the control clause, a zero written with its control is an ERROR" \
  "AC-75=U 0" "AC-76=U 0" -- 's/^  if \[\[ "\$t" =~ \$re_ctl \]\]; then .*$//'
g24_kill "AC4 M31" m31-arrows 1 AC-98 "with an arrow read as a bare >, 'it was 2 -> 3' is a second bound" \
  "AC-78=U 3" -- "s/re_gt='\\(\\^\\|\\[\\^=-\\]\\)>/re_gt='>/"
g24_kill "AC4 M32" m32-tags 1 AC-98 "with a tag left in the text, the end of '<br>' and the number after it are a second bound" \
  "AC-100=U 3" -- 's/^  while \[\[ "\$t" =~ \$re_tag \]\]; do .*$//'
g24_kill "AC4 M33" m33-bare-greater 1 AC-97 "with a bare > not read as a bound, 'at least 1; total > 1' is graded on its first bound" \
  "AC-98=P 3 >= 1" -- 's/^(  \[\[ "\$t" =~ \$re_word \]\]) \|\| \[\[ "\$t" =~ \$re_gt \]\]$/\1/'
g24_kill "AC4 M34" m34-or-note 1 AC-59 "with a note that opens with 'or' taken for a remark, '1 (or more)' FAILs a count of 3" \
  "AC-82=F 3 == 1" -- 's/^  if \[ "\$op" = "==" \] && \[\[ "\$r" =~ \$re_or \]\]; then .*$//'
g24_kill "AC4 M35" m35-long-quiet-flag 1 AC-23 "with the long quiet flags not read, a quiet search is graded on the count of an empty output" \
  "AC-83=P 0 == 0" "AC-84=P 0 == 0" -- 's/ --quiet\|--silent\) return 0 ;;//'
g24_kill "AC4 M36" m36-rows 1 AC-18 "with 'rows' and 'row' not among the units, the cell is unreadable" \
  "AC-86=U 3" "AC-87=U 1" -- 's/\|rows\|row\)/)/'
g24_kill "AC4 M37" m37-fail-note 1 AC-21 "with the note left off a FAIL, the record is silent about the Expected value" \
  "AC-85=:FAIL/count=3 (wanted >= 9)" -- 's/"count=\$count \(wanted \$op \$want\)\$note"/"count=$count (wanted $op $want)"/'
g24_kill "AC4 M38" m38-no-count 1 AC-23 "with the count of an empty output compared, 'grep -q' with 'expect 0' PASSes while the phrase is in the file" \
  "AC-88=:PASS/count=0 (== 0)" "AC-89=:FAIL/count=0 (wanted >= 1)" -- 's/^  if prints_no_count "\$1"; then .*$//'
g24_kill "AC4 M39" m39-no-count-criterion 1 CIAC-2 "with the same comparison made for a cross-issue criterion, it PASSes the same way" \
  "CIAC-4=:PASS/co-occurrence count=0 (== 0)" -- 's/^    if prints_no_count "\$cmd"; then .*$//'
g24_kill "AC4 M40" m40-two-columns 1 AC-24 "with the last of two Expected columns taken for the column, a row is graded on a value nobody chose" \
  "AC-91=P 3 == 3" "AC-92=:PASS/count=3 (>= 1)" "AC-93=:$G24_CS" -- 's/if \(h_expected\) h_two = [^;]*; //'
g24_kill "AC4 M41" m41-columns-not-named 1 AC-23 "with the headers left out of the note, a graded row does not say that its table has two" \
  "AC-92=:PASS/count=3 (>= 1)$G24_UNREAD" "AC-93=:$G24_CS" -- 's/ \*":\$EXPECTED_COLUMNS"\*\) printf .; %s. "\$2" ;;//'
g24_kill "AC4 M44" m44-last-method-column 1 AC-111 "with the last of several method columns read, three rows PASS on a command nobody chose" \
  "AC-108=:PASS/command-succeeded" "AC-109=:PASS/command-succeeded" "AC-110=:PASS/command-succeeded" -- 's/^  if \(hits > 1\) \{ if \(ex == 1\).*$//'
g24_kill "AC4 M45" m45-entities 1 AC-14 "with an entity left as it is written, a second bound is not seen, and a comparator is prose" \
  "AC-104=P 3 >= 1" "AC-105=C 3" "AC-106=P 3 >= 1" "AC-107=P 3 >= 1" -- 's/^  s="\$\{s\/\/&lt;.*$//'
g24_kill "AC4 M46" m46-emphasised-bound 1 AC-101 "with emphasis after the comparator not stepped over, 'at least 1; total ≤ **2**' PASSes on its first bound" \
  "AC-102=P 3 >= 1" -- 's/\|==\|<\)\[\[:space:\]\*_\\`\]\*/|==|<)[[:space:]]*/'
g24_kill "AC4 M47" m47-control-in-a-word 1 AC-79 "with 'control' read inside a longer word, 'pre-control:' hides the bound after it" \
  "AC-103=P 3 >= 1" -- "s/re_ctl='\\(\\^\\|\\[\\^a-z0-9-\\]\\)control/re_ctl='control/"
m23 "V7899-AC4 M42" g24-m42-lint-no-count 1 's/^  if \[ -n "\$\(extract_threshold "\$method"\)" \] && prints_no_count .*$//'
if [ "$MUT_TOOK" = 1 ]; then
  g24_only "$MUTD22/g24-m42.md" CIAC-2 CIAC-4
  g23_cut_lint "$MUT_PATH" "$MUTD22/g24-m42.md"
  [ "$(g23_lint "$LINT_OUT" CIAC-4)" = "CLEAN -" ] && [ "$(g23_lint "$LINT_OUT" CIAC-2)" = "FLAG no-threshold:grep" ] \
    && ok "V7899-AC4 M42 detected — with the lint not reading the rule, it passes a criterion the grader reads ERROR" \
    || bad "V7899-AC4 M42 SURVIVED — CIAC-4 '$(g23_lint "$LINT_OUT" CIAC-4)', CIAC-2 '$(g23_lint "$LINT_OUT" CIAC-2)'"
fi
m23 "V7899-AC4 M48" g24-m48-command-column 1 's/^      if \[ -n "\$other_cmd" \] && .*$//'
if [ "$MUT_TOOK" = 1 ]; then
  g23_cut "$MUT_PATH" "$MUTD23/cmdcol.md"
  if mutant_ran "V7899-AC4 M48"; then
    [ "$(g23_all "$VRP_JSON" AC-201)" = "$G24_NOCMD" ] \
      && ok "V7899-AC4 M48 detected — with the column not named, the SKIP does not say where the command stands" \
      || bad "V7899-AC4 M48 SURVIVED — AC-201 reads '$(g23_all "$VRP_JSON" AC-201)'"
  fi
fi
# Three rules seen only over the small root.
m23 "V7899-AC4 M26" g24-m26-flag-argument 1 's/ \[efmABCdD\]\) i=\$\(\(i \+ 1\)\); break ;; \[efmABCdD\]\*\) break ;;//'
if [ "$MUT_TOOK" = 1 ]; then
  g24_root "$MUT_PATH"
  if mutant_ran "V7899-AC4 M26"; then
    G24_BAD="$(g24_miss "$VRP_JSON" "AC-2=:FAIL/command-exit-1$G24_UNREAD" "AC-1=P 3 == 3")"
    if [ -z "$G24_BAD" ]; then ok "V7899-AC4 M26 detected — with an option's argument read as flags, the pattern q makes the search a quiet one and its zero FAILs"; else bad "V7899-AC4 M26 SURVIVED —$G24_BAD"; fi
  fi
fi
m23 "V7899-AC4 M27" g24-m27-listing-counted 1 's/if \[ "\$\(reader_rule "\$2" exit0\)" = existence \] \|\| exit_zero_grades "\$1"; then/if exit_zero_grades "$1"; then/'
if [ "$MUT_TOOK" = 1 ]; then
  g24_root "$MUT_PATH"
  if mutant_ran "V7899-AC4 M27"; then
    G24_BAD="$(g24_miss "$VRP_JSON" "AC-4=P 1 == 1" "AC-1=P 3 == 3")"
    if [ -z "$G24_BAD" ]; then ok "V7899-AC4 M27 detected — with a listing's Expected value read as a count, the folder listing PASSes on the number of names it printed"; else bad "V7899-AC4 M27 SURVIVED —$G24_BAD"; fi
  fi
fi
m23 "V7899-AC4 M43" g24-m43-scope-cell 1 's/(grade_on_method_comparator "\$cmd" git .*) "\$\{2:-\}"\)/\1 "")/'
if [ "$MUT_TOOK" = 1 ]; then
  g24_root "$MUT_PATH"
  if mutant_ran "V7899-AC4 M43"; then
    G24_BAD="$(g24_miss "$VRP_JSON" "AC-5=:PASS/scope count=1 (== 1) $G24_SCOPE: sub/only" "AC-7=:PASS/scope count=1 (== 1) $G24_SCOPE: sub/only" "AC-1=P 3 == 3")"
    if [ -z "$G24_BAD" ]; then ok "V7899-AC4 M43 detected — with the Expected cell of a scope row not handed on, a row whose two cells disagree PASSes"; else bad "V7899-AC4 M43 SURVIVED —$G24_BAD"; fi
  fi
fi

rm -rf "$MUTD22" "$SEAMD22" "$G22D"

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
echo
echo "──────────────────────────────────────────"
printf 'RESULT: %d passed, %d failed\n' "$PASS" "$FAIL"
if [ "$FAIL" -gt 0 ]; then
  printf 'FAILURES:\n'
  for f in "${FAILURES[@]}"; do printf '  - %s\n' "$f"; done
  exit 1
fi
echo "ALL PASS"
exit 0
