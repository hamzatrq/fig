# board: examples for publishing and claiming

## G-40  The board examples' cast
Uses: G-48

The cast used in all board examples:

- "the shop spec" is the small clean spec of G-48: its
  targets are `C-1.test`, `C-1.build`, `C-2.test`, `C-2.build`, `S-1.test` and
  `S-1.build`; `C-2.build` and `S-1.build` each depend on `C-1.build`.
- Workers `ann` and `amy` have vendor `anthropic`, `oz` has vendor `openai`,
  `gem` has vendor `google`.
- "W verifies T" means: W claims T by name, hands it in, and the runner records
  a pass (with locks for a test target).
- A fresh board has default settings and no spec.

## E-201  The first publish creates the targets
Checks: C-201
Uses: G-40

Given a fresh board
When the author publishes the shop spec with revision `r1`
Then the answer is 200 with `items` 16, `unchanged` 0, empty `changed` and `removed`
And `created` is `C-1.test`, `C-1.build`, `C-2.test`, `C-2.build`, `S-1.test`, `S-1.build`
And the three test targets are `ready` and the three build targets are `blocked`

## E-202  A spec with findings is refused and changes nothing
Checks: C-201
Uses: G-40

Given a board with the shop spec published as `r1`
When the author publishes the shop spec with `EN-9` added to the `Uses` of `C-1` as `r2`
Then the answer is 422 with `error` `SPEC_INVALID` and a `DANGLING_LINK` finding in `findings`
And the board's revision is still `r1`

## E-203  Publishing the same spec again touches nothing
Checks: C-201
Uses: G-40

Given a board with the shop spec published as `r1` and `C-1.test` claimed by `ann`
When the author publishes the same files as `r2`
Then `unchanged` is 6 and `created`, `changed` and `removed` are empty
And `C-1.test` is still `claimed` by `ann` and the board's revision is `r2`

## E-204  An edit resets only the targets whose packet changed
Checks: C-201
Uses: G-40

Given a board with the shop spec published, where `ann` verified `C-1.test` and `C-2.test`
When the author publishes the spec with one word changed in the body of `C-2`
Then `changed` is `C-2.test`, `C-2.build` and `unchanged` is 4
And `C-1.test` is still `verified`
And `C-2.test` is `ready` with `attempts` 0 and `worker` null

## E-205  Removing an item removes its targets
Checks: C-201
Uses: G-40

Given a board with the shop spec published
When the author publishes the spec without `S-1` and without `E-4`
Then `removed` is `S-1.test`, `S-1.build` and the board lists four targets

## E-206  Only the author and the owner may publish
Checks: C-201
Uses: G-40

Given a fresh board
When the shop spec is published with the worker token, and again with no token
Then the first answer is 403 `FORBIDDEN` and the second is 401 `UNAUTHORIZED`
And publishing with the owner token is answered 200

## E-207  Limits sent with the spec are applied
Checks: C-201
Uses: G-40

Given a fresh board
When the author publishes the shop spec with `limits` holding `item_words` 5
Then the answer is 422 and `findings` holds an `ITEM_TOO_LONG` finding

## E-210  A claim returns a target, its packet and a reminder
Checks: C-202
Uses: G-40

Given a board with the shop spec published
When `ann` claims without naming a target
Then the target is `C-1.test` in state `claimed` with `worker` `ann`, `vendor` `anthropic` and `attempts` 0
And `lease_expires_at` is 60 minutes after the time of the request
And `packet` has `item` `C-1` and the same `hash` as the target's `input_hash`
And `reminder` contains `C-1.test` and `feedback` is empty

## E-211  Asking again returns the same target and renews the lease
Checks: C-202
Uses: G-40

Given `ann` holds `C-1.test`
When 10 minutes pass and `ann` claims again without naming a target
Then the target is `C-1.test` again
And `lease_expires_at` is 60 minutes after the second request

## E-212  A worker holding a target cannot take another
Checks: C-202
Uses: G-40

Given `ann` holds `C-1.test`
When `ann` claims `C-2.test` by name
Then the answer is 409 `ALREADY_HOLDING` and `C-2.test` is still `ready`

## E-213  Naming a target that cannot be claimed
Checks: C-202
Uses: G-40

Given a board with the shop spec published and `ann` holding `C-1.test`
When `oz` claims `C-9.test`, then `C-1.build`, then `C-1.test`, each by name
Then the answers are 404 `UNKNOWN_TARGET`, 409 `NOT_READY` and 409 `NOT_READY`

## E-214  Build targets are handed out before test targets
Checks: C-202
Uses: G-40

Given `ann` verified `C-1.test`
When `oz` claims without naming a target
Then the target is `C-1.build`

## E-215  A build is refused to the vendor that wrote its tests
Checks: C-202
Uses: G-40

Given `ann` verified `C-1.test`
When `amy` claims `C-1.build` by name
Then the answer is 409 `VENDOR_CONFLICT`
And when `amy` then claims without naming a target, the target is `C-2.test`

## E-216  The vendor rule can be switched off
Checks: C-202
Uses: G-40

Given a board with `require_different_vendor` false, where `ann` verified `C-1.test`
When `amy` claims without naming a target
Then the target is `C-1.build`

## E-217  Only one build per module is in flight
Checks: C-202
Uses: G-40

Given `ann` verified all three test targets, `oz` verified `C-1.build`, and `oz` then claimed `C-2.build`
When `gem` claims `S-1.build` by name
Then the answer is 409 `MODULE_BUSY`
And when `gem` claims without naming a target the answer is 200 with `target` null

## E-218  An expired lease frees the target
Checks: C-202
Uses: G-40

Given `ann` holds `C-1.test`
When 61 minutes pass and `oz` claims without naming a target
Then the target is `C-1.test` with `worker` `oz`

## E-219  Nothing to claim
Checks: C-202
Uses: G-40

Given a fresh board
When `ann` claims without naming a target
Then the answer is 200 with `target` null and `in_progress` 0

## E-221  Nothing yet while others work, then nothing for this vendor
Checks: C-202
Uses: G-40

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test`, and `oz` claimed `C-1.build`
When `amy` claims without naming a target
Then the answer is 200 with `target` null and `in_progress` 1
And after `oz` hands `C-1.build` in, `amy`'s claim again has `target` null and `in_progress` 1
And after the runner records a pass for it, `amy`'s claim has `target` null and `in_progress` 0, while `C-2.build` and `S-1.build` are `ready`

## E-222  A lapsed claim and a question to the owner are not in progress
Checks: C-202
Uses: G-40

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test`, and `oz` claimed `C-1.build` at 10:00
When the clock is at 11:01 and `amy` claims without naming a target
Then the answer has `target` null and `in_progress` 0, and `C-1.build` is `ready`
And when instead `oz` asks a blocking question about `C-1.build` at 10:05 and `amy` claims at 10:06, the answer has `target` null and `in_progress` 0

## E-220  Feedback from a failed attempt comes with the next claim
Checks: C-202
Uses: G-40

Given `ann` handed in `C-1.test` and the runner recorded a fail with report `COLLECT_FAILED: syntax error`
When `oz` claims `C-1.test` by name
Then `feedback` has one entry and it contains `COLLECT_FAILED: syntax error`
And the target has `attempts` 1
