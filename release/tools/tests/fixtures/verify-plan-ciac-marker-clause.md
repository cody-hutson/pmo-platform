<!-- repo-integrity: allow-issue-ref — limb 1: synthetic fixture ids, not repo issues -->
<!-- Test FIXTURE for verify-release-plan.sh: the #N tokens below are synthetic release-plan test data, not references to real work items. -->
# vTEST Release Plan — a cross-issue criterion is read from its one marker, whole, or reported

> Fixture for `release/tools/tests/test_verify_release_plan.sh` group G23, arms V7646-AC1, V7646-AC2, V7646-AC3, V7646-AC5 and V7646-S1. Each entry carries one shape, and its text says which. Every command counts a marker string in this file: the data section at the end holds the first string on three lines and the second on none, and each pattern is written with a bracketed hyphen, so no entry matches its own pattern. The block that a tilde line does not close stands near the end on purpose: read with the wrong rule, it hides every entry after it.

## Cross-Issue Acceptance Criteria (fixture-scoped)

**CIAC-1 wording was settled at planning.** A bold sentence that opens with an id is prose, and so is a line that names **CIAC-2** in the middle: neither is an entry.

An id named inside a sentence, as CIAC-99 is here, declares nothing.

CIAC-2 (#981 × #982 on `fixture`): a line with no list mark and no emphasis is prose too, and `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` in it is not graded.

- [ ] **CIAC-1 (#981 × #982 on `fixture`):** the predicate says the checker's method names `python3 tools/check.py`, ahead of the marker. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-2 (#981 × #982 on `fixture`):** the marker and its clause stand on the next line, and the count misses its bound.
  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2.
- [ ] **CIAC-3 (#981 × #982 on `fixture`):** the clause runs on past the marker's line. *Method:*
  `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md`
  expect 3.
- [ ] **CIAC-4 (#981 × #982 on `fixture`):** the marker stands in a nested item.
  - *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-5 (#981 × #982 on `fixture`):** the marker stands after a blank line, indented under its entry.

  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-6 (#981 × #982 on `fixture`):** the command stands in a fenced block after the marker. *Method:* run the block below.
  ```
  grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md
  ```
- [ ] **CIAC-7 (#981 × #982 on `fixture`):** a code span is left open where two lines join. *Method:* `grep -c -E 'MARK[-]ALPHA'
  release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md expect 3.
- [ ] **CIAC-8 (#981 × #982 on `fixture`):** nothing follows the marker. *Method:*
- [ ] **CIAC-9 (#981 × #982 on `fixture`):** a second command stands in the next list item. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
  - Then `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1.
- [ ] **CIAC-10 (#981 × #982 on `fixture`):** a second command stands after a blank line. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

  Then `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1.
- [ ] **CIAC-11 (#981 × #982 on `fixture`):** a second command stands on a quoted line. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
  > Then `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1.
- [ ] **CIAC-12 (#981 × #982 on `fixture`):** a control command stands after the graded mark. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3. *Graded at Stage 9.*
  A control: `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` finds none.
- [ ] **CIAC-13a (#981 × #982 on `fixture`):** the first of two lettered ids. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-13b (#981 × #982 on `fixture`):** the second of two lettered ids. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2.
- [ ] CIAC-14 (#981 × #982 on `fixture`): a list item whose id is not bold. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- A list item beside the entries is not part of the one above it: `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` finds none.

3. **CIAC-15 (#981 × #982 on `fixture`):** an ordered list item. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

**CIAC-16 covers both files:** a bold head that closes on a colon. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

- [ ] **CIAC-17 (#981 × #982 on `fixture`):** a label with a word ahead of the marker word. *Verification method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-18 (#981 × #982 on `fixture`):** a label with a bracket after the marker word. *Method (amended):* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-37 (#981 × #982 on `fixture`):** an open label, with a dash after it. *Method* — `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-38 (#981 × #982 on `fixture`):** a plain marker, with no emphasis. Method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-19 (#981 × #982 on `fixture`):** a label that only mentions the word. **Method restated at the pre-PR pass:** `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-20 (#981 × #982 on `fixture`):** two markers of two kinds. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
  - Method: read the file by hand.
- [ ] **CIAC-21 (#981 × #982 on `fixture`):** a marker quoted in a code span (`*Method:*`), then the real one. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-22 (#981 × #982 on `fixture`):** a marker on a quoted line, then the real one.
  > *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2, as first written.

  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-23 (#981 × #982 on `fixture`):** no marker, and the entry names a command: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-24 (#981 × #982 on `fixture`):** no marker, and the entry names no command: read the file by hand.

A paragraph after an entry is not part of it. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

- [ ] **CIAC-25 (#981 × #982 on `fixture`):** a list item whose words carry no backticks. *Method:* grep the fixture for the entry and confirm it is present.

| Identifier | Claim | Method | Expected |
|---|---|---|---|
| CIAC-26 (#981) | the bound stands outside the code span | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` at most 2 | the first of two rows for one id |
| CIAC-26 (#982) | the bound stands outside the code span | `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1 | the second of two rows for one id |
| CIAC-27 (#981) | the same words as the list item above | grep the fixture for the entry and confirm it is present. | flagged as the list item is |
| CIAC-28 (#981) | an empty cell | | nothing to read |

A letter after the number is part of an id in a table row, as it is in a list item, and letters that run on are not:

| ID | Issues | Predicate | Method |
|---|---|---|---|
| CIAC-40a | #981 × #982 | first | `test -f README.md` |
| CIAC-40b | #981 × #982 | second | `test -f README.md` |
| CIAC-41 | #981 × #982 | an id with no letter | `test -f README.md` |
| CIAC-42nd | #981 × #982 | an id with letters that run on | `test -f README.md` |

A table whose header names no column for the command declares its ids all the same, and a table row ends the entry above it:

- [ ] **CIAC-36 (#981 × #982 on `fixture`):** an entry that a table row ends. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
| Identifier | Claim | Evidence |
|---|---|---|
| CIAC-29 (#981) | the row states a claim | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` at least 1 |

> CIAC-30 (#981): an id on a quoted line is declared, and no entry opens there.

```
CIAC-31 (#981): an id inside a fenced block is declared, and no entry opens there.
```

```
~~~
a tilde line closes nothing in a block opened with backticks
```

- [ ] **CIAC-32 (#981 × #982 on `fixture`):** the first entry after that block. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-33 (#981 × #982 on `fixture`):** the second entry after that block, naming no command. *Method:* read the file by hand.
- [ ] **CIAC-34 (#981 × #982 on `fixture`):** the third entry after that block. *Method:*
- [ ] **CIAC-35 (#981 × #982 on `fixture`):** an entry that a heading ends. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
### Notes on the entries
A note under that heading: `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` finds none.

## Fixture data (read by the commands above; not a criterion)

MARK-ALPHA first line
MARK-ALPHA second line
MARK-ALPHA third line
