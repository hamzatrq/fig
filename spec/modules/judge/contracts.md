# judge: contracts

## C-401  Command: run the judge
Serves: J-4
Uses: C-204, C-205, EN-206, EN-301, EN-401, D-3

`fig judge --repo PATH [--once] [--interval SECONDS]`

Uses `FIG_BOARD_URL` and `FIG_TOKEN` (the runner token) as the client commands
do, with the same exit codes for missing configuration and an unreachable
board. `PATH` must be a git repository, otherwise the command exits 2.
When the board refuses a request the judge stops with exit code 1 and the
refusal on standard error, as the client commands do.

The judge reads the queue and handles its entries in order. For each entry it:

1. makes sure the repository has the commit, running `git fetch --all` once if
   it does not;
2. checks the commit out into a new temporary directory, leaving the working
   files in `PATH` untouched;
3. runs the checks for the kind of target;
4. records the verdict on the board;
5. removes the temporary directory;
6. prints `<target ID> PASS` or `<target ID> FAIL <CODE>`.

When the commit cannot be found the verdict is a fail with code
`COMMIT_NOT_FOUND`. When anything else goes wrong while one entry is being
judged, that entry's verdict is a fail with code `JUDGE_ERROR`, and the judge
goes on with the next entry; a submission is never left without a verdict.

The first line of every report is `PASS` or the fail code. For a failed command
the report continues with the command and the last 4000 characters of its
output. For `UNTRACED_EXAMPLE` it continues with the missing example IDs; for
`LOCK_BROKEN` with the paths; for `BAD_SETTINGS` with what is wrong in the file.

With `--once` the judge handles the queue it read and exits 0, whatever the
verdicts were. Without it the judge waits `SECONDS` (default 10) and reads the
queue again, for ever.

## C-402  Judging a test target
Serves: J-4
Uses: C-401, R-401, EN-401, G-9

For a queue entry of kind `test` the judge applies the checks for a test target
to the checked-out commit.

On a pass it records the verdict with `locks`: the path and fingerprint of each
of the item's test files at that commit.

## C-403  Judging a build target
Serves: J-4, J-5
Uses: C-401, R-402, EN-401, G-9

For a queue entry of kind `build` the judge applies the checks for a build
target to the checked-out commit. The files it runs are exactly the paths in
`locked` and `regression`; other test files in the commit play no part.
