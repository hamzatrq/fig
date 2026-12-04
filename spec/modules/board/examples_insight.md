# board: examples for seeing how the work goes

## G-50  The board clock in examples
Uses: G-40, G-41, G-42

The cast of G-40 and G-41 is used. The
board's clock is a fake clock; a time without a date is on 2026-12-03, in UTC.
"Published at 10:00" means the author published the shop spec in `main` at
that time. "A simple question" is G-42.

## E-800  The history of one target
Checks: C-223
Uses: G-50

Given the shop spec was published at 10:00, `ann` claimed `C-1.test` at 10:05 and handed it in at 10:20, and the runner recorded a fail at 10:30
When the owner reads `/api/history?target=C-1.test`
Then the answer has four entries, oldest first
And the first has `event` `dependencies verified`, `from` `blocked`, `to` `ready`, `at` `2026-12-03T10:00:00Z` and `worker` and `vendor` null
And the second has `event` `claim`, `from` `ready`, `to` `claimed`, `at` `2026-12-03T10:05:00Z`, `worker` `ann` and `vendor` `anthropic`
And the third has `event` `submit`, `to` `submitted` and `worker` `ann`
And the fourth has `event` `verdict fail`, `from` `submitted`, `to` `ready`, `at` `2026-12-03T10:30:00Z`, `worker` `ann` and `vendor` `anthropic`

## E-801  An expired lease is in the history
Checks: C-223
Uses: G-50

Given the shop spec was published at 10:00 and `ann` claimed `C-1.test` at 10:00
When the clock is at 11:01 and a worker token reads `/api/history?target=C-1.test`
Then the last entry has `event` `lease expired`, `from` `claimed`, `to` `ready`, `at` `2026-12-03T11:01:00Z` and `worker` `ann`

## E-802  History of a removed target, of the project, and refusals
Checks: C-223
Uses: G-50

Given the shop spec was published at 10:00 and published again without `S-1` and `E-4` at 10:10
When a worker token reads `/api/history?target=S-1.test`, then `/api/history?target=C-9.test`, then `/api/history`; and the runner reads `/api/history`
Then the first answer has one entry, `dependencies verified` at `2026-12-03T10:00:00Z`
And the second is 404 `UNKNOWN_TARGET`
And the third has three entries, all `dependencies verified`, for `C-1.test`, `C-2.test` and `S-1.test` in that order
And the runner is refused with 403 `FORBIDDEN`

## E-803  Targets verified per day and by vendor
Checks: C-224
Uses: G-50

Given the shop spec was published on 2026-12-01 at 09:00; `ann` verified `C-1.test` on 2026-12-01; `ann` verified `C-2.test` and `oz` verified `C-1.build` on 2026-12-02
When the owner reads `/api/progress?days=7` on 2026-12-03 at 12:00
Then `days` has 7 entries with the dates 2026-11-27 to 2026-12-03 in that order
And 2026-11-27 has `verified` 0, `by_vendor` `{"anthropic": 0, "openai": 0}` and `total_verified` 0
And 2026-12-01 has `verified` 1, `by_vendor` `{"anthropic": 1, "openai": 0}` and `total_verified` 1
And 2026-12-02 has `verified` 2, `by_vendor` `{"anthropic": 1, "openai": 1}` and `total_verified` 3
And 2026-12-03 has `verified` 0 and `total_verified` 3
And `targets_total` is 6 and `targets_verified` is 3

## E-804  When the rest is likely to be done
Checks: C-224
Uses: G-50

Given the shop spec was published on 2026-12-01; `ann` verified `C-1.test` on 2026-12-01; `ann` verified `C-2.test` and `oz` verified `C-1.build` on 2026-12-02
When the owner reads `/api/progress` on 2026-12-03 at 12:00
Then `days` has 14 entries, the last dated 2026-12-03
And `pace` is `{"per_day": 0.4, "days_left": 7, "likely": "2026-12-10", "earliest": "2026-12-09", "latest": "2026-12-13"}`

## E-805  No pace without recent work, and a wrong window
Checks: C-224
Uses: G-50

Given the shop spec was published on 2026-11-20 and `ann` verified `C-1.test` on 2026-11-21
When the owner reads `/api/progress` on 2026-12-03, and then `/api/progress?days=10`
Then the first answer has `pace` with all five fields null, and the entry for 2026-11-21 has `verified` 1
And the second is 400 `BAD_REQUEST`

## E-806  Cycle times from ready to verified
Checks: C-224
Uses: G-50

Given the shop spec was published at 10:00; `ann` verified `C-1.test` at 11:30, `C-2.test` at 13:00 and `S-1.test` at 14:12
When the owner reads `/api/progress` at 15:00
Then the `cycle` entry for 2026-12-03 is `{"date": "2026-12-03", "median_hours": 3.0, "p90_hours": 4.2, "count": 3}`
And the entry for 2026-12-02 has `count` 0 and `median_hours` and `p90_hours` null

## E-807  A failed attempt starts the cycle again
Checks: C-224
Uses: G-50

Given the shop spec was published at 10:00, `ann` handed in `C-1.test` and the runner recorded a fail at 11:00
When `ann` verifies `C-1.test` at 12:00 and the owner reads `/api/progress`
Then the `cycle` entry for 2026-12-03 has `count` 1 and `median_hours` 1.0

## E-808  First tries per vendor and attempts used
Checks: C-225
Uses: G-50

Given the shop spec is published; `ann` verified `C-1.test` on its first attempt; `oz` handed in `C-2.test`, the runner recorded a fail, and `oz` claimed it again, handed it in and the runner recorded a pass
When the owner reads `/api/quality`
Then `first_try` is `{"anthropic": {"handed_in": 1, "first_try": 1}, "openai": {"handed_in": 1, "first_try": 0}}`
And `attempts` is `{"1": 1, "2": 1, "3": 0}` and `escalated` is 0

