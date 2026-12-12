# fcm-root-level — a repository-root file named in a matrix row is interpreted

A file at the repository root carries no directory segment (`install.sh`,
`update.sh`, `.gitignore`, `CHANGELOG.md`). The `pathof()` recogniser finds a
path by its first segment, so a row declaring a root file used to read as
`uninterpreted` in a fence and as `pathless` in a table, and a release that
edits one could not reach FCM-COVERAGE PASS however carefully it was marked.

A root-level name is now read by POSITION and SHAPE: the first token of a fenced
row (or the token after a leading verb or `CONDITIONAL:<token>` marker), or the
whole path cell of a table row; one literal token with no slash, glob or
placeholder, shaped `name.ext` or one of the extensionless dotfiles the
repository root tracks. Every root name below except the dotfile is synthetic
and absent from the tree, so a delivery verdict is decided by the diff seam
alone and never by a file that happens to exist.

Expected against `fcm-diff-root-level.tsv`, in record order:

- `fcm-root-probe-delivered.sh` — a root script the diff adds: `declared-add-delivered`.
- `fcm-root-probe-missing.sh` — a root script the diff does not add:
  `declared-add-not-delivered`, FAIL. The Deviation Log names
  `tools/fcm-root-probe-missing.sh`, a NESTED file sharing its basename; that row
  must not convert this FAIL, because the root file is not the nested one.
- `fcm-root-probe-recorded.sh` — not added, and named on its own in a
  `NOT DELIVERED` row: `deviation-recorded`, PASS.
- `.gitignore` — an extensionless root dotfile declared EDIT: interpreted, no obligation.
- `fcm-root-probe-verbfirst.md` — the verb-first form: `declared-add-delivered`.
- `fcm-root-probe-cond.sh` — the `CONDITIONAL:` form, unfired and unrecorded:
  `conditional-unrecorded`, SKIP.
- `fcm-root-probe-table.md` — the table form, root file in the path cell:
  `declared-add-delivered`.

Coverage: `declared=7 interpreted=7 obligations=5 conditional=1 uninterpreted=0
pathless=0`, FCM-COVERAGE PASS; the run exits 3 on the one FAIL.

## File Change Matrix

```
fcm-root-probe-delivered.sh   ADD    # a root-level script the diff adds
fcm-root-probe-missing.sh     ADD    # a root-level script the diff does not add
fcm-root-probe-recorded.sh    ADD    # withdrawn, with its own NOT DELIVERED row
.gitignore                    EDIT   # an extensionless root dotfile
ADD fcm-root-probe-verbfirst.md      # the verb-first form
CONDITIONAL:ROOT-PROBE-FIRES fcm-root-probe-cond.sh  ADD
```

| Path | Intent |
|---|---|
| `fcm-root-probe-table.md` | ADD |

## Deviation Log

| # | Deviation | Severity | Basis |
|---|---|---|---|
| DEV-1 | `fcm-root-probe-recorded.sh` NOT DELIVERED: the synthetic root script is withdrawn | Low | fixture |
| DEV-2 | `tools/fcm-root-probe-missing.sh` NOT DELIVERED: a nested file sharing the basename, not the root row | Low | fixture |
