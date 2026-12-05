# board: contracts for seeing how the work goes

## C-223  Read a target's history
Serves: J-7, J-30
Uses: EN-214, EN-205, R-203, C-201, C-202, C-203, C-205, L-201

`GET /api/history` — roles: `owner`, `author`, `worker`, `overseer`.

With `?target=<target ID>` the answer is 200 `{"entries": [<history entry>, ...]}`
with every history entry of that target in the project, oldest first. A target
ID that is not on the board and has no entries is refused with 404
`UNKNOWN_TARGET`; a removed target still answers with its entries.

Without `target` the answer holds the project's last 500 entries, oldest first.

## C-224  Progress and pace
Serves: J-30
Uses: EN-214, EN-201, EN-205, R-203, C-201, C-202, C-203, C-205, L-201

`GET /api/progress` — roles: `owner`, `author`, `worker`, `overseer`.

`?days=` is `7`, `14` or `30`, and 14 when absent; any other value is refused
with 400 `BAD_REQUEST`. Days are dates in UTC; today is the date of the board's
clock. Figures "to one decimal" are rounded half up. "Verified on a day" counts the project's history entries
with `to` `verified` whose `at` falls on that day; a target verified twice
counts twice.

Answer 200:

```
{"days": [{"date": "2026-12-03", "verified": 2, "by_vendor": {"anthropic": 1, "openai": 1}, "total_verified": 5}],
 "targets_total": 6, "targets_verified": 5,
 "pace": {"per_day": 0.3, "days_left": 4, "likely": "2026-12-07", "earliest": "2026-12-06", "latest": "2026-12-08"},
 "cycle": [{"date": "2026-12-03", "median_hours": 1.5, "p90_hours": 3.0, "count": 2}]}
```

`days` has one entry for each of the last `days` days, ending today, oldest
first. `verified` is the number verified on that day. `by_vendor` counts those
entries by their `vendor`; its keys are every vendor of an entry counted on any
day of the list, in alphabetical order, on every day, with 0 where it has none.
`total_verified` is the number of targets now on the board whose latest history
entry by the end of that day has `to` `verified`.

`targets_total` counts the project's targets and `targets_verified` those in
`verified`.

`pace`: with n the number verified on the last 7 days, today included, and
rem = `targets_total` − `targets_verified`: `per_day` is n ÷ 7 to one decimal;
`days_left` is ceil(7 × rem ÷ n) and `likely` is today plus `days_left` days;
`earliest` is today plus ceil(70 × rem ÷ (13 × n)) days and `latest` today plus
ceil(10 × rem ÷ n) days, so per_day × 1.3 and per_day × 0.7. Each ceil is of
the exact quotient of whole numbers. Dates are `YYYY-MM-DD`. When n is 0, all
five are null.

`cycle` has one entry for each day of `days`, in the same order. Each entry into
`verified` on that day has a cycle time: the hours from the target's last entry
with `to` `ready` before it to that entry; an entry without one is left out.
`count` is the number of cycle times. `median_hours` and `p90_hours` are the
nearest-rank median and 90th percentile, the times at rank ceil(0.5 × count) and
ceil(0.9 × count) when sorted from shortest, to one decimal; both are null when
`count` is 0.

## C-225  Quality of the work
Serves: J-30
Uses: C-224, EN-201, EN-202, EN-203, EN-214, EN-205, R-203, C-201, C-202, C-203, C-205, C-206, C-208, C-218, L-201

`GET /api/quality` — roles: `owner`, `author`, `worker`, `overseer`. Everything
counts the whole life of the project. Figures are rounded half up.

Answer 200:

```
{"first_try": {"anthropic": {"handed_in": 4, "first_try": 3}},
 "attempts": {"1": 3, "2": 1, "3": 0}, "escalated": 1,
 "questions": {"asked": 3, "by_owner": 1, "by_overseer": 1, "assumptions": 0,
               "median_wait_minutes": 42, "drafted": 2, "drafts_kept": 1},
 "modules": [{"module": "orders", "targets": 6, "verified": 4, "first_try_rate": 0.75,
              "median_hours": 1.5, "agent_hours": 6.2}]}
```

Submissions that became `void` are never counted. A first attempt is a
submission that made its target's `attempts` 1. `first_try`
has a key, in alphabetical order, for every vendor whose workers handed in a
first attempt that got a verdict: `handed_in` counts those first attempts and `first_try` those that
passed.

`attempts` counts the targets in `verified` by their `attempts`, with a key for
every number from 1 to the attempt budget. `escalated` is the number of history
entries with `to` `escalated`.

`questions`: `asked` is the number of cards of kind `question`; `by_owner` and
`by_overseer` how many of those the owner and the overseer answered;
`assumptions` the number of cards of kind `assumption`; `median_wait_minutes`
the nearest-rank median of the whole minutes, rounded down, from `created_at` to
`answered_at` of the answered question cards, or null when none is answered;
`drafted` the number of cards with a draft; `drafts_kept` how many of those were
answered with the draft's option.

