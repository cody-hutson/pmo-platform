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
- [ ] **CIAC-33 (#981 × #982 on `fixture`):** the second entry after that block; it names no command. *Method:* read the file by hand.
- [ ] **CIAC-34 (#981 × #982 on `fixture`):** the third entry after that block. *Method:*
- [ ] **CIAC-35 (#981 × #982 on `fixture`):** an entry that a heading ends. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
### Notes on the entries
A note under that heading: `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` finds none.

### Headings the reader refuses

The first entry below is good. Each item after it names the same id in a form that opens no entry, holds a marker, and is reported by the heading it was written under:

- [ ] **CIAC-50 (#981 × #982 on `fixture`):** the entry that holds the id. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-50A (#981 × #982 on `fixture`):** a capital letter after the number. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-50-b (#981 × #982 on `fixture`):** a hyphen after the number. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-50 amended (#981 × #982 on `fixture`).** A word after the number, and a head that closes on a full stop. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-50's second limb:** a possessive id. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] CIAC-50 second limb: an unbolded id with a word after it. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-50B (#981 × #982 on `fixture`):** the marker stands on the next line.
  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.

A label ahead of the id hides it from the id scan, so nothing else declares these three:

- New: **CIAC-51 (#981 × #982 on `fixture`):** a word ahead of the bold head. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- (b) **CIAC-52 (#981 × #982 on `fixture`):** a bracketed letter ahead of the bold head. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **Added CIAC-53 (#981 × #982 on `fixture`):** a word inside the bold head. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.

A refused heading whose id has no other record gives one record, not two:

- [ ] **CIAC-54A (#981 × #982 on `fixture`):** the only entry for its number. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

The first entry is good. A line that names its id is reported when a method marker stands beside it, in a note and in a quote alike, and is a note when none does:

- [ ] **CIAC-55 (#981 × #982 on `fixture`):** the entry that holds the id. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- **D-S6-CIAC55 and D-S6-FM:** CIAC-55's *Method:* takes the declared form, as a decision note may say.
- **CIAC-55 amended at review.** A note with no marker.

> **CIAC-55A (#981 × #982 on `fixture`):** a criterion in a quote. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.

### Two ids under one heading

- [ ] **CIAC-56 and CIAC-57 (#981 × #982 on `fixture`):** one entry grades its first id, and CIAC-98 in its text is a mention. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-58/59 (#981 × #982 on `fixture`):** a slash is a limit, and the first id alone is named. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-75 (#981) and CIAC-76 (#982):** a bracket after each of two ids. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-77 (was CIAC-97):** an id inside a bracket is a mention. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-78–79 (#981 × #982 on `fixture`):** a range with an en dash. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-80—81 (#981 × #982 on `fixture`):** a range with an em dash. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-82 – the plain form (#981 × #982 on `fixture`):** a dash after a space is punctuation. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

| ID | Predicate | Method |
|---|---|---|
| CIAC-60, CIAC-61 | two ids in one cell | `test -f README.md` |

### A header is known by its position

| ID | Predicate | Method |
|---|---|---|
| CIAC-62 | the first limb | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3 |
| CIAC-62 | the method of the second limb | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2 |
| CIAC-63 | the predicate of the next row | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3 |

| Row | ID | Predicate | Method |
|---|---|---|---|
| 1 | CIAC-74 | the first limb | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3 |
| | | a note on the method of the next row | |
| 2 | CIAC-74 | the method of the second limb | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2 |

Where two headers name a method, the one that reads Method and nothing else is the column. Where none does, no row of the table is graded:

| ID | Predicate | Method | Control method |
|---|---|---|---|
| CIAC-83 | the first command is the criterion's | `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 2 | `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0 |

| ID | Predicate | Method (first) | Method (second) |
|---|---|---|---|
| CIAC-84 | two commands, and no column named for one | `test -f NO-SUCH-FILE.md` | `test -f README.md` |

A table that opens on a criterion has no header, so no column of it is a method:

| CIAC-64 | the method, first row | `test -f README.md` |
|---|---|---|
| CIAC-65 | `test -f README.md` | second row |

### A table nested in an entry

- [ ] **CIAC-66 (#981 × #982 on `fixture`):** a nested table straight after the clause names a second command. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
  | Limb | Command |
  |---|---|
  | second | `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1 |
- [ ] **CIAC-73 (#981 × #982 on `fixture`):** a nested table after a blank line names a second command. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

  | Limb | Command |
  |---|---|
  | second | `grep -c -E 'MARK[-]OMEGA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 1 |
- [ ] **CIAC-67 (#981 × #982 on `fixture`):** the nested table stands ahead of the marker, and a marker in one of its cells is not read.
  | Surface | Says |
  |---|---|
  | one | *Method:* none |

  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

### A marker belongs to the nearest line above it that names an id

- [ ] **CIAC-85 (#981 × #982 on `fixture`):** its only marker stands in a fenced block.
  ```
  *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
  ```
- [ ] **CIAC-86 (#981 × #982 on `fixture`):** no marker of its own, and a line inside it names another id.
  New: **CIAC-87 (#981 × #982 on `fixture`):** that line. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- The `CIAC-96` tag stands ahead of **CIAC-88 (#981 × #982 on `fixture`):** an id inside a code span is not named. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.

### The word method in small letters, outside emphasis

- [ ] **CIAC-89 (#981 × #982 on `fixture`):** the entry that holds the id. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [ ] **CIAC-89A (#981 × #982 on `fixture`):** a line that opens no entry, and the word. method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- **CIAC-89 at review.** A note that names `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md`; a submethod: is another word.
- **CIAC-89 in the record.** A note with the word in a code span alone: `method: read by hand`.
- [ ] **New** **CIAC-91 (#981 × #982 on `fixture`):** a word ahead of it. method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-93 (#981 × #982 on `fixture`):** a predicate may say method: and mean the word. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3. *Graded at Stage 9.*
  The method: of CIAC-94 is a mention in its text.
- [ ] **CIAC-95 (#981 × #982 on `fixture`):** the word marks no entry. method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

- [ ] **CIAC-43 (#981 × #982 on `fixture`):** a line in emphasis stands straight under it. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3. *Graded at Stage 9.*
**CIAC-43A (#981 × #982 on `fixture`):** that line. method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.
- [ ] **CIAC-44 (#981 × #982 on `fixture`):** a line in emphasis is indented under it. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
  **New** **CIAC-45 (#981 × #982 on `fixture`):** that line. method: `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 0.

### Rules no arm watched

- [ ] **CIAC-68 (#981 × #982 on `fixture`):** an open label with an en dash after it. *Method – `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.*
- [ ] **CIAC-69 (#981 × #982 on `fixture`):** three words ahead of the marker word are a sentence, not a label. *The first check method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [x] **CIAC-70 (#981 × #982 on `fixture`):** a ticked box. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.
- [x] ~~CIAC-71 (#981 × #982 on `fixture`)~~ a ticked box ahead of a struck id, which opens no entry.

### A comment line in a fenced block

```
# this line is a comment, not a heading
```

- [ ] **CIAC-72 (#981 × #982 on `fixture`):** the entry after that block. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

### Two more fenced blocks

````
```
## a heading inside a block, after a shorter fence line
````

- [ ] **CIAC-90 (#981 × #982 on `fixture`):** the entry after that block. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

~~~
## a heading inside a block of tildes
~~~

- [ ] **CIAC-92 (#981 × #982 on `fixture`):** the entry after that block. *Method:* `grep -c -E 'MARK[-]ALPHA' release/tools/tests/fixtures/verify-plan-ciac-marker-clause.md` expect 3.

## Fixture data (read by the commands above; not a criterion)

MARK-ALPHA first line
MARK-ALPHA second line
MARK-ALPHA third line
