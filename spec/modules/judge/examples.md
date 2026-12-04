# judge: examples

## G-45  The judge examples' cast
Uses: G-48, G-40

The examples use the shop spec and the cast of G-40, and
"the shop repository": a git repository whose `fig.toml` sets `test_dir` to
`tests/spec` and whose commits the examples describe. "The judge runs" means
`fig judge --repo <the shop repository> --once` with the runner token.

## E-401  The judge empties the queue and exits
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs
Then it prints `C-1.test PASS` and exits 0
And the board shows `C-1.test` `verified` and the runner's queue is empty
And the working files of the shop repository are unchanged and no extra checkout of it is left behind

## E-402  An empty queue
Checks: C-401
Uses: G-45

Given a running board with the shop spec published and nothing handed in
When the judge runs
Then it prints nothing and exits 0

## E-403  A commit the repository does not have
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` with a good commit ID that is not in the shop repository
When the judge runs
Then it prints `C-1.test FAIL COMMIT_NOT_FOUND` and exits 0
And the target's `last_report` starts with `COMMIT_NOT_FOUND`

## E-404  Starting without what it needs
Checks: C-401
Uses: G-45

Given a directory that is not a git repository
When `fig judge --repo <that directory> --once` runs with the runner token, and then the judge runs on the shop repository without `FIG_TOKEN`
Then both exit with code 2

## E-405  The judge needs the runner token
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test`
When the judge runs with the worker token
Then the exit code is 1 and `C-1.test` is still `submitted`

## E-410  Tests that name every example are locked
Checks: C-402
Uses: G-45

Given `ann` handed in `C-1.test` at a commit with `tests/spec/test_c_1.py` naming `E-1` and `tests/spec/test_c_1_fees.py` naming `E-2`
When the judge runs
Then `C-1.test` is `verified`
And when `oz` later hands in `C-1.build`, the queue entry's `locked` has exactly those two paths, each with the fingerprint git reports for it at `ann`'s commit

## E-411  No test files
Checks: C-402
Uses: G-45

Given `ann` handed in `C-1.test` at a commit whose `tests/spec` holds only `test_c_10.py`
When the judge runs
Then it prints `C-1.test FAIL NO_TESTS` and the target is `ready` with `attempts` 1

## E-412  An example nobody tests
Checks: C-402
Uses: G-45

Given `ann` handed in `C-1.test` at a commit whose only test file for `C-1` names `E-1` and `E-20` but not `E-2`
When the judge runs
Then it prints `C-1.test FAIL UNTRACED_EXAMPLE`
And the target's `last_report` has the first line `UNTRACED_EXAMPLE` and names `E-2`

## E-413  Tests that cannot be loaded
Checks: C-402
Uses: G-45

Given the shop repository's `collect_cmd` is `python -m pytest --collect-only -q {files}` and `ann` handed in `C-1.test` at a commit whose test file names `E-1` and `E-2` but is not valid Python
When the judge runs
Then it prints `C-1.test FAIL COLLECT_FAILED`

## E-414  Settings that cannot be read fail the test target
Checks: C-402
Uses: G-45

Given `ann` handed in `C-1.test` at a commit whose test file names `E-1` and `E-2` and whose `fig.toml` is the text `[judge` followed by nothing
When the judge runs
Then it prints `C-1.test FAIL BAD_SETTINGS` and exits 0
And the target's `last_report` has the first line `BAD_SETTINGS`
And when `oz` then hands in a commit that repairs `fig.toml` and the judge runs again, it prints `C-1.test PASS`

## E-420  A build that passes its locked tests
Checks: C-403
Uses: G-45

Given `C-1.test` was verified by the judge with a test file that fails until the file `shop/fee.py` exists, and `oz` handed in `C-1.build` at a later commit that adds `shop/fee.py`
When the judge runs
Then it prints `C-1.build PASS` and the board shows `C-1.build` `verified`

## E-421  A build that fails its tests
Checks: C-403
Uses: G-45

Given `C-1.test` was verified by the judge with a test file that fails until `shop/fee.py` exists, and `oz` handed in `C-1.build` at a commit without it
When the judge runs
Then it prints `C-1.build FAIL TESTS_FAILED`
And the target's `last_report` has the first line `TESTS_FAILED` and contains output of the test command

## E-422  A build that edits a locked test
Checks: C-403
Uses: G-45

Given `C-1.test` was verified by the judge, and `oz` handed in `C-1.build` at a commit that changes the locked test file so that it passes
When the judge runs
Then it prints `C-1.build FAIL LOCK_BROKEN`
And the target's `last_report` names the path of the changed file