`modules` has an entry for every module that has targets, in alphabetical order.
`targets` and `verified` count its targets and those in `verified`.
`first_try_rate` is passed ÷ all first attempts with a verdict on its targets, to
two decimals, or null when there are none. `median_hours` is the nearest-rank
median of the cycle times, as progress defines them, of its targets' entries
into `verified`, to one decimal, or null. `agent_hours` is the time its targets
spent in `claimed`, each stay from an entry into `claimed` to the target's next
entry and a stay still going counted to now, in hours to one decimal.

## C-226  Where the time goes and what holds work back
Serves: J-30
Uses: EN-201, EN-203, EN-214, EN-205, R-203, C-201, C-202, C-203, C-205, L-201

`GET /api/blockers` — roles: `owner`, `author`, `worker`, `overseer`.

`?days=` is a whole number from 1 to 30, and 7 when absent; another value is
refused with 400 `BAD_REQUEST`. The window is the `days` × 24 hours that end
now; the window before is as long and ends where the window starts. Hours are
rounded half up.

Answer 200:

```
{"days": 7,
 "stages": [{"stage": "worker", "hours": 12.5, "hours_before": 8.0}, ...],
 "setup": {"verdicts": 4, "setup_seconds": 300, "checks_seconds": 120, "tests_seconds": 600},
 "blockers": [{"target": "C-1.build", "state": "claimed", "holds": 2, "worker": "oz", "vendor": "openai", "since": "2026-12-03T10:00:00Z"}],
 "chain": ["C-1.test", "C-1.build", "C-2.build"],
 "builds_waiting": {"anthropic": 1},
 "failures": {"TESTS_FAILED": 2, "none": 1}}
```

`stages` has four entries, in this order:

| `stage` | Time spent in |
|---|---|
| `worker` | `ready` |
| `agent` | `claimed` |
| `judge` | `submitted` |
| `owner` | `waiting` and `escalated` |

`hours` sums, over the targets now on the board, the part inside the window of
their stays in those states. A stay runs from a history entry into the state to
the target's next entry; a stay still going runs to now. `hours_before` is the
same for the window before. Both are to one decimal.

`setup` sums the `timing` of the project's submissions whose verdict was
recorded in the window and that carry `timing`; `verdicts` counts them.

A target holds another when the other has it in its `deps`, directly or through
targets in between. `blockers` lists at most 10 targets not in `verified` that
hold at least one target not in `verified`: `holds` is how many such targets it
holds, most first, then in the order of targets (natural order of their items,
test target first). `worker` and `vendor` are the target's; `since` is the `at` of the target's latest history entry, or
null when it has none.

`chain` is the longest list of targets not in `verified` in which each target
has the one before it in its `deps`, first to last; of equally long ones, the
first in the order of targets, compared target by target. It is empty when
nothing is left to verify.

`builds_waiting` counts the `ready` build targets by the `vendor` of the test
target of the same item; a vendor with none has no key.

`failures` counts the fail verdicts recorded in the window by their `code`,
under the key `none` for those without one.

## C-227  Read the activity page by page
Serves: J-30
Uses: EN-207, EN-205, R-203, C-201, C-202, C-228

`GET /api/activity` — roles: `owner`, `author`, `worker`, `overseer`.

Query parameters, all optional: `kind`, one of the activity kinds; `target`, a
target ID; `page`, a whole number from 1, default 1; `size`, a whole number from
1 to 100, default 20. An unknown kind, or a `page` or `size` out of range or not
a whole number, is refused with 400 `BAD_REQUEST`.

Answer 200 `{"entries": [<activity entry>, ...], "page": 1, "pages": 3, "total": 47}`.
The project's activity entries that match every filter given are ordered the
last recorded first, and `entries` holds the `size` entries of page `page` of
them. `total` is the number of matching entries and `pages` is ceil(`total` ÷
`size`), but at least 1. A page past the last has no entries.

## C-241  Overview of every project
Serves: J-7, J-30, J-42
Uses: C-224, C-214, EN-202, EN-209, EN-213, EN-219, EN-222, EN-205, C-201, C-202, C-203, C-205, C-206, C-209, C-215, C-222, C-232, C-236, C-247

`GET /api/overview` — role: `owner`. It acts for the whole board.

Answer 200:

```
{"projects": [{"project": <project>, "targets_total": 6, "targets_verified": 2,
               "verified_today": 1, "cards_open": 1, "cumulative": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2],
               "likely": "2026-12-09", "sessions_running": 1, "proposals_open": 2, "draft": false,
               "journeys_done": 1, "journeys_total": 3}],
 "cards_open": 1, "judge": {"seen_at": <time or null>, "waiting_since": <time or null>}}
```

`projects` holds every project, in order of creation. For each, with the
project's progress over 14 days: `targets_total`, `targets_verified` and
`likely` are those of the progress; `verified_today` is the `verified` of today;
`cumulative` is the 14 values of `total_verified`, oldest first. `cards_open`
counts the project's open cards. `sessions_running` counts its running
sessions, those started for a review included. `proposals_open` counts the
proposals of its step-back reviews in state `new`. `draft` is true when the
project has a draft. `journeys_total` counts the journeys in scope of its
published spec and `journeys_done` those of them whose `done` is true in its
status; both are 0 without a published spec.

The top-level `cards_open` counts the open cards of every project. `judge` holds
`seen_at` and `waiting_since` as the judge's check-in gives them.
