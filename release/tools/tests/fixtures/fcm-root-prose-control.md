# fcm-root-prose-control — prose that names a root file is not read as a path

The specificity control for `fcm-root-level.md`. The root-level recogniser reads
a name only at the declared-path POSITION — the first token of a fenced row, or
the token after a leading verb or `CONDITIONAL:<token>` marker — and only in the
SHAPE of a file. It never scans a row for a filename-looking word, so a line of
prose that mentions a root file mid-sentence stays uninterpreted.

Rows below, in order:

- `fcm-root-probe-delivered.sh` — a real root row, so the recogniser is shown
  live in this fixture: `declared-add-delivered`.
- A sentence that names `install.sh` after its first word: uninterpreted.
- A non-file target, `required_status_checks (branch protection)`: uninterpreted.
- A line led by the abbreviation `e.g.`, which carries dots but no extension, and
  then names `update.sh`: uninterpreted.

Expected against `fcm-diff-root-level.tsv`: `declared=4 interpreted=1
uninterpreted=3`, FCM-COVERAGE SKIP `fcm-rows-uninterpreted:3`, exit 0.

## File Change Matrix

```
fcm-root-probe-delivered.sh                   ADD
Seeding retires here; see install.sh          EDIT
required_status_checks (branch protection)    EDIT
e.g. update.sh                                EDIT
```

## Deviation Log

| # | Deviation | Severity | Basis |
|---|---|---|---|
| — | none | — | — |
