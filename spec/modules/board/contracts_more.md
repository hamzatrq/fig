# board: contracts for the board's tokens and stopping sessions

## C-242  Board tokens
Serves: J-21, J-27
Uses: EN-210, EN-205, EN-207, EN-229, C-204, C-213, C-221, C-227

These endpoints act for the whole board. Role: `owner`.

`POST /api/tokens` with `{"role": "runner"}` or `{"role": "launcher"}` makes a
new token for that role: `fig_` followed by 40 random lower-case letters and
digits, of which the board keeps only the SHA-256. Answer 201
`{"role": "<role>", "token": "fig_..."}`; no other answer ever shows the token.
Any other `role`, or none, is refused with 400 `BAD_REQUEST`.

From then on the new token is that role's only token: the one set for the role
in the board's environment and any the board made for it before stop working at
once, also after the board restarts. A board with no launcher token in its
environment has one once it made one. An activity entry of kind `token_made`
is recorded in the first project.

`GET /api/tokens` answers 200:

```
{"tokens": [{"role": "owner", "source": "environment", "made_at": null},
            {"role": "runner", "source": "board", "made_at": "2026-12-03T10:00:00Z"},
            {"role": "launcher", "source": "none", "made_at": null}]}
```

with the roles in that order. `source` is `board` when the board made the
role's token, and `made_at` is then the time it made the last one; otherwise
`source` is `environment` when the board's environment sets the token and
`none` when nothing does, and `made_at` is null. The owner token is only ever
set in the environment, so its `source` is always `environment`.

## C-243  Stop a session
Serves: J-21, J-31
Uses: EN-213, EN-207, EN-229, EN-205, C-227

`POST /api/sessions/<id>/stop` — role: `owner`. It acts for the whole board.

| Situation | Answer |
|---|---|
| No session has that ID | 404 `UNKNOWN_SESSION` |
| The session's `ended_at` is set | 409 `SESSION_ENDED` |

Otherwise, when the session's `stop_requested_at` is `null`, it becomes now and
an activity entry of kind `stop_requested` is recorded in the session's project.
When it is already set, it keeps its first time and nothing is recorded. Answer
200 `{"session": <session>}`.

Asking to stop does not end the session: it runs until the launcher, which is
told which sessions to stop, ends it.
