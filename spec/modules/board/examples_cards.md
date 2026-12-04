# board: examples for questions, cards and reading

## G-42  A simple question
Uses: G-40

The cast of G-40 is used. "A simple question"
has the text `Which fee applies to gift orders?`, options `a` "Standard fee" and
`b` "No fee", and recommends `a`.

## E-260  A blocking question parks the target
Checks: C-206
Uses: G-42

Given `ann` holds `C-1.test`
When `ann` asks a simple question about `C-1.test` with `blocking` true
Then the answer is 201 with `questions_used` 1 and `question_budget` 20
And the card has `kind` `question`, `status` `open`, `blocking` true, `worker` `ann`, `answer` null
And `C-1.test` is `waiting`

## E-261  A question that does not block leaves the target claimed
Checks: C-206
Uses: G-42

Given `ann` holds `C-1.test`
When `ann` asks a simple question about `C-1.test` without `blocking`
Then the card is `open` and `C-1.test` is still `claimed`

## E-262  Past the budget the board answers with the recommendation
Checks: C-206
Uses: G-42

Given a board with `question_budget` 1 where `ann` holds `C-1.test` and has already asked one question that does not block
When `ann` asks a simple question about `C-1.test` with `blocking` true
Then the answer is 201 with `questions_used` 1
And the card has `kind` `assumption`, `status` `answered`, `answer` `a` and `answered_by` `budget`
And `C-1.test` is still `claimed`

## E-263  Questions that are refused for their form
Checks: C-206
Uses: G-42

Given `ann` holds `C-1.test`
When `ann` asks a question with one option; one whose `recommended` is not an option key; one whose text is 501 characters long; and one with `blocking` true and no target
Then each answer is 400 `BAD_QUESTION` and the board has no cards

## E-264  Questions about a target the worker does not hold
Checks: C-206
Uses: G-42

Given `ann` holds `C-1.test`
When `oz` asks a simple question about `C-1.test`, and then about `C-9.test`
Then the answers are 409 `NOT_YOUR_CLAIM` and 404 `UNKNOWN_TARGET`

## E-265  A waiting target does not lose its worker
Checks: C-206
Uses: G-42

Given `ann` asked a blocking question about `C-1.test`
When 3 hours pass and `ann` claims without naming a target
Then the target is `C-1.test` in state `waiting` with `worker` `ann`

## E-270  Listing cards
Checks: C-207
Uses: G-42

Given a board with two question cards of which the owner answered the first
When a worker token reads `/api/cards`, then with `?status=open`, then with `?status=bogus`
Then the first answer lists both cards in order of `id`, the second lists only the second card, and the third is 400 `BAD_REQUEST`

## E-271  Reading one card
Checks: C-207
Uses: G-42

Given a board with one question card
When a worker token reads that card by its ID, and then card 999
Then the first answer is 200 with the card and the second is 404 `UNKNOWN_CARD`

## E-280  Answering a blocking question lets the worker continue
Checks: C-208
Uses: G-42

Given `ann` asked a blocking simple question about `C-1.test`
When 30 minutes pass and the owner answers the card with option `b` and note `gifts ship free`
Then the card is `answered` with `answer` `b`, `note` `gifts ship free`, `answered_by` `owner` and an `answered_at`
And `C-1.test` is `claimed` by `ann` with a lease ending 60 minutes after the answer

## E-281  Trying again after an escalation
Checks: C-208
Uses: G-42

Given `C-1.test` is `escalated` after three fails
When the owner answers its card with `resume` and note `use the sample order`
Then `C-1.test` is `ready` with `attempts` 0
And the next claim of `C-1.test` has a `feedback` entry containing `use the sample order`

## E-282  Having the tests rewritten
Checks: C-208
Uses: G-42

Given `ann` verified `C-1.test` and `oz` disputed `C-1.build`
When the owner answers the card with `reopen_tests` and note `fee for standard is 5`
Then `C-1.build` is `blocked` with `attempts` 0
And `C-1.test` is `ready` with `attempts` 0 and `worker` null
And the next claim of `C-1.test` has a `feedback` entry containing `fee for standard is 5`

## E-283  Answers that are refused
Checks: C-208
Uses: G-42

Given a board with one open question card and one assumption card
When the owner answers card 999; answers the question card with option `zzz`; a worker token answers the question card with `a`; the owner answers the question card with `a` twice; and the owner answers the assumption card with `a`
Then the answers are 404 `UNKNOWN_CARD`, 400 `BAD_OPTION`, 403 `FORBIDDEN`, then 200 and 409 `ALREADY_ANSWERED`, and 409 `ALREADY_ANSWERED`

## E-284  A card about a target that has moved on
Checks: C-208
Uses: G-42

