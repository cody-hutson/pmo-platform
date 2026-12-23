<!-- repo-integrity: allow-issue-ref — limb 1: synthetic fixture ids, not repo issues -->
<!-- Test FIXTURE for verify-release-plan.sh: the #N tokens below are synthetic release-plan test data, not references to real work items. -->
# vTEST Release Plan — a count is compared with something the row states, or it is not graded

> Fixture for `release/tools/tests/test_verify_release_plan.sh` group G24, arms V7899-AC1 to V7899-AC4. The data section at the end holds the four counted strings on three, two, one and no lines, and each pattern is written with a bracketed hyphen, so no row matches its own pattern. A row whose method states no comparator is graded on the value its Expected cell opens with, when that cell goes on in the readable form; the rows vary that cell and little else. The exceptions come last: a comparator beside a quiet search or a `test`, which print no count, and a table with two headers that match Expected. The file holds readings of every kind, so it exits 3.

## Verification Plan

### #981 — the Expected cell

| AC | Verification method | Expected result |
|---|---|---|
| AC-1 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-2 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-3 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | **0** |
| AC-4 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | **zero** hits |
| AC-5 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | the counted lines are all present |
| AC-6 | `grep -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | the phrase is present |
| AC-7 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | nonetheless present |
| AC-8 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0, or 3 when upheld |
| AC-9 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 files, then 0 |
| AC-10 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥1 hit naming the letter |
| AC-11 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 7 headings + frontmatter |
| AC-12 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 hits and 3 controls |
| AC-13 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 1–3 |
| AC-14 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 2 |
| AC-15 | `grep -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | **zero** hits |
| AC-16 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at most 2 lines |
| AC-17 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | none |
| AC-18 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | Exactly 3 matches |
| AC-19 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` at least 1 | 0 |
| AC-20 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` at least 1, then `python3 tools/check.py` | 0 |
| AC-21 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` at least 1 | 1–3 |
| AC-22 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` expect exactly 3 | 3 |
| AC-23 | `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-24 | `test -f release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-25 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` and `grep -c -E 'EXP[-]BETA' release/tools/tests/fixtures/verify-plan-expected-count.md` | both present |
| AC-26 | `python3 tools/check.py`, then `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-27 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md`, then `python3 tools/check.py` | 0 |
| AC-28 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3, 0 after the fix |
| AC-29 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 — baseline |
| AC-30 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 (pre-fix) |
| AC-31 | `grep -c -E 'EXP[-]GAMMA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 1. The heading is present |
| AC-32 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | none (all present) |
| AC-33 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1. Baseline 0 |
| AC-34 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 9: the table names each |
| AC-35 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at most 2. It read 5 before |
| AC-36 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 3 lines. Then text |
| AC-37 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | exactly 3. |
| AC-38 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1. |
| AC-39 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3: |
| AC-40 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3. Baseline 0 |
| AC-41 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 lines. Then text |
| AC-42 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | exactly 3.0 |
| AC-43 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1.Baseline |
| AC-44 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1. 2 before |
| AC-45 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1: or more |
| AC-46 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | expect 3. baseline |
| AC-47 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (at most 2) |
| AC-48 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1, **≤ 2** |
| AC-49 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1, but at most 2 |
| AC-50 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (see note). 0 before |
| AC-51 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (exactly 3) |
| AC-52 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (and at most 2) |
| AC-53 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1; < 3 |
| AC-54 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1; = 3 |
| AC-55 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1; == 3 |
| AC-56 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1, & ≤ 2 |
| AC-57 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1 (hits); — ≤ 2 |
| AC-58 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (0 at baseline) |
| AC-59 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1 (or more) |
| AC-60 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | ≥ 1 (control: 0) |
| AC-61 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 (was 0) |
| AC-62 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3; and the heading reads as before |
| AC-63 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (baseline 0) |
| AC-64 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 — and nothing else |
| AC-65 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 — the heading |
| AC-66 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3; -- as planned |
| AC-67 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1.The table names it |
| AC-68 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (see the note |
| AC-69 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 - as planned |
| AC-70 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total at most 2 |
| AC-71 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; must stay <= 2 |
| AC-72 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (one per file, at most 2) |
| AC-73 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 hit, with at most 2 |
| AC-74 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total at most 2 · control: the same search over README.md → 3 |
| AC-75 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 · control: the same search for the first string → ≥1 |
| AC-76 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 lines · **control:** the same search for the first string at least 1 |
| AC-77 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | **0** (see the note; base = 2) |
| AC-78 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (it was 2 -> 3, then 0 => 3) |
| AC-79 | `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 · sensitivity arm: the first string → ≥1 |
| AC-80 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1, one per card |
| AC-81 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 (1 per card) |
| AC-82 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 1 (or more) |
| AC-83 | `grep --quiet -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-84 | `grep --silent -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 |
| AC-85 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` at least 9 | 1–3 |
| AC-86 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3 rows |
| AC-87 | `grep -c -E 'EXP[-]GAMMA' release/tools/tests/fixtures/verify-plan-expected-count.md` | exactly 1 row |
| AC-88 | `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` expect 0 | the phrase is absent |
| AC-89 | `test -f release/tools/tests/fixtures/verify-plan-expected-count.md` at least 1 | the file is there |
| AC-90 | `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` expect 0, then `python3 tools/check.py` | the phrase is absent |
| AC-95 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 (= 3) |
| AC-96 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3; and **0** after the fix |
| AC-97 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total < 3 |
| AC-98 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total > 1 |
| AC-99 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total == 3 |
| AC-100 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 3; one per file<br>3 of them |
| AC-101 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; n≤2 |
| AC-102 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total ≤ **2** |
| AC-103 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1 · pre-control: at most 2 |
| AC-104 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; &le; 2 |
| AC-105 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | &ge; 2 |
| AC-106 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total &lt; 3 |
| AC-107 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | at least 1; total &gt; 1 |

### #982 — two columns that say Expected

| AC | Verification method | Expected baseline | Expected result |
|---|---|---|---|
| AC-91 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 | 3 |
| AC-92 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` at least 1 | 0 | 3 |
| AC-93 | `test -f release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 | 0 |
| AC-94 | `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` and `grep -c -E 'EXP[-]OMEGA' release/tools/tests/fixtures/verify-plan-expected-count.md` | 0 | 3 |

### #983 — two columns that say Method

| AC | Verification method | Command | Expected result |
|---|---|---|---|
| AC-108 | `test -f NO-SUCH-FILE.md` | `test -f README.md` | the file is there |

| AC | Verification method (first) | Verification method (second) | Expected result |
|---|---|---|---|
| AC-109 | `test -f NO-SUCH-FILE.md` | `test -f README.md` | the file is there |

| AC | Verification method | Method | Expected result |
|---|---|---|---|
| AC-110 | `test -f NO-SUCH-FILE.md` | `test -f README.md` | the file is there |

| AC | Verification method class | Method | Expected result |
|---|---|---|---|
| AC-111 | per-issue | `test -f README.md` | the file is there |

## Cross-Issue Acceptance Criteria (fixture-scoped)

- [ ] **CIAC-1 (#981 × #982 on `fixture`):** a search that states no comparator. *Method:* `grep -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` finds the lines.
- [ ] **CIAC-2 (#981 × #982 on `fixture`):** a count that states no comparator. *Method:* `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` finds the lines.
- [ ] **CIAC-3 (#981 × #982 on `fixture`):** a count that states no comparator, in a method of two commands. *Method:* `grep -c -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md`, then `python3 tools/check.py`.
- [ ] **CIAC-4 (#981 × #982 on `fixture`):** a quiet search beside a comparator. *Method:* `grep -q -E 'EXP[-]ALPHA' release/tools/tests/fixtures/verify-plan-expected-count.md` expect 0.

## Fixture data (read by the commands above; not a criterion)

EXP-ALPHA first line
EXP-ALPHA second line
EXP-ALPHA third line
EXP-BETA first line
EXP-BETA second line
EXP-GAMMA only line
