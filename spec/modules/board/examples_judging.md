# board: examples for handing in and verdicts

## G-43  A good commit ID
Uses: G-40

The cast of G-40 is used. A "good commit ID"
is any 40 lower-case hex characters.

## E-230  Handing in a claimed target
Checks: C-203
Uses: G-43

Given `ann` holds `C-1.test`
When `ann` hands it in with a good commit ID
Then the answer is 200, the target is `submitted` with `attempts` 1 and that `commit`
And the submission has `status` `pending`, `worker` `ann` and `target` `C-1.test`

## E-231  A commit ID in the wrong form is refused
Checks: C-203
Uses: G-43

Given `ann` holds `C-1.test`
When `ann` hands it in with commit `abc123`
Then the answer is 400 `BAD_COMMIT` and the target is still `claimed` with `attempts` 0

## E-232  Handing in what is not yours
Checks: C-203
Uses: G-43

Given `ann` holds `C-1.test`
When `oz` hands in `C-1.test`, then `C-2.test`, then `C-9.test`, each with a good commit ID
Then the answers are 409 `NOT_YOUR_CLAIM`, 409 `INVALID_STATE` and 404 `UNKNOWN_TARGET`

## E-233  Handing in after the lease ran out is refused
Checks: C-203
Uses: G-43

Given `ann` holds `C-1.test`
When 61 minutes pass and `ann` hands it in with a good commit ID
Then the answer is 409 `INVALID_STATE` and the target is `ready` with `worker` null

## E-234  Disputing a build target opens a card with two options
Checks: C-203
Uses: G-43

Given `ann` verified `C-1.test` and `oz` holds `C-1.build`
When `oz` hands it in with dispute `test_place expects fee 7 but the fee table gives 5 for a standard order`
Then the answer is 200, the target is `escalated` with `attempts` 0
And the card has `kind` `escalation`, `status` `open`, `target` `C-1.build`, `worker` `oz`, `recommended` `resume`
And its option keys are `resume` and `reopen_tests`, its `detail` is the dispute text and its `question` contains `C-1.build`

## E-235  Disputing a test target offers only a retry
Checks: C-203
Uses: G-43

Given `ann` holds `C-1.test`
When `ann` hands it in with dispute `example E-1 contradicts the lifecycle: a draft order cannot be cancelled`
Then the card's only option key is `resume`

## E-240  The queue lists pending submissions, oldest first
Checks: C-204
Uses: G-43

Given `ann` handed in `C-1.test` and then `oz` handed in `C-2.test`
When the runner reads the queue
Then it has two entries, for `C-1.test` and then `C-2.test`
And the first has `item` `C-1`, `kind` `test`, `module` `orders`, the commit `ann` gave, `examples` `E-1`, `E-2`, and empty `locked` and `regression`

## E-241  A build entry carries the locks to respect
Checks: C-204
Uses: G-43

Given `ann` verified `C-1.test` with locks `{"tests/spec/test_c_1.py": "aaa"}` and `C-2.test` with locks `{"tests/spec/test_c_2.py": "bbb"}`, `oz` verified `C-1.build`, and `oz` handed in `C-2.build`
When the runner reads the queue
Then the one entry has `locked` `{"tests/spec/test_c_2.py": "bbb"}` and `regression` `{"tests/spec/test_c_1.py": "aaa"}`

## E-242  The queue is for the runner only and empties as verdicts arrive
Checks: C-204
Uses: G-43

Given `ann` handed in `C-1.test`
When a worker token reads the queue
Then the answer is 403 `FORBIDDEN`
And after the runner records a verdict for the submission, the runner's queue is empty

## E-250  A pass on a test target verifies it and unblocks the build
Checks: C-205
Uses: G-43

Given `ann` handed in `C-1.test`
When the runner records a pass with locks `{"tests/spec/test_c_1.py": "aaa"}`
Then the answer is 200, the target is `verified` with `worker` `ann`, `unblocked` is `C-1.build` and `card` is null
And `C-1.build` is `ready`

