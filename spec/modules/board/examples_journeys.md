# board: examples for journey targets, journey runs and the latest verified work

## E-1120  Publishing makes a target for each journey with a flow
Checks: C-201
Uses: G-40, G-49

Given a fresh board
When the author publishes, as `r1`, the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`
Then `created` is `J-1.test`, `J-2.test`, `C-1.test`, `C-1.build`, `C-2.test`, `C-2.build`, `S-1.test`, `S-1.build`
And `J-1.test` and `J-2.test` are `ready`, with `kind` `journey` and no `deps`

## E-1121  A journey target is written and verified like a test target
Checks: C-205
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
When `gem` claims `J-1.test` by name and hands it in with a good commit ID, and the runner records a pass without `locks`, then with `locks` `{"tests/spec/test_j_1.py": "f1"}`
Then the claim answers `J-1.test` `claimed` by `gem`
And the first verdict is 400 `LOCKS_REQUIRED` and the second 200, with `J-1.test` `verified`

## E-1122  A journey's locks never join a regression run
Checks: C-204
Uses: G-40, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `J-1.test` with locks `{"tests/spec/test_j_1.py": "f1"}`, and `C-1.test` and `C-2.test`; `oz` verified `C-1.build`
When `oz` claims `C-2.build` and hands it in, and the runner reads the queue
Then the entry for `C-2.build` has `locked` the locks of `C-2.test` and `regression` the locks of `C-1.test` only
And no entry of the queue holds `tests/spec/test_j_1.py`

## E-1123  A pass becomes the project's base
Checks: C-205
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
When `ann` hands in `C-1.test` with the good commit ID A, the runner reads the queue, records a pass with locks, and `oz` claims `C-2.test` and hands it in with the good commit ID B, and the runner reads the queue again
Then the first queue's entry has `base` null
And the second queue's entry has `base` A, and the owner's list of projects shows `main` with `base` A

## E-1124  A stale hand-in goes back to ready at no cost
Checks: C-205
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `C-1.test` with the good commit ID A; `oz` claimed `C-2.test` and handed it in with the good commit ID B
When the runner records the result `stale` with the report `Rebase onto A and hand in again.`
Then the answer is 200 with `card` null and `unblocked` empty, and its `submission` has `status` `void`
And `C-2.test` is `ready` with `worker` null, `attempts` 0, `commit` B and `last_report` `Rebase onto A and hand in again.`
And the status's `recent` starts with an entry of kind `stale`, and the queue is empty

## E-1125  Stale results that are refused
Checks: C-205
Uses: G-40, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`; `oz` verified `C-2.test`, and then `ann` handed in `C-1.test` as submission 2
When the runner records `stale` for submission 2 without a `report`; then with a report, twice
Then the answers are 400 `BAD_REQUEST`, 200 and 409 `INVALID_STATE`

## E-1126  A baseline pass leaves the base alone
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test` with the good commit ID A
When the runner passes `C-1.build` with the good commit ID B
Then the owner's list of projects shows `cafe` with `base` A

## E-1127  A stale hand-in while its worker holds another target
Checks: C-205
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `C-1.test` with the good commit ID A; `oz` handed in `C-2.test` with the good commit ID B and then claimed `C-1.build`
When the runner records `stale` for `oz`'s hand-in, and `gem` claims `C-2.test` by name
Then `C-1.build` is still `claimed` by `oz`
And `gem`'s claim answers `C-2.test` `claimed` by `gem` with `commit` B

## E-1128  Two hand-ins judged in one round
Checks: C-205
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` handed in `C-1.test` with the good commit ID A as submission 1, and `oz` handed in `C-2.test` with the good commit ID B as submission 2
When the runner reads the queue; records a pass with locks and `base` null for submission 1, then for submission 2; and reads the queue again
Then both entries of the first queue have `base` null
And the first verdict answers 200 and the second 409 `BASE_MOVED`, with `C-2.test` still `submitted`
And the second queue holds only the entry for `C-2.test`, with `base` A

## E-1129  No stale verdict before the first pass
Checks: C-205
Uses: G-40, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`, and `ann` handed in `C-1.test` as submission 1
When the runner records `stale` for submission 1 with the report `Rebase.`
Then the answer is 409 `NO_BASE`, and `C-1.test` is still `submitted`

## E-1130  The journey tests the judge runs
Checks: C-247
Uses: G-40, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `J-1.test` with locks `{"tests/spec/test_j_1_more.py": "f2", "tests/spec/test_j_1.py": "f1"}`
When the runner reads `/api/journey-tests`, and a worker token reads it
Then the first answer is `{"journeys": [{"journey": "J-1", "files": ["tests/spec/test_j_1.py", "tests/spec/test_j_1_more.py"], "locks": {"tests/spec/test_j_1.py": "f1", "tests/spec/test_j_1_more.py": "f2"}, "last_commit": null}]}`
And the second is 403 `FORBIDDEN`

## E-1131  Recording a journey run
Checks: C-247
Uses: G-40, G-43, G-49, G-50

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`, and `ann` verified `J-1.test`
When at 10:00 the runner posts a run of `J-1` on the good commit ID A with `result` `pass` and `report` `3 passed`
Then the answer is 201 with `report` null and run `id` 1, `journey` `J-1`, `commit` A, `result` `pass`, `report` `3 passed` and `at` `2026-12-03T10:00:00Z`
And `/api/journey-tests` shows `J-1` with `last_commit` A

