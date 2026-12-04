# judge: examples for verdict codes and times, and baseline checks

## G-60  The recording proxy
Uses: G-45, G-41, G-46

The examples use the cast of G-45, the projects of G-41
and the fake sandbox service of G-46.

"The recording proxy" stands at the address the judge is given as
`FIG_BOARD_URL`. It passes every request on to the board and every answer back
unchanged, and keeps each request's method, path and JSON body. "The verdict
sent" is the body of the judge's `POST /api/verdicts`; "the result sent" the
body of its `POST /api/baseline/...`.

In the baseline examples `cafe` was made with `origin` `code`, so it is in
`adopting`; its `repo` is the `file://` address of a copy of the shop
repository, its `branch` is `main`, and the shop spec is published in it.
`C-1.test` was verified in `cafe` by the judge with a test file that fails until
the file `shop/fee.py` exists. "The judge runs for every project" means
`fig judge --workdir W --once` with the runner token, `W` an empty directory.

## E-451  A failed build sends its code
Checks: C-408
Uses: G-60

Given `C-1.test` was verified by the judge with a test file that fails until `shop/fee.py` exists, and `oz` handed in `C-1.build` at a commit without it
When the judge runs through the recording proxy
Then it prints `C-1.build FAIL TESTS_FAILED`
And the verdict sent has `code` `TESTS_FAILED` and a `timing` whose `setup_seconds` is 0

## E-452  A pass sends no code
Checks: C-408
Uses: G-60

Given `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs through the recording proxy
Then it prints `C-1.test PASS`
And the verdict sent has no field `code`, and its `timing` has `setup_seconds` 0 and `checks_seconds` 0

## E-453  Time spent on checks and on tests
Checks: C-408
Uses: G-60

Given the shop repository's `fig.toml` lists the check `sleep 2`, `C-1.test` was verified by the judge with a test file that waits 3 seconds and then passes when `shop/fee.py` exists, and `oz` handed in `C-1.build` at a commit that adds `shop/fee.py`
When the judge runs through the recording proxy
Then it prints `C-1.build PASS`
And the verdict sent has `checks_seconds` 2 and `tests_seconds` at least 3

## E-454  A fail decided before any command ran
Checks: C-408
Uses: G-60

Given `ann` handed in `C-1.test` with a good commit ID that is not in the shop repository
When the judge runs through the recording proxy
Then it prints `C-1.test FAIL COMMIT_NOT_FOUND`
And the verdict sent has `code` `COMMIT_NOT_FOUND` and `timing` `{"setup_seconds": 0, "checks_seconds": 0, "tests_seconds": 0}`

## E-455  Checks that are not reached take no time
Checks: C-408
Uses: G-60

Given the shop repository's `fig.toml` lists the check `sleep 2`, `C-1.test` was verified by the judge, and `oz` handed in `C-1.build` at a commit that changes the locked test file
When the judge runs through the recording proxy
Then it prints `C-1.build FAIL LOCK_BROKEN`
And the verdict sent has `checks_seconds` 0 and `tests_seconds` 0

## E-456  Setup time in a sandbox
Checks: C-408
Uses: G-60

Given `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2` and whose `fig.toml` has `setup` `["sleep 2"]`
When the judge runs in sandboxes through the recording proxy
Then it prints `C-1.test PASS`
And the verdict sent has `setup_seconds` at least 2

## E-457  Existing code that passes its tests
Checks: C-409
Uses: G-60

Given the head of `main` in `cafe`'s repository has `shop/fee.py` and nothing is handed in
When the judge runs for every project
Then it prints `C-1.build baseline PASS` and exits 0
And `C-1.build` is `verified` in `cafe` and its `commit` is the head of `main`

## E-458  Existing code that fails its tests
Checks: C-409
Uses: G-60

Given the head of `main` in `cafe`'s repository has no `shop/fee.py` and nothing is handed in
When the judge runs for every project through the recording proxy
Then it prints `C-1.build baseline FAIL TESTS_FAILED`
And the result sent has `result` `fail`, `commit` the head of `main`, `code` `TESTS_FAILED`, a `report` starting with `TESTS_FAILED` and a `timing`
And `C-1.build` is `escalated` with an open card of kind `disagreement` about it

## E-459  Handed-in work comes first
Checks: C-409
Uses: G-60

Given the head of `main` in `cafe`'s repository has `shop/fee.py`, and `oz` handed in `C-2.test` in `cafe` at a commit that has `tests/spec/test_c_2.py` naming `E-3`
When the judge runs for every project, and then runs again with the same `W`
Then the first run prints only `C-2.test PASS` and `C-1.build` is still `ready`
And the second run prints `C-1.build baseline PASS`

## E-460  The newest commit of the branch is checked
Checks: C-409
Uses: G-60

Given `W/cafe` is a clone of `cafe`'s repository made while the head of `main` had no `shop/fee.py`, and a commit adding `shop/fee.py` was made on `main` in `cafe`'s repository since
When `fig judge --workdir W --once` runs with the runner token
Then it prints `C-1.build baseline PASS` and `C-1.build`'s `commit` is the new commit

## E-461  A branch that is not there
Checks: C-409
Uses: G-60

Given `cafe`'s `branch` is `release`, which its repository does not have
When the judge runs for every project
Then it prints nothing, exits 0, and its standard error has a line starting `C-1.build baseline not checked:`
And `C-1.build` is still `ready` in `cafe`

## E-462  Existing code checked in a sandbox
Checks: C-409
Uses: G-60

Given the head of `main` in `cafe`'s repository has `shop/fee.py`
When `fig judge --workdir W --sandbox --once` runs with the runner token
Then it prints `C-1.build baseline PASS`
And the fake service made one sandbox, ran `test_cmd` on `tests/spec/test_c_1.py` in it, and destroyed it

## E-463  A judge for one repository leaves other projects alone
Checks: C-409
Uses: G-60

Given the head of `main` in `cafe`'s repository has `shop/fee.py`, and `main`, the first project, is in `building`
When the judge runs
Then it prints nothing and `C-1.build` is still `ready` in `cafe`
