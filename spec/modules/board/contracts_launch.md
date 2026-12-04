# board: contracts for connections and launched sessions

## C-220  Connections
Serves: J-21
Uses: EN-212, EN-210, EN-205

These endpoints act for the whole board.

`GET /api/connections` — roles: `owner`, `launcher`. Answer 200
`{"connections": [<connection>, ...]}` with `claude`, `codex` and `github`, in
that order, whether set or not.

`PUT /api/connections/<name>` — roles: `owner`, `launcher`. Request
`{"value": "<text>"}`. The value replaces the earlier one and `updated_at`
becomes now. Answer 200 `{"connection": <connection>}`.

`DELETE /api/connections/<name>` — role: `owner`. The value is forgotten:
`set` becomes false and `updated_at` now. Answer 200 `{"connection": <connection>}`.

| Situation | Answer |
|---|---|
| The name is not one of the three | 404 `UNKNOWN_CONNECTION` |
| `value` is missing, empty or longer than 20000 characters | 400 `BAD_REQUEST` |

No answer to the owner's token, and no activity entry, ever contains a value.
The launcher removes them from a session's `tail` before sending it.

## C-221  What the launcher should start
Serves: J-21, J-31, J-33
Uses: C-216, C-220, C-222, C-228, C-229, C-232, C-243, EN-201, EN-209, EN-213, EN-218, EN-224, R-201

`GET /api/launch` — role: `launcher`.

Answer 200:

```
{"projects": [{"project": "<ID>", "repo": "<address>", "branch": "<name>",
               "vendors": [{"vendor": "anthropic", "claimable": 2, "running": 0, "limit": 1}],
               "reviews": [4]}],
 "stop": [7]}
```

It lists every project whose `launch` is true, whose `paused` is false and whose
`repo` is not `null`, in order of creation. Its `vendors` hold `anthropic` when
the `claude` connection is set and `openai` when the `codex` connection is set,
in that order; a project with neither has an empty list.

`claimable` is the number of the project's `ready` targets that the claim rule
allows for a new worker of that vendor, one that holds nothing. A worker
session is a session whose `review` is `null`. `running` is the number of the
project's running worker sessions of that vendor. `limit` is how many worker
sessions of that vendor the project may run now: the vendor's number in the
`limits` of owner settings minus the running worker sessions of that vendor in
all other projects, and never below 0. Sessions started for a review are not
counted and are started whatever the limit.

`reviews` lists, in order of ID, the IDs of the project's step-back reviews in
state `open`; it is empty when there are none.

`stop` lists, in order of ID, the IDs of every session of any project whose
`stop_requested_at` is set and whose `ended_at` is `null`, whether or not its
project is listed; it is empty when there are none.

## C-222  Start and end a session
Serves: J-21, J-31, J-33
Uses: EN-213, EN-210, EN-209, EN-207, EN-218, C-202, C-203, C-205, C-206, C-209, C-232, C-243

`POST /api/sessions` — role: `launcher`. Request
`{"project": "<ID>", "vendor": "<anthropic or openai>", "hours": 3}`. `hours` is
a whole number from 1 to 12, 3 when absent. The request may also hold
`"review": <review ID>` when the session is started for a step-back review; the
session's `review` is that ID, or `null` without it. An unknown project is
refused with 404 `UNKNOWN_PROJECT`, another vendor or hours, or a `review` that
is not a whole number, with 400 `BAD_REQUEST`, and a `review` that names no
review of the project with 404 `UNKNOWN_REVIEW`.

The board makes the session and its token, and records an activity entry of
kind `started` in the project. Answer 201
`{"session": <session>, "token": "fig_..."}`.

A session token is a `worker` token of the session's project that acts only as
the session's worker: a request with it that names another `worker` or
`vendor` is refused with 403 `FORBIDDEN`.

`PATCH /api/sessions/<id>` — role: `launcher`. Request `{"sandbox": "<text>"}`.
Answer 200 `{"session": <session>}`.

`POST /api/sessions/<id>/end` — role: `launcher`. Request
`{"exit_code": <whole number or null>, "tail": "<text or null>"}`; only the last
4000 characters of `tail` are kept. The session ends now and its token stops
working; an activity entry of kind `ended` is recorded in the project. Ending a
session that has ended is refused with 409 `INVALID_STATE`. Answer 200
`{"session": <session>}`.

When the session ended has a `stop_requested_at`, "lease expired" happens at
once to the target its worker holds in `claimed`: the target is `ready` again,
with `worker` null and its `attempts` unchanged. A step-back review its worker
holds in `working` is `open` again, with `worker` null. A target the worker holds in `waiting` stays
there until the owner answers.

`GET /api/sessions` — roles: `owner`, `launcher`. Answer 200
`{"sessions": [<session>, ...]}` in order of `id`; with `?running=true` only
running sessions.

An ID no session has is refused with 404 `UNKNOWN_SESSION`.
