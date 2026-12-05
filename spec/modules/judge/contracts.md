# judge: contracts

## C-401  Command: run the judge
Serves: J-4, J-20, J-27
Uses: C-204, C-205, EN-206, EN-301, EN-401, R-401, R-402, D-3

`fig judge --repo PATH [--source URL] [--once] [--interval SECONDS]`

It uses `FIG_BOARD_URL` and `FIG_TOKEN` (the runner token) as the client
commands do, with the same exit code for missing configuration. `PATH` must be a
git repository, otherwise the command exits 2; `--source` lets the judge clone
it first.

The judge works in rounds. A round reads the queue and handles its entries in
order. For each entry the judge:

1. makes sure the repository has the commit, running `git fetch --all` once if
   it does not;
2. checks the commit out into a new temporary directory, leaving `PATH`
   untouched;
3. runs the checks for the kind of target, then records the verdict;
4. removes the temporary directory;
5. once the board has recorded the verdict, prints `<target ID> PASS`,
   `<target ID> FAIL <CODE>` or `<target ID> STALE`.

A commit that cannot be found is a fail with code `COMMIT_NOT_FOUND`. When
anything else goes wrong with one entry, its verdict is a fail with code
`JUDGE_ERROR` and the judge goes on; a submission is never left without a
verdict.

The report of a pass or fail starts with the line `PASS` or the fail code. For a
failed command it continues with the command and the last 4000 characters of
its output; for `UNTRACED_EXAMPLE` with the missing example IDs; for
`LOCK_BROKEN` with the paths; for `BAD_SETTINGS` with what is wrong in the file.
A `stale` verdict has the report `Rebase onto <base> and hand in again.`, with
the entry's `base`.

With `--once` the judge does one round and exits 0, whatever the verdicts were.
Without it, it waits `SECONDS` (default 10) after each round and starts the
next, for ever.

The board counts as not reached when it does not answer or answers with an HTTP
status of 500 or higher. A judge started with `--once`
then exits 2 as the client commands do; one started without it writes
`board unreachable, retrying` on standard error and starts the next round after
`SECONDS`. A verdict not recorded is not printed; its submission stays in the
queue and is judged again later.

When recording a verdict is answered 404 or 409, as when a spec change voided
the submission meanwhile, the judge prints nothing for that entry
and goes on. Any other refusal stops the judge with exit code 1 and the refusal
on standard error, as the client commands do.

## C-402  Judging a test target
Serves: J-4, J-42
Uses: C-401, R-401, EN-401, G-9

For a queue entry of kind `test` or `journey` the judge applies the checks for
a test target to the checked-out commit. The item of a journey target is the
journey.

On a pass it records the verdict with `locks`: the path and fingerprint of each
of the item's test files at that commit.

## C-403  Judging a build target
Serves: J-4, J-5
Uses: C-401, R-402, EN-401, G-9

For a queue entry of kind `build` the judge applies the checks for a build
target to the checked-out commit. The files it runs are exactly the paths in
`locked` and `regression`; other test files in the commit play no part.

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
