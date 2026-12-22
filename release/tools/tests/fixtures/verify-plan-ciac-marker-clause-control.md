<!-- repo-integrity: allow-issue-ref — limb 1: synthetic fixture ids, not repo issues -->
<!-- Test FIXTURE for verify-release-plan.sh: the #N tokens below are synthetic release-plan test data, not references to real work items. -->
# vTEST Release Plan — a cross-issue criterion is read from its one marker (the control twin)

> The control twin of `verify-plan-ciac-marker-clause.md`, group G23. Every entry is a one-line entry with a bold id and one canonical marker, the form the verifier read before the change, so each reads here exactly as it did: a count that meets its bound, a file test, a control command after the graded mark, and a declaration naming its evidence. No entry fails, so the fixture exits 0. The data section holds the counted string on three lines, and each pattern is written with a bracketed hyphen.

## Cross-Issue Acceptance Criteria (fixture-scoped)

- [ ] **CIAC-1 (#981 × #982 on `fixture`):** a count on one line. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md` expect 3.
- [ ] **CIAC-2 (#981 × #982 on `fixture`):** a file test on one line. *Method:* `test -f release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md`.
- [ ] **CIAC-3 (#981 × #982 on `fixture`):** a control command after the graded mark. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md` at least 1. *Graded at Stage 9.* Control: `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md` finds none.
- [ ] **CIAC-4 (#981 × #982 on `fixture`):** a declaration. *Method:* declared, verification deferred to `release/tools/tests/fixtures/verify-plan-ciac-marker-clause-control.md`.

## Fixture data (read by the commands above; not a criterion)

MARK-ALPHA first line
MARK-ALPHA second line
MARK-ALPHA third line
