# board: examples for adopting existing code

## G-52  The adopting project in examples
Uses: G-40, G-41

The cast of G-40 and G-41 is used. "The
adopting project `cafe`" is the project `cafe` made by the owner with `origin`
`code`, with the shop spec published in it as `r1`; every item of the shop spec
is in the module `orders`. "The runner passes T" means the runner posts
`/api/baseline/T?project=cafe` with `result` `pass`, a good commit ID and the
report `3 passed`; "the runner fails T" the same with `result` `fail` and the
report `test_fee: expected 5, got 7`. A good commit ID is any 40 lower-case hex
characters.

## E-850  A project starts from an idea or from code
Checks: C-215
Uses: G-52

Given a fresh board, with the clock at 09:00
When the owner makes `cafe` with `origin` `idea`, `tea` with `origin` `code`, and `shop` with `origin` `other`
Then `cafe` has `origin` `idea`, `paused` false, `stage` `discover` and `stages` `[{"stage": "discover", "started_at": "2026-12-03T09:00:00Z", "ended_at": null}]`
And `tea` has `origin` `code` and `stage` `adopting`
And making `shop` is 400 `BAD_REQUEST`

## E-852  No worker gets a build target during adoption
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test`
When `oz` claims `C-1.build` by name, and then claims without naming a target
Then the first answer is 409 `ADOPTING`
And the second claims `C-2.test`

## E-853  The baseline lists the build targets of adopting projects
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test`, and `main` with the shop spec published, where `ann` verified `C-1.test`
When the runner reads `/api/baseline`, and a worker token reads it
Then the first answer holds one entry: `project` `cafe`, `repo` `https://github.com/acme/cafe`, `branch` `main`, `target` `C-1.build`, `locked` the locks of `cafe`'s `C-1.test`, and `regression` `{}`
And the second answer is 403 `FORBIDDEN`

## E-854  A baseline pass verifies the build target
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test`, `C-2.test` and `S-1.test`
When the runner passes `C-1.build`
Then the answer is 200 with `card` null and `unblocked` `["C-2.build", "S-1.build"]`
And `C-1.build` is `verified` with `worker` `baseline`, `vendor` `fig`, `attempts` 1, the commit ID as `commit` and `last_report` `3 passed`

## E-855  A baseline fail opens a disagreement
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test`
When the runner fails `C-1.build`
Then `C-1.build` is `escalated` with `worker` `baseline` and `last_report` `test_fee: expected 5, got 7`
And `card` has `kind` `disagreement`, `status` `open`, `target` `C-1.build`, `worker` `baseline`, `blocking` true, `question` `The existing code fails the tests of C-1. Which is right?` and `detail` `test_fee: expected 5, got 7`
And its options are `after_adoption` "The spec is right: change the code after adoption" and `change_spec` "The code is right: change the spec", with `recommended` `change_spec`
And `cafe`'s status's `recent` holds an entry of kind `disagreed`

## E-856  Baseline results that are refused
Checks: C-240
Uses: G-52

Given the adopting project `cafe`, where `ann` verified `C-1.test`, and `main` with the shop spec published, where `ann` verified `C-1.test`
When the runner passes `C-1.build` of `main`; passes `C-2.build`, `C-1.test` and `C-9.build` of `cafe`; posts a pass for `C-1.build` of `cafe` with commit `abc123`; and a worker token passes it
Then the answers are 409 `NOT_ADOPTING`, 409 `NOT_READY`, 409 `NOT_READY`, 404 `UNKNOWN_TARGET`, 400 `BAD_COMMIT` and 403 `FORBIDDEN`
And `C-1.build` of `cafe` is still `ready`

## E-858  The owner says the spec is right
Checks: C-208
Uses: G-52

Given the adopting project `cafe`, where the runner failed `C-1.build` and card 1 is its disagreement
When the owner answers card 1 with `after_adoption` and note `Charge no fee on gifts`
Then the answer is 200 with card 1 `answered`, `target` `C-1.build` still `escalated`, and `report` null