## E-251  A fail below the budget puts the target back
Checks: C-205
Uses: G-43

Given `ann` handed in `C-1.test`
When the runner records a fail with report `NO_TESTS`
Then the target is `ready` with `attempts` 1, `worker` null and `last_report` `NO_TESTS`
And `unblocked` is empty and `card` is null

## E-252  The third fail escalates
Checks: C-205
Uses: G-43

Given `C-1.test` was handed in and failed twice
When it is claimed, handed in and failed a third time with report `third report`
Then the target is `escalated` with `attempts` 3
And `card` has `kind` `escalation`, `status` `open`, `detail` `third report`, a `question` containing `C-1.test` and the single option key `resume`
And claiming `C-1.test` by name is answered 409 `NOT_READY`

## E-253  Verdicts that are refused
Checks: C-205
Uses: G-43

Given `ann` handed in `C-1.test` as submission N
When the runner records a pass for N without `locks`; a worker token records a pass for N with locks; the runner records a verdict for submission 999; and the runner records a fail for N twice
Then the answers are 400 `LOCKS_REQUIRED`, 403 `FORBIDDEN`, 404 `UNKNOWN_SUBMISSION`, then 200 and 409 `INVALID_STATE`
And `C-1.test` was never `verified`

## E-254  A build becomes ready only when all it depends on is verified
Checks: C-205
Uses: G-43

Given `ann` verified `C-1.test` and `S-1.test` but not `C-2.test`, and `oz` handed in `C-1.build`
When the runner records a pass
Then `unblocked` is `S-1.build`
And `C-2.build` is still `blocked`

## E-255  A spec change voids a submission that was waiting
Checks: C-205
Uses: G-43

Given `ann` handed in `C-1.test` as submission N
When the author publishes the spec with one word changed in the body of `C-1`, and the runner then records a pass for N with locks
Then the answer is 409 `INVALID_STATE` and `C-1.test` is `ready` with `attempts` 0

## E-256  Only the end of a long report is kept
Checks: C-205
Uses: G-43

Given `ann` handed in `C-1.test`
When the runner records a fail whose report is 25000 characters long
Then the target's `last_report` is the last 20000 characters of it

## E-285  Before the judge has checked in
Checks: C-214
Uses: G-43

Given a board with the shop spec published at 10:00
When `ann` claims `C-1.test` and hands it in at 10:05 and the owner reads `/api/judge` at 10:06
Then the answer is 200 with `now` `2026-12-03T10:06:00Z`, `seen_at` null and `waiting_since` `2026-12-03T10:05:00Z`

## E-286  Reading the queue and recording verdicts count as checking in
Checks: C-214
Uses: G-43

Given `ann` handed in `C-1.test` at 10:05
When the runner reads the queue at 10:07, a worker reads `/api/status` and the runner reads `/api/judge` at 10:08, and the runner records a pass for it at 10:09
Then `/api/judge` read at 10:07 has `seen_at` `2026-12-03T10:07:00Z`
And read at 10:08 it still has `seen_at` `2026-12-03T10:07:00Z`
And read at 10:09 it has `seen_at` `2026-12-03T10:09:00Z` and `waiting_since` null

## E-287  Who may ask
Checks: C-214
Uses: G-43

Given a board with the shop spec published
When `/api/judge` is read with each of the four tokens and without a token
Then the four answers are 200 and the last is 401 `UNAUTHORIZED`

## E-288  A refused verdict still counts, a void submission does not wait
Checks: C-214
Uses: G-43

Given `ann` handed in `C-1.test` at 10:05 and the author published the spec with one word changed in the body of `C-1` at 10:06
When the runner records a pass for that submission at 10:07 and is refused
Then `/api/judge` read at 10:07 has `seen_at` `2026-12-03T10:07:00Z` and `waiting_since` null