Given `C-1.test` is `escalated`, and the author then published the spec with one word changed in the body of `C-1`
When the owner answers the escalation card with `resume`
Then the answer is 200 and the card is `answered`
And `C-1.test` is `ready`, as it was before the answer

## E-290  Status before any spec
Checks: C-209
Uses: G-42

Given a fresh board
When the owner reads the status
Then `revision` is null, `journeys` and `recent` are empty, `items_total` is 0 and every count in `counts` is 0

## E-291  Status of a freshly published spec
Checks: C-209
Uses: G-42

Given a board with the shop spec published as `r1`
When the owner reads the status
Then `revision` is `r1`, `counts` has `ready` 3 and `blocked` 3, `items_total` is 3 and `items_verified` is 0
And `journeys` are `J-1`, `J-2`, `J-3`; `J-1` has items `C-1` and `S-1`; `J-2` has items `C-2` and `S-1`
And `J-3` has `status` `later` and the item `C-3` with `test` null and `build` null
And `cards_open` is 0 and `question_budget` is 20

## E-292  Verified items are counted and recent activity is newest first
Checks: C-209
Uses: G-42

Given `ann` verified `C-1.test` and `oz` then verified `C-1.build`
When the owner reads the status
Then `items_verified` is 1 and `J-1` has `items_verified` 1 and `items_total` 2
And the first entry of `recent` has `kind` `passed` and `target` `C-1.build`

## E-295  Listing and filtering targets
Checks: C-210
Uses: G-42

Given a board with the shop spec published and `ann` holding `C-1.test`
When a worker token reads `/api/targets`, then with `?state=ready`, `?module=other`, and `?worker=ann&state=claimed`
Then the first lists `C-1.test`, `C-1.build`, `C-2.test`, `C-2.build`, `S-1.test`, `S-1.build` in that order
And the others list `C-2.test` and `S-1.test`; nothing; and `C-1.test`

## E-297  Reading a buildable item
Checks: C-211
Uses: G-42

Given a board with the shop spec published
When the owner reads `/api/items/C-1`
Then `item` has `id` `C-1`, `kind` `contract` and `module` `orders`
And `examples` are `E-1` and `E-2`, each with `title` and `body`
And `used_by` is `C-2`, `S-1`, `E-1`, `E-2` and `targets` is `{"test": "ready", "build": "blocked"}`

## E-298  Reading other items
Checks: C-211
Uses: G-42

Given a board with the shop spec published
When the owner reads `/api/items/EN-1`, `/api/items/C-3` and `/api/items/C-99`
Then the first has `targets` null and `used_by` `L-1`, `R-1`, `C-1`, `C-3`; the second has `targets` null; the third is 404 `UNKNOWN_ITEM`

## E-300  The public endpoints need no token
Checks: C-212
Uses: G-42

Given a fresh board
When `/healthz` and `/` are read without a token
Then the first answers 200 `{"ok": true}` and the second answers 200 with content type `text/html`

## E-301  Everything else needs a known token
Checks: C-212
Uses: G-42

Given a fresh board
When `/api/status` is read without a token, and then with the token `wrong`
Then both answers are 401 with `error` `UNAUTHORIZED` and a `message`

## E-302  Requests in the wrong form
Checks: C-212
Uses: G-42

Given a board with the shop spec published
When a worker token posts to `/api/claims` a body that is a JSON list; a body without `worker`; and a body whose `worker` is `ann smith`
Then each answer is 400 `BAD_REQUEST`

## E-305  The board starts from its environment
Checks: C-213
Uses: G-42

Given the four token variables are set to different values and `FIG_DB` names a file in an empty directory
When `fig board serve --port <a free port>` is started
Then `/healthz` on that port answers 200 and `/api/status` with the owner token answers 200

## E-306  A missing token stops the start
Checks: C-213
Uses: G-42

Given `FIG_RUNNER_TOKEN` is not set and the other three tokens are
When `fig board serve` is run
Then it exits with code 2 and standard error names `FIG_RUNNER_TOKEN`

## E-307  State survives a restart
Checks: C-213
Uses: G-42

Given a board started with `fig board serve` that had the shop spec published as `r1` and was then stopped
When the board is started again with the same `FIG_DB`
Then its status has `revision` `r1` and it lists six targets

## E-293  Items under a journey are in natural order across files
Checks: C-209
Uses: G-42

Given the shop spec with one more file, `modules/admin/screens.md`, holding a screen `S-2` that serves `J-1` and an example `E-5` that checks `S-2`
When the author publishes it and the owner reads the status
Then the items of `J-1` are `C-1`, `S-1`, `S-2` in that order, although `S-2` is in a file that comes first by path
