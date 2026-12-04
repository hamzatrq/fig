# judge: examples for one judge, many projects, and sandboxes

## G-46  The fake sandbox service
Uses: G-45, G-41

The examples use the cast of G-45 and the projects of G-41. "Two shop repositories" are two copies of the shop repository,
given to the board as `file://` addresses.

"The fake sandbox service" stands in for Railway's API on the test machine. It
answers the requests of making sandboxes and running commands in them; for each
sandbox it runs the template commands, then every command, with a shell on the
test machine, and keeps a record of every request and of every byte put on a
command's standard input. `FIG_RAILWAY_API` points at it, `RAILWAY_TOKEN` and
`RAILWAY_ENVIRONMENT_ID` are set, and `FIG_SANDBOX_DIR` names an empty
directory of the test. "The judge runs in sandboxes" means
`fig judge --repo <the shop repository> --sandbox --once` with the runner token.

## E-439  One judge for two projects
Checks: C-406
Uses: G-46

Given the shop spec is published in `main` and in `cafe`, whose `repo`s are two shop repositories, and `C-1.test` is handed in in each at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When `fig judge --workdir W --once` runs with the runner token, `W` an empty directory
Then it prints `C-1.test PASS` twice and exits 0
And `W` holds the clones `W/main` and `W/cafe`, and `C-1.test` is `verified` in both projects

## E-440  A project without a repository
Checks: C-406
Uses: G-46

Given the shop spec is published in `main`, whose `repo` is null, and `ann` handed in `C-1.test` there
When `fig judge --workdir W --once` runs with the runner token
Then it prints `C-1.test FAIL NO_REPO` and the target's `last_report` starts with `NO_REPO`

## E-441  A repository that cannot be cloned is tried again later
Checks: C-406
Uses: G-46

Given `cafe`'s `repo` is `file:///nowhere/cafe` and `oz` handed in `C-1.test` in `cafe`
When `fig judge --workdir W --once` runs with the runner token
Then standard error contains `clone failed: file:///nowhere/cafe, retrying`, `W/cafe` does not exist, and the submission is still in the queue

## E-442  One way to say where the repository is
Checks: C-406
Uses: G-46

Given any board
When `fig judge --workdir W --repo R --once` runs with the runner token
Then it exits 2 with a usage message

## E-443  A build checked in a sandbox
Checks: C-407
Uses: G-46

Given `ann` verified `C-1.test` and `oz` handed in `C-1.build` at a commit whose `fig.toml` has `setup` `["echo prepared > setup.txt"]` and whose code passes the locked tests
When the judge runs in sandboxes
Then it prints `C-1.build PASS`
And the fake service made one sandbox, with the template commands `echo prepared > setup.txt`, ran `test_cmd` on `tests/spec/test_c_1.py` in `FIG_SANDBOX_DIR`, and destroyed the sandbox

## E-444  Failing tests in a sandbox
Checks: C-407
Uses: G-46

Given `ann` verified `C-1.test` and `oz` handed in `C-1.build` at a commit whose code fails the locked tests
When the judge runs in sandboxes
Then it prints `C-1.build FAIL TESTS_FAILED` and the report holds the command and the end of its output
And the sandbox was destroyed

## E-445  Setup that fails
Checks: C-407
Uses: G-46

Given `ann` verified `C-1.test` and `oz` handed in `C-1.build` at a commit whose `fig.toml` has `setup` `["exit 7"]`, so the fake service reports the sandbox `FAILED`
When the judge runs in sandboxes
Then it prints `C-1.build FAIL SETUP_FAILED` and the sandbox was destroyed

## E-446  No secret reaches a sandbox
Checks: C-407
Uses: G-46

Given `FIG_GIT_TOKEN` is `gt-e446-secret`, `RAILWAY_TOKEN` is `rw-e446-secret`, and `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs in sandboxes
Then it prints `C-1.test PASS`
And no template command, variable, command or byte of standard input the fake service received contains the runner token, `gt-e446-secret` or `rw-e446-secret`

## E-447  The sandbox service is away
Checks: C-407
Uses: G-46

Given `ann` handed in `C-1.test` and `FIG_RAILWAY_API` points at an address where nothing answers
When the judge runs in sandboxes
Then standard error contains `sandbox unavailable, retrying`, it exits 2, and the submission is still in the queue

## E-448  Sandboxes need their variables
Checks: C-407
Uses: G-46

Given `RAILWAY_ENVIRONMENT_ID` is not set
When the judge runs in sandboxes
Then it exits 2 with `error: CONFIG: RAILWAY_ENVIRONMENT_ID is not set`

## E-449  A test target checked in a sandbox
Checks: C-407
Uses: G-46

Given `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs in sandboxes
Then it prints `C-1.test PASS` and the locks recorded on the board hold `tests/spec/test_c_1.py` with its fingerprint at that commit
And the fake service ran `collect_cmd` in the sandbox, and the files it was given have no `.git` directory

## E-450  A judge for one repository judges the first project only
Checks: C-406
Uses: G-46

Given the shop spec is published in `main` and in `cafe`, and `C-1.test` is handed in in each at a commit of the shop repository that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs
Then it prints `C-1.test PASS` once, `C-1.test` is `verified` in `main`, and `cafe`'s submission is still in the queue

