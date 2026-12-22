<!-- repo-integrity: allow-issue-ref — limb 1: synthetic fixture ids, not repo issues -->
<!-- Test FIXTURE for verify-release-plan.sh: the #N tokens below are synthetic release-plan test data, not references to real work items. -->
# vTEST Release Plan — a count is compared with something the row states (the control twin)

> The control twin of `verify-plan-expected-count.md`, group G24. Each method here states its comparator, or runs a command whose exit status is its claim, so each row reads as it did before the Expected cell was read at all, and the fixture exits 0. The data section holds the counted strings.

## Verification Plan

### #981 — the method cell

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count-control.md` expect 3 | 3 |
| AC-2 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count-control.md` at least 1 | at least 1; baseline 0 |
| AC-3 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count-control.md` expect 0 | 0 |
| AC-4 | `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count-control.md` | the phrase is present |
| AC-5 | `test -f release/tools/tests/fixtures/verify-plan-expected-count-control.md` | the file exists |

## Cross-Issue Acceptance Criteria (fixture-scoped)

- [ ] **CIAC-1 (#981 × #982 on `fixture`):** a quiet search, whose exit status is its claim. *Method:* `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count-control.md`.
- [ ] **CIAC-2 (#981 × #982 on `fixture`):** a count with its comparator. *Method:* `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count-control.md` at least 1.

## Fixture data (read by the commands above; not a criterion)

EXP-ALPHA first line
EXP-ALPHA second line
EXP-ALPHA third line
EXP-BETA first line
EXP-BETA second line
EXP-GAMMA only line
