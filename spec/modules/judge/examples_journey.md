# judge: examples for journey runs and work that is not up to date

## E-1150  A journey test that passes on the head
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge with `tests/spec/test_j_1.py`, a test that passes only when `shop/fee.py` exists, and the head of `main` in the shop repository has `shop/fee.py`
When the judge runs
Then it prints `J-1 journey PASS` and exits 0
And the newest run the board lists for `J-1` has `result` `pass` and the head of `main` as its `commit`

## E-1151  A journey test that fails on the head
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge with `tests/spec/test_j_1.py`, a test that passes only when `shop/fee.py` exists, and the head of `main` in the shop repository has no `shop/fee.py`
When the judge runs
Then it prints `J-1 journey FAIL` and exits 0
And the newest run the board lists for `J-1` has `result` `fail` and a `report` that names `test_cmd`'s command and holds the end of its output

## E-1152  The same head is run once
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge, and the judge already ran `J-1` on the head of `main`
When the judge runs again with nothing new on `main`
Then it prints nothing and the board lists one run for `J-1`

## E-1153  A new commit is run again
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge, the judge already ran `J-1` on the head of `main`, and a new commit was then made on `main` in the shop repository
When the judge runs
Then it prints `J-1 journey PASS` or `J-1 journey FAIL`
And the board lists two runs for `J-1`, the newest with the new commit

## E-1154  A project check that fails fails the run
Checks: C-410
Uses: G-45, G-49

Given the shop repository's `fig.toml` lists the check `test -f LICENSE`, the head of `main` has `shop/fee.py` but no `LICENSE`, the shop spec is published in `main` with the shop flow in the body of `J-1`, and `J-1.test` was verified by the judge with a test that passes only when `shop/fee.py` exists
When the judge runs
Then it prints `J-1 journey FAIL`
And the newest run the board lists for `J-1` has a `report` that names `test -f LICENSE`

## E-1155  Handed-in work is judged before the journeys run
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge with a test that passes only when `shop/fee.py` exists, the head of `main` has `shop/fee.py`, and `ann` handed in `C-1.test` at a commit that has `tests/spec/test_c_1.py` naming `E-1` and `E-2`
When the judge runs
Then it prints `C-1.test PASS` and then `J-1 journey PASS`

## E-1156  A journey run in a sandbox
Checks: C-410
Uses: G-46, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, and `J-1.test` was verified by the judge with `tests/spec/test_j_1.py`, a test that passes only when `shop/fee.py` exists, which the head of `main` has
When the judge runs in sandboxes
Then it prints `J-1 journey PASS`
And the fake service made one sandbox, ran `test_cmd` on `tests/spec/test_j_1.py` in it, and destroyed it

## E-1157  A journey whose test is not locked is not run
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, and `J-1.test` is `ready`
When the judge runs
Then it prints nothing and the board lists no run for `J-1`

## E-1158  A hand-in without the latest pass comes back
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at commit `A` on `main` of the shop repository, which the judge passed, and `oz` then handed in `C-2.test` at commit `B`, made from the commit before `A`, that has `tests/spec/test_c_2.py` naming `E-3`
When the judge runs
Then it prints `C-2.test STALE` and exits 0
And `C-2.test` is `ready` with `attempts` 0, `worker` null and a `last_report` starting `Rebase onto`

## E-1159  A hand-in on top of the latest pass is judged
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at commit `A` on `main` of the shop repository, which the judge passed, and `oz` then handed in `C-2.test` at a commit made on top of `A` that has `tests/spec/test_c_2.py` naming `E-3`
When the judge runs
Then it prints `C-2.test PASS`

## E-1160  Settings that cannot be read come before the latest pass
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at commit `A` on `main` of the shop repository, which the judge passed, and `oz` then handed in `C-2.test` at a commit made from the commit before `A` whose `fig.toml` is the text `[judge` followed by nothing
When the judge runs
Then it prints `C-2.test FAIL BAD_SETTINGS`

## E-1161  The latest pass comes before the locks
Checks: C-401
Uses: G-45

Given the judge passed `C-1.test` at commit `A` and then `C-2.test` at commit `B`, made on top of `A`, both on `main` of the shop repository, and `oz` handed in `C-1.build` at a commit made on top of `A`, not of `B`, that changes the locked test file of `C-1`
When the judge runs
Then it prints `C-1.build STALE`

## E-1162  What a stale verdict sends
Checks: C-401
Uses: G-60

Given `ann` handed in `C-1.test` at commit `A` on `main` of the shop repository, which the judge passed, and `oz` then handed in `C-2.test` at a commit made from the commit before `A`
When the judge runs through the recording proxy
Then the verdict sent has `result` `stale`, `report` `Rebase onto A and hand in again.` with `A` written as the full commit ID, and no field `code`

## E-1163  A journey test is locked like a test
Checks: C-402
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, and `ann` handed in `J-1.test` at a commit that has `tests/spec/test_j_1.py`, a test that can be collected
When the judge runs
Then it prints `J-1.test PASS` and `J-1.test` is `verified`
And the locks recorded on the board hold `tests/spec/test_j_1.py` with its fingerprint at that commit

## E-1165  Two hand-ins in one round
Checks: C-401
Uses: G-45

Given nothing has passed yet, `main` of the shop repository ends with commit `A`, which has `tests/spec/test_c_1.py` naming `E-1` and `E-2`, and commit `B`, made from the commit before `A`, has `tests/spec/test_c_2.py` naming `E-3`
And `ann` handed in `C-1.test` at `A`, and then `oz` handed in `C-2.test` at `B`
When the judge runs, and then runs again
Then the first run prints only `C-1.test PASS`, and `C-2.test`'s submission is still in the queue after it
And the second run prints `C-2.test STALE`

## E-1166  A journey test that was changed fails its run
Checks: C-410
Uses: G-45, G-49

Given the shop spec is published in `main` with the shop flow in the body of `J-1`, `J-1.test` was verified by the judge with `tests/spec/test_j_1.py`, and the head of `main` in the shop repository changes that file so that it passes
When the judge runs
Then it prints `J-1 journey FAIL`
And the newest run the board lists for `J-1` has a `report` starting with `LOCK_BROKEN` that names `tests/spec/test_j_1.py`

## E-1167  A latest pass that left the branch is not asked for
Checks: C-401
Uses: G-45

Given `ann` handed in `C-1.test` at commit `A` on `main` of the shop repository, which the judge passed, then `main` was reset to the commit before `A`, and `oz` handed in `C-2.test` at a commit made on top of `main` that has `tests/spec/test_c_2.py` naming `E-3`
When the judge runs
Then it prints `C-2.test PASS`
