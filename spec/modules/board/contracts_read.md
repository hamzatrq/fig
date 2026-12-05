# board: contracts for reading, answering and starting

## C-207  Read cards
Serves: J-6, J-7
Uses: C-206, EN-202, EN-205

Roles: all four.

`GET /api/cards` answers 200 `{"cards": [<card>, ...]}` in order of `id`. With
`?status=open` or `?status=answered` only cards of that status are listed; any
other value is refused with 400 `BAD_REQUEST`.

`GET /api/cards/<id>` answers 200 `{"card": <card>}`, or 404 `UNKNOWN_CARD`.

## C-208  Answer a card
Serves: J-5, J-6, J-28, J-37
Uses: C-207, C-205, C-215, C-234, C-240, EN-201, EN-202, EN-205, EN-210, EN-221, R-203, L-201, L-202

`POST /api/cards/<id>/answer` — roles: `owner`, `overseer`.

Request: `{"option": "<key>", "note": "<text>"}`. `note` is optional for the
owner. The overseer must give it, 1 to 2000 characters saying why, otherwise 400
`BAD_REQUEST`.

| Situation | Answer |
|---|---|
| No card has that ID | 404 `UNKNOWN_CARD` |
| The card is already answered | 409 `ALREADY_ANSWERED` |
| `option` is not one of the card's keys | 400 `BAD_OPTION` |
| The overseer answers and the project's `delegate` is false | 403 `NOT_DELEGATED` |

Otherwise "owner answers", or for the overseer "overseer answers", happens to
the card. Then, only if the card has a
target and that target is now in the state named in this table (the state alone
decides; other cards about the same target are not looked at):

| Card kind | Target state | Option | What happens to the target |
|---|---|---|---|
| question, blocking | `waiting` | any | "question answered" |
| escalation | `escalated` | `resume` | "owner resumes" |
| escalation | `escalated` | `reopen_tests` | "owner reopens tests" |

A card of kind `disagreement` moves no target. Answered with `change_spec`, it
makes a report of kind `correction` in the project, with title
`The code disagrees with <item ID>`, where the item is the card's target's
item, the card's `detail` as text, and the card as source.

Answer 200: `{"card": <card>, "target": <target or null>, "report": <report or null>}`,
where `target` is the card's target after the answer and `report` the report
the answer made.

## C-209  Coverage and status
Serves: J-7, J-42
Uses: C-201, C-247, EN-201, EN-204, EN-205, EN-207, EN-109, EN-228, EN-229, G-16

`GET /api/status` — roles: all four.

Answer 200:

```
{"revision": "<label or null>",
 "counts": {"blocked": 0, "ready": 4, "claimed": 1, "submitted": 0, "waiting": 0, "verified": 1, "escalated": 0},
 "items_total": 3, "items_verified": 0,
 "journeys": [{"id": "J-1", "title": "...", "status": "in", "items_total": 2, "items_verified": 0,
               "items": [{"id": "C-1", "title": "...", "kind": "contract", "test": "verified", "build": "claimed"}],
               "test": {"state": "failing", "commit": "<commit ID>", "at": "<time>", "since": "<time>"}, "done": false}],
 "cards_open": 0, "questions_used": 0, "question_budget": 20,
 "recent": [<activity entry>, ...]}
```

`counts` has all seven states. `journeys` lists every journey in natural order;
its `items` are the buildable items that serve it, in natural order, with the
states of their two targets, or `null` for both when the item is not in scope.
An item is verified when both its targets are `verified`. A journey's totals
count its items that are in scope; the top-level totals count each buildable
item in scope once.

A journey's `test` gives the state of its journey target, `<journey ID>.test`:
`none` when there is no such target; `unwritten` when it is not `verified`;
`not_run` when it is `verified` and the journey has no current run; otherwise
`passing` or `failing`, from the result of its latest run. `commit` and `at` are
those of the latest run, `null` without one. `since` is, while the state is
`failing`, the time of the first of the unbroken series of failing current runs
that ends with the latest run, and otherwise `null`. `done` is true when `test` is
`passing` and every target of the buildable items in the `Item` column of the
journey's flow is `verified`.

`recent` holds the 20 activity
entries recorded last, the last recorded first; entries with the same time keep
that order.

Before any spec is published `revision` is `null` and the lists are empty.

## C-210  List targets
Serves: J-3, J-7
Uses: C-201, EN-201, EN-205

`GET /api/targets` — roles: all four.

Answer 200: `{"targets": [<target>, ...]}`, ordered by natural order of their
items with the test target first. The optional query parameters `state`,
`module` and `worker` each keep only the targets with that value; given
together, all must match.

## C-211  Read one item
Serves: J-7
Uses: C-201, EN-101, EN-205

`GET /api/items/<ID>` — roles: all four.

Answer 200:

```
{"item": <parsed item>,
 "examples": [{"id": "E-3", "title": "...", "body": "..."}],
 "used_by": ["S-1"],
 "targets": {"test": "verified", "build": "ready"}}
```

`examples` are the examples that check the item, in natural order. `used_by`
lists, in natural order, the items that have this item among their links.
`targets` is `null` unless the item is a buildable item in scope.

An ID that is not in the published spec is refused with 404 `UNKNOWN_ITEM`.

## C-212  Public endpoints and access control
Serves: J-7
Uses: EN-205, D-12

`GET /healthz` needs no token and answers 200 `{"ok": true}`.

`GET /` and every other GET path that does not start with `/api/` and is not
`/healthz` or a file of the console's build need no token and answer 200 with
the console page, the build's `index.html`, as `text/html`; a file of the
build, such as `/assets/index.js`, needs no token and is served by its path.

Every other endpoint follows the table of roles, tokens and errors.

## C-213  Command: start the board
Serves: J-2, J-26
Uses: C-212, EN-204, EN-209, EN-210, D-2, D-4

`fig board serve [--host HOST] [--port PORT]` — defaults `127.0.0.1` and `8000`.

Starts the board as a web server. It reads its configuration from the
environment:

| Variable | Meaning |
|---|---|
| `FIG_OWNER_TOKEN`, `FIG_AUTHOR_TOKEN`, `FIG_WORKER_TOKEN`, `FIG_RUNNER_TOKEN` | the four secrets; all required and all different |
| `FIG_LAUNCHER_TOKEN` | the launcher's secret; optional, and different from the other four when set |
| `FIG_PROJECT` | the ID of the first project when the board makes it; default `main` |
| `FIG_DB` | path of the database file; default `fig.db` |
| `FIG_ATTEMPT_BUDGET`, `FIG_LEASE_MINUTES`, `FIG_QUESTION_BUDGET` | whole numbers overriding the settings of the same name |
| `FIG_REQUIRE_DIFFERENT_VENDOR` | `true` or `false` |
| `PORT` | used as the port when `--port` is not given |

When a token is missing or two tokens are equal the command prints a message
naming the variable on standard error and exits with code 2 without starting.

State survives a restart: a board started again on the same database file has
the same spec, targets and cards.

## C-214  When the judge last checked in
Serves: J-27
Uses: C-204, C-205, EN-203, EN-205

`GET /api/judge` — roles: all four.

Answer 200: `{"now": <time>, "seen_at": <time or null>, "waiting_since": <time or null>}`.

`now` is the board's current time. `seen_at` is the time of the last request
to `GET /api/judge/queue` or `POST /api/verdicts` made with the runner token,
whatever the answer, or `null` when there has been none; no other request
changes it. `waiting_since` is the `created_at` of the lowest-numbered
submission with status `pending`, the first entry of the judge's queue, or
`null` when there is none.

`seen_at` survives a restart of the board.