## E-809  Questions and drafts
Checks: C-225
Uses: G-50

Given `ann` asked a blocking simple question about `C-1.test` at 10:00, which is card 1; the overseer drafted card 1 with option `b`; the owner answered it with `b` at 10:30; `ann` asked a simple question that does not block at 11:00, card 2, and the owner answered it with `a` at 11:50
When the owner reads `/api/quality`
Then `questions` is `{"asked": 2, "by_owner": 2, "by_overseer": 0, "assumptions": 0, "median_wait_minutes": 30, "drafted": 1, "drafts_kept": 1}`

## E-810  Figures per module
Checks: C-225
Uses: G-50

Given the shop spec was published at 10:00 and `ann` claimed `C-1.test` at 10:00, handed it in at 10:45, and the runner recorded a pass at 11:00
When the owner reads `/api/quality` at 12:00
Then `modules` is `[{"module": "orders", "targets": 6, "verified": 1, "first_try_rate": 1.0, "median_hours": 1.0, "agent_hours": 0.8}]`
And on a fresh board the answer has `first_try` `{}` and `modules` `[]`

## E-811  Where the time went
Checks: C-226
Uses: G-50

Given the shop spec was published at 10:00, `ann` claimed `C-1.test` at 10:00 and handed it in at 11:00, and the runner recorded a pass at 11:30
When the owner reads `/api/blockers?days=1` at 12:00
Then `days` is 1 and `stages` is, in order: `worker` with `hours` 4.5, `agent` 1.0, `judge` 0.5 and `owner` 0.0, each with `hours_before` 0.0
And reading `/api/blockers?days=0` is 400 `BAD_REQUEST`

## E-812  Setup time and failures by code
Checks: C-226
Uses: G-50

Given `ann` handed in `C-1.test` and the runner recorded a fail with `code` `TESTS_FAILED` and `timing` `{"setup_seconds": 40, "checks_seconds": 12, "tests_seconds": 95}`; `ann` claimed it again and handed it in, and the runner recorded a fail with `timing` `{"setup_seconds": 20, "checks_seconds": 0, "tests_seconds": 30}` and no `code`
When the owner reads `/api/blockers`
Then `setup` is `{"verdicts": 2, "setup_seconds": 60, "checks_seconds": 12, "tests_seconds": 125}`
And `failures` is `{"TESTS_FAILED": 1, "none": 1}`

## E-813  Blockers ranked by what they hold back, and the longest chain
Checks: C-226
Uses: G-50

Given the shop spec was published at 10:00 and nothing has been claimed
When the owner reads `/api/blockers` at 11:00
Then `blockers` lists `C-1.test` with `holds` 3, `C-1.build` with 2, `C-2.test` with 1 and `S-1.test` with 1, in that order
And `C-1.test` has `state` `ready`, `worker` null and `since` `2026-12-03T10:00:00Z`, and `C-1.build` has `state` `blocked` and `since` null
And `chain` is `C-1.test`, `C-1.build`, `C-2.build`
And once every target is verified, `blockers` and `chain` are empty

## E-814  Builds waiting for a vendor
Checks: C-226
Uses: G-50

Given the shop spec is published, `ann` verified `C-1.test` and `oz` verified `C-2.test`
When the owner reads `/api/blockers`
Then `builds_waiting` is `{"anthropic": 1}`

## E-815  The activity page by page
Checks: C-227
Uses: G-50

Given a fresh board where the owner paused and resumed `main` 12 times and then paused it once more
When a worker token reads `/api/activity?size=10&page=3`, then `/api/activity`, then `/api/activity?kind=continued`, then `/api/activity?page=4&size=10`
Then the first answer has 5 entries, `page` 3, `pages` 3 and `total` 25
And the second has 20 entries, the first of kind `paused`, and `pages` 2
And the third has `total` 12 and only entries of kind `continued`
And the fourth has no entries and `total` 25

## E-816  Activity filtered by target, and refusals
Checks: C-227
Uses: G-50

Given the shop spec is published, `ann` claimed `C-1.test` and then `oz` claimed `C-2.test`
When the owner reads `/api/activity?target=C-1.test`; then with `?kind=bogus`, `?size=101` and `?page=0`
Then the first answer's entries all have `target` `C-1.test` and the first has kind `claimed`
And the other three are 400 `BAD_REQUEST`

## E-817  The overview of every project
Checks: C-241
Uses: G-50

Given the shop spec was published in `main` on 2026-12-01, `ann` verified `C-1.test` on 2026-12-02 and `C-2.test` on 2026-12-03 at 09:00, `oz` asked a simple question without a target, and the board has the project `cafe` with nothing published
When the owner reads `/api/overview` on 2026-12-03 at 12:00
Then `projects` holds `main` and then `cafe`, each with its whole project
And `main` has `targets_total` 6, `targets_verified` 2, `verified_today` 1, `cards_open` 1, `likely` `2026-12-17` and `cumulative` of twelve 0s followed by 1 and 2
And `cafe` has `targets_total` 0, `targets_verified` 0, `verified_today` 0, `cards_open` 0, `likely` null and `cumulative` of fourteen 0s
And `cards_open` is 1 and `judge` has `seen_at` `2026-12-03T09:00:00Z` and `waiting_since` null

## E-818  Only the owner sees the overview
Checks: C-241
Uses: G-50

Given a board with the project `cafe`
When `cafe`'s worker token, the runner and the owner read `/api/overview`
Then the answers are 403 `FORBIDDEN`, 403 `FORBIDDEN` and 200
