# judge: contracts

## C-401  Command: run the judge
Serves: J-4, J-27
Uses: C-204, C-205, EN-206, EN-301, EN-401, D-3

`fig judge --repo PATH [--source URL] [--once] [--interval SECONDS]`

Uses `FIG_BOARD_URL` and `FIG_TOKEN` (the runner token) as the client commands
do, with the same exit code for missing configuration. `PATH` must be a git
repository, otherwise the command exits 2; the option `--source`, which lets the
judge clone the repository first, is described in its own contract.
When the board refuses a request the judge stops with exit code 1 and the
refusal on standard error, as the client commands do. When the board cannot be
reached the judge exits 2 as they do. A judge running as a long-lived service
handles both differently, as its own contract says.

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

## C-405  The judge outlasts the board
Serves: J-27
Uses: C-401, C-205

This contract replaces what C-401 says about a refused verdict and an
unreachable board.

The board counts as not reached when it does not answer or answers with an HTTP
status of 500 or higher, as it does while it restarts.

A judge started without `--once` does not stop when the board cannot be reached:
it writes `board unreachable, retrying` on standard error, waits `SECONDS` and
reads the queue again. A judge started with `--once` exits 2 as the client
commands do.

A verdict is printed only after the board has recorded it. A verdict that could
not be recorded because the board cannot be reached is not printed; its
submission stays in the queue and is judged again later.

When recording a verdict is answered 404 or 409, for example because a spec
change voided the submission while it was being judged, the judge prints nothing
for that entry and goes on with the next one. Any other refusal stops the judge
as C-401 says.

## C-404  The judge fetches its own repository
Serves: J-27
Uses: C-401

`fig judge --repo PATH --source URL [--once] [--interval SECONDS]`

When `--source` is given and `PATH` does not exist or is an empty directory, the
judge first clones `URL` into `PATH`, then works as it does without the option.
When `PATH` is already a git repository no clone is made, so a judge restarted
with the same command reuses its earlier clone. When `PATH` exists, is not empty
and is not a git repository, the command exits 2.

When the clone fails the command exits 2 with `error: CLONE: <URL>` on standard
error, and does not leave behind a `PATH` directory it created.

The judge reads the variable `FIG_GIT_TOKEN` from its environment only, never
from a settings file. When it is set, every git command of the judge that reaches
a remote whose address starts with `https://` or `http://`, the clone and every
later fetch, with or without `--source`, authenticates with HTTP basic
authentication: user name `x-access-token`, the token as password. The token
never appears in any file under `PATH`, in a command line argument, in anything
the judge prints, or in a report.