## E-1132  Runs that are refused
Checks: C-247
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`, and `ann` verified `J-1.test`
When the runner posts a run of `J-2`; of `J-9`; of `J-1` with commit `abc123`; of `J-1` with `result` `maybe`; and a worker token posts a valid run of `J-1`
Then the answers are 409 `NOT_LOCKED`, 409 `NOT_LOCKED`, 400 `BAD_COMMIT`, 400 `BAD_REQUEST` and 403 `FORBIDDEN`

## E-1133  Reading runs page by page
Checks: C-247
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`; `ann` verified `J-1.test`; and the runner posted runs 1, 2 and 3 of `J-1`, the last with a report of 5000 characters
When a worker token reads `/api/journey-runs?journey=J-1&size=2`, then `/api/journey-runs?size=0`
Then the first answer holds runs 3 and 2, with `pages` 2 and `total` 3, and run 3's `report` is the last 4000 characters of its report
And the second answer is 400 `BAD_REQUEST`

## E-1134  A journey that fails once its items are built becomes a report
Checks: C-247
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `J-1.test`, `C-1.test` and `S-1.test`, and `oz` verified `C-1.build` and `S-1.build`
When the runner posts a run of `J-1` with `result` `fail` and `report` `step 2: Place order answered 500`
Then the answer's `report` is `open` with `kind` `bug`, `title` `J-1 fails end to end`, `text` `step 2: Place order answered 500`, `by` `runner` and `source` `{"type": "journey", "id": "J-1"}`

## E-1135  No report while the items are not all built
Checks: C-247
Uses: G-40, G-43, G-49

Given the same as `E-1134`, except that `S-1.build` is not verified
When the runner posts a run of `J-1` with `result` `fail`
Then the answer's `report` is null and `main`'s `/api/reports` has `total` 0

## E-1136  A journey reports again only after it passed
Checks: C-247
Uses: G-40, G-43, G-49

Given the same as `E-1134`, where the runner's failing run of `J-1` opened report 1
When the runner posts another failing run of `J-1`; the overseer declines report 1 with `reason` `Flaky`; and the runner posts a failing run, a passing run and a failing run
Then the answers of the second and third runs have `report` null, as has the passing run's
And the last run's answer has a new `open` report from `J-1`

## E-1140  Journey test states in the status
Checks: C-209
Uses: G-40, G-43, G-49, G-50

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
When the owner reads the status; then after `ann` verified `J-1.test`; then after the runner's failing runs of `J-1` at 10:00 on A and at 11:00 on B; then after its passing run at 12:00 on C
Then `J-1`'s `test` is first `{"state": "unwritten", "commit": null, "at": null, "since": null}`, and `J-3`'s `test` has `state` `none`
And then `J-1`'s `test` has `state` `not_run`
And then `state` `failing`, `commit` B, `at` `2026-12-03T11:00:00Z` and `since` `2026-12-03T10:00:00Z`
And then `state` `passing`, `commit` C and `since` null, and `done` is false

## E-1141  A journey is done when its test passes and its items are verified
Checks: C-209
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`
And `ann` verified `J-1.test`, `C-1.test` and `S-1.test`; `oz` verified `C-1.build`; and the runner posted a passing run of `J-1`
When the owner reads the status, and again after `oz` verified `S-1.build`
Then `J-1` first has `done` false, and then `done` true

## E-1142  Journey runs show in the activity when the result changes
Checks: C-209
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`, and `ann` verified `J-1.test`
When the runner posts runs of `J-1` with the results `pass`, `pass`, `fail`, `fail` and `pass`, and the owner reads the status
Then the entries of `recent` of the kinds `journey_passed` and `journey_failed` are, newest first, `journey_passed` with text `J-1 passed end to end.`, `journey_failed` with text `J-1 failed end to end.`, and `journey_passed`

## E-1143  A changed journey starts its test over
Checks: C-209
Uses: G-40, G-43, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` the flow with the one row `1 | shopper | Cancels the order | C-2 | -`, published in `main`; `ann` verified `J-1.test`; and the runner posted a passing run of `J-1`
When the author publishes the same spec with one word changed in the body of `J-1`, and later `ann` verifies `J-1.test` again
Then `J-1`'s `test` has `state` `unwritten` after the publish, and `not_run` after the second verification
