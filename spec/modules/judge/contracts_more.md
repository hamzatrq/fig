# judge: verdict codes and times, and checks of code that already exists

## C-408  What a verdict says besides pass or fail
Serves: J-30
Uses: C-401, C-205, C-407, EN-203, EN-401

With every verdict it records, the judge sends two more fields to the board:

| Field | Value |
|---|---|
| `code` | for a fail, the fail code, which is also the first line of its report, such as `TESTS_FAILED` or `COMMIT_NOT_FOUND`; for a pass or a `stale` verdict the field is left out, so `PASS` is never sent as a code |
| `timing` | `{"setup_seconds": <n>, "checks_seconds": <n>, "tests_seconds": <n>}` |

The three times are whole numbers of seconds, rounded down, never below 0:

| Time | What it measures |
|---|---|
| `setup_seconds` | making the sandbox, which runs the `setup` commands, and copying the files into it; 0 when the judge runs without `--sandbox` |
| `checks_seconds` | running the commands in `checks` |
| `tests_seconds` | running `collect_cmd` for a test target, or `test_cmd` on the locked and regression paths for a build target |

A part the judge did not reach, because an earlier check already decided the
verdict or the kind of target has no such part, counts 0. So does every part of
a verdict decided before any command ran, such as `stale`, `COMMIT_NOT_FOUND`,
`BAD_SETTINGS` or `NO_REPO`.

## C-409  Checking code that already exists
Serves: J-37
Uses: C-401, C-406, C-407, C-408, C-215, C-240, R-402, EN-401

While a project is being adopted its build targets are checked against the code
as it is, on the head of the project's branch, instead of being handed to
workers.

Each time the judge has read the queue and found it empty, it reads
`GET /api/baseline` and handles its entries in order. A judge started with
`--repo` handles only the entries of the first project, as for the queue; one
started with `--workdir` uses the repository `DIR/<project>`, cloning it first
as it does for the queue. For each entry it:

1. takes the head of the project's branch, fetching once per round;
2. checks that commit out and applies the checks for a build target, with the
   entry's `locked` and `regression`, in a sandbox when the judge runs with
   `--sandbox`; a baseline entry has no `base`, so it is never stale;
3. sends `POST /api/baseline/<target>?project=<project>` with
   `{"result": "pass" or "fail", "commit": <the head>, "report": <report>, "code": <code>, "timing": <timing>}`,
   where report, code and timing are as for a verdict;
4. once the board has recorded it, prints `<target ID> baseline PASS` or
   `<target ID> baseline FAIL <CODE>`.

When the branch is not in the repository, the project has no `repo` under
`--workdir`, the sandbox could not be made, or anything else goes wrong, the
judge sends nothing for that entry, writes
`<target ID> baseline not checked: <reason>` on standard error and goes on with
the next; the entry is offered again later. A clone that fails, a sandbox
service that is away and an unreachable board are handled as they are for the
queue. A result answered 404 or 409 is not printed; any other refusal stops the
judge with exit code 1.

With `--once` the judge handles the baseline entries only when the queue it read
was empty, then exits 0.

## C-410  Journey runs on the latest code
Serves: J-42
Uses: C-401, C-406, C-407, C-409, C-215, C-247, EN-401

In each round, after the queue entries and before any baseline entries, the
judge runs the locked journey tests on the head of each project's branch.

The projects are those `GET /api/projects` lists: only the first one for a judge
started with `--repo`, every one with a `repo` for a judge started with
`--workdir`, which uses and clones `DIR/<project>` as it does for the queue. For
each project the judge reads `GET /api/journey-tests?project=<project>` and
takes the head of the project's branch. Every
journey whose `last_commit` is not that head needs a run; when none does, the
project is done for the round.

Otherwise the judge checks the head out once and, as it would for a build
target there, in a sandbox when it runs with `--sandbox`, runs the commands in
`checks`. Then, for each journey that needs a run, in order, it compares the
journey's `locks` with the head: when a locked path is missing there or has
another fingerprint, the run fails with a report starting `LOCK_BROKEN` and
naming the paths, and `test_cmd` is not run for it. Otherwise it runs
`test_cmd` on the paths of the journey's `locks`. A run passes when every one
of these commands exited 0, and fails otherwise. Each journey gets one run per
round.

For each run the judge sends `POST /api/journey-runs?project=<project>` with
`{"journey": <ID>, "commit": <the head>, "result": "pass" or "fail", "report": <report>}`.
The report is the first failed command and the last 4000 characters of its
output, or for a pass the last 4000 characters of the output of `test_cmd`.
Once the board has recorded the run, the judge prints `<journey ID> journey PASS`
or `<journey ID> journey FAIL`.

When the branch is not in the repository, the sandbox could not be made, or
anything else goes wrong, the judge sends nothing for those journeys, writes
`<journey ID> journey not run: <reason>` on standard error for each, and tries
again in the next round. A clone that fails, a sandbox service that is away and
an unreachable board are handled as they are for the queue. A run answered 404
or 409 is not printed; any other refusal stops the judge with exit code 1.
