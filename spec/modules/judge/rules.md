# judge: rules

## R-401  Checks for a test or journey target
Uses: EN-401, EN-206

The checks run in the order of the table; the first that applies decides.

| Problem | => Verdict |
|---|---|
| `fig.toml` exists at the commit but cannot be read as settings | fail BAD_SETTINGS |
| The queue entry's `base` is not `null` and is neither the commit nor an ancestor of it | stale |
| The item has no test files | fail NO_TESTS |
| An example ID of the queue entry appears in none of the item's test files | fail UNTRACED_EXAMPLE |
| `collect_cmd` on the item's test files fails | fail COLLECT_FAILED |
| None of the above | pass |

An example ID appears in a file when the file's text contains it not directly
followed by a digit.

## R-402  Checks for a build target
Uses: EN-401, EN-206

The checks run in the order of the table; the first that applies decides.

| Problem | => Verdict |
|---|---|
| `fig.toml` exists at the commit but cannot be read as settings | fail BAD_SETTINGS |
| The queue entry's `base` is not `null` and is neither the commit nor an ancestor of it | stale |
| A path in `locked` or `regression` is missing at the commit or has another fingerprint | fail LOCK_BROKEN |
| A command in `checks` fails | fail CHECK_FAILED |
| `test_cmd` on the paths in `locked` fails | fail TESTS_FAILED |
| `regression` is not empty and `test_cmd` on its paths fails | fail REGRESSION_FAILED |
| None of the above | pass |