## E-859  The owner says the code is right
Checks: C-208
Uses: G-52

Given the adopting project `cafe`, where the runner failed `C-1.build` and card 1 is its disagreement
When the owner answers card 1 with `change_spec`
Then `C-1.build` is still `escalated`
And `report` is `open` with `kind` `correction`, `title` `The code disagrees with C-1`, `text` `test_fee: expected 5, got 7`, `by` `owner` and `source` `{"type": "disagreement", "id": 1}`
And `cafe`'s `/api/reports` lists that report

## E-861  Listing the ways in
Checks: C-239
Uses: G-52

Given the adopting project `cafe`, with the clock at 10:00
When `cafe`'s overseer posts the ways `GET /api/orders`, kind `endpoint`, area `orders`, item `C-1`, and `/orders`, kind `page`, area `orders`, without an item; and at 11:00 posts `GET /api/orders` again with item `C-2`
Then the last answer lists `/orders` with `item` null, then `GET /api/orders` with `item` `C-2` and `created_at` `2026-12-03T10:00:00Z`

## E-862  Ways in that are refused, and removing one
Checks: C-239
Uses: G-52

Given the adopting project `cafe` with the ways in `/orders` and `GET /api/orders`
When `cafe`'s worker token posts a way of kind `screen`; two ways with the key `/cart`; a way with area `Orders`; removes the way `nope`; the runner posts a valid way; and `cafe`'s author removes `/orders`
Then the answers are 400 `BAD_REQUEST` three times, 404 `UNKNOWN_WAY`, 403 `FORBIDDEN`, and 200 with only `GET /api/orders`

## E-863  What still keeps adoption open
Checks: C-239
Uses: G-52

Given the adopting project `cafe` with every test target verified; the runner passed `C-1.build`, failed `C-2.build` and has not checked `S-1.build`; and the ways in `GET /api/orders` with item `C-1` and `/orders` without an item
When a worker token reads `/api/adoption?project=cafe`
Then `stage` is `adopting`, `areas` is `[{"area": "orders", "build_targets": 3, "verified": 1, "settled": 1, "share": 0.33, "adopted": false}]`, `disagreements_open` is 1 and `ready` is false
And `missing` is `["Way in /orders is not specced.", "Area orders has 1 of 3 build targets settled.", "Disagreements open: 1."]`

## E-864  A project that is not adopting is never ready
Checks: C-239
Uses: G-52

Given `main` with the shop spec published and no way in
When the owner reads `/api/adoption`, and then posts `/api/adoption/finish`
Then `ready` is false and `missing` is `["The project is not in adoption.", "No way in is listed.", "Area orders has 0 of 3 build targets settled."]`
And the second answer is 409 `NOT_READY` with that `missing`, and `main` is still in `building`

## E-865  Finishing adoption frees the work
Checks: C-239
Uses: G-52

Given the adopting project `cafe` with every test target verified, the ways in `GET /api/orders` with item `C-1` and `/orders` with item `S-1`, the runner passed `C-1.build` and `S-1.build`, and failed `C-2.build`, whose disagreement the owner answered `after_adoption` with note `Charge no fee on gifts`
When `cafe`'s overseer posts `/api/adoption/finish`, the owner reads `/api/adoption?project=cafe`, and the owner posts `/api/adoption/finish?project=cafe`
Then the first answer is 403 `FORBIDDEN`, and the second has `ready` true, `missing` `[]`, and `share` 1 and `adopted` true for `orders`
And the third is 200 with `stage` `building` and `resumed` `["C-2.build"]`
And `C-2.build` is `ready` with `attempts` 0, and `cafe`'s status's `recent` holds an entry of kind `adopted`
And when `oz` claims `C-2.build` in `cafe` its `feedback` has an entry containing `Charge no fee on gifts`