## E-423  A build that breaks an item verified earlier
Checks: C-403
Uses: G-45

Given the judge verified `C-1.test`, `C-1.build` and `C-2.test`, and `oz` handed in `C-2.build` at a commit where the tests of `C-2` pass but `shop/fee.py` was removed so the tests of `C-1` fail
When the judge runs
Then it prints `C-2.build FAIL REGRESSION_FAILED`

## E-424  A project check that fails
Checks: C-403
Uses: G-45

Given the shop repository's `fig.toml` lists the check `test -f LICENSE`, `C-1.test` was verified by the judge, and `oz` handed in `C-1.build` at a commit whose tests pass but which has no `LICENSE` file
When the judge runs
Then it prints `C-1.build FAIL CHECK_FAILED`

## E-425  Test files that are not locked play no part
Checks: C-403
Uses: G-45

Given `C-1.test` was verified by the judge with one test file, and `oz` handed in `C-1.build` at a commit that makes it pass and adds a failing `tests/spec/test_c_1_extra.py`
When the judge runs
Then it prints `C-1.build PASS`

## E-426  Settings that cannot be read fail the build target
Checks: C-403
Uses: G-45

Given `C-1.test` was verified by the judge, and `oz` handed in `C-1.build` at a commit whose `fig.toml` sets `checks` to the number `5`
When the judge runs
Then it prints `C-1.build FAIL BAD_SETTINGS`

## E-430  Starting from an empty directory
Checks: C-404
Uses: G-45

Given `ann` handed in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When `fig judge --repo <a directory that does not exist yet> --source <the shop repository's path> --once` runs with the runner token
Then it prints `C-1.test PASS` and exits 0
And the directory is now a git repository that has that commit

## E-431  A repository that is already there
Checks: C-404
Uses: G-45

Given `ann` handed in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2` and a clone of the shop repository in a directory `R`
When `fig judge --repo R --source <a path where nothing exists> --once` runs with the runner token
Then it prints `C-1.test PASS` and exits 0

## E-432  A directory with other files in it
Checks: C-404
Uses: G-45

Given a directory that holds only a file `notes.txt`
When `fig judge --repo <that directory> --source <the shop repository's path> --once` runs with the runner token
Then it exits 2
And the directory still holds only `notes.txt`

## E-433  A clone that fails
Checks: C-404
Uses: G-45

Given a path `P` where nothing exists and a directory `D` that is not a git repository
When `fig judge --repo P --source D --once` runs with the runner token
Then it exits 2 with `error: CLONE: D` on standard error, where `D` is the path as given
And nothing exists at `P`

## E-434  A private repository is cloned with the read token, which is not kept
Checks: C-404
Uses: G-45

Given `ann` handed in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
And a local HTTP server that serves the shop repository to git at an `http://` address only to requests with basic authentication `x-access-token` and `tok-e434-secret`
When `fig judge --repo <a directory that does not exist yet> --source <that address> --once` runs with the runner token and `FIG_GIT_TOKEN` set to `tok-e434-secret`
Then it prints `C-1.test PASS`
And `tok-e434-secret` appears in none of the files under that directory, in neither its standard output nor its standard error, and not in the target's `last_report`
And the same command with `FIG_GIT_TOKEN` not set exits 2 with `error: CLONE: <that address>`

## E-435  The judge waits for a board that is away
Checks: C-401
Uses: G-45

Given a judge started without `--once`, with `--interval 1`, on the shop repository and a board address where nothing answers yet
When 3 seconds later a board starts at that address with the shop spec published and `ann` hands in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
Then within 30 seconds the judge prints `C-1.test PASS` and is still running
And its standard error contains `board unreachable, retrying`

## E-436  With --once an unreachable board is an error
Checks: C-401
Uses: G-45

Given a board address where nothing answers
When the judge runs on the shop repository with `--once`
Then it exits 2 with a line starting `error: UNREACHABLE:` on standard error

## E-437  A server error is the board being away, not a refusal
Checks: C-401
Uses: G-45

Given a judge started without `--once`, with `--interval 1`, on the shop repository, whose board address answers every request with HTTP status 502 for its first 3 seconds
When after that a board with the shop spec published answers at that address and `ann` hands in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
Then within 30 seconds the judge prints `C-1.test PASS` and is still running
And its standard error contains `board unreachable, retrying`

## E-438  A verdict the board no longer wants
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`, and the author published the spec with one word changed in the body of `C-1` after the judge read the queue and before it recorded the verdict
When the judge records the verdict and is answered 409
Then it prints nothing for `C-1.test`, and with `--once` exits 0
