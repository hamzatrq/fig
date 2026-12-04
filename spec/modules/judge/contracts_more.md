# judge: verdict codes and times, and checks of code that already exists

## C-408  What a verdict says besides pass or fail
Serves: J-30
Uses: C-401, C-205, C-407, EN-203, EN-401

With every verdict it records, the judge sends two more fields to the board:

| Field | Value |
|---|---|
| `code` | for a fail, the fail code, which is also the first line of its report, such as `TESTS_FAILED` or `COMMIT_NOT_FOUND`; for a pass the field is left out, so `PASS` is never sent as a code |
| `timing` | `{"setup_seconds": <n>, "checks_seconds": <n>, "tests_seconds": <n>}` |

The three times are whole numbers of seconds, rounded down, never below 0:

| Time | What it measures |
|---|---|
| `setup_seconds` | making the sandbox, which runs the `setup` commands, and copying the files into it; 0 when the judge runs without `--sandbox` |
| `checks_seconds` | running the commands in `checks` |
| `tests_seconds` | running `collect_cmd` for a test target, or `test_cmd` on the locked and regression paths for a build target |

A part the judge did not reach, because an earlier check already decided the
verdict or the kind of target has no such part, counts 0. So does every part of
a fail decided before any command ran, such as `COMMIT_NOT_FOUND`,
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

1. fetches once per round with `git fetch --all`, and takes the head of the
   entry's `branch`: the commit `origin/<branch>` names, or, when the
   repository has no remote `origin`, the commit the local branch names;
2. checks that commit out and applies the checks for a build target, with the
   entry's `locked` and `regression`, in a sandbox when the judge runs with
   `--sandbox`;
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
