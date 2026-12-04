# board: contracts for steering the work and notifying the owner

## C-228  Pause, resume and move a target to the front
Serves: J-31
Uses: C-202, C-221, EN-207, EN-209, EN-215, EN-205, R-203

`POST /api/projects/<ID>/pause` and `POST /api/projects/<ID>/resume` — role:
`owner`.

Pausing sets the project's `paused` to true and resuming sets it to false. When
the value changes, an activity entry of kind `paused` or `continued` is recorded
in the project; asking for the value it already has changes nothing and records
nothing. An ID no project has is refused with 404 `UNKNOWN_PROJECT`. Answer 200
`{"project": <project>}`.

While a project is paused, a worker that holds nothing is given no work, and the
launcher is not told to start sessions for it. Work already held goes on: it can
be claimed again, handed in, judged and asked about.

`POST /api/targets/<target ID>/front` — role: `owner`; it acts on one project.

| Situation | Answer |
|---|---|
| The project has no target with that ID | 404 `UNKNOWN_TARGET` |
| The target is not `ready` or `blocked` | 409 `NOT_READY` |

Otherwise the target goes first in the project's front of the queue and an
activity entry of kind `fronted` with that target is recorded. Answer 200
`{"targets": ["<target ID>", ...]}`: the front of the queue after the change,
the most recently moved first.

`GET /api/front` — roles: `owner`, `author`, `worker`, `overseer`. Answer 200
`{"targets": ["<target ID>", ...]}`, the project's front of the queue in the
same order; `{"targets": []}` when it is empty.

A claim that names no target looks at the targets at the front first.

## C-229  Owner settings
Serves: J-31, J-33, J-34, J-41
Uses: EN-224, EN-209, EN-205

These endpoints act for the whole board. Role: `owner`.

`GET /api/settings` answers 200 `{"settings": <owner settings>}`.

`PATCH /api/settings` takes any of `limits`, `events`, `fig_project` and
`review_slowdown`; a field that is absent keeps its value. `limits` may hold one
or both vendors; a vendor that is absent keeps its number. `events` replaces the
whole list and is kept in the order owner settings give, whatever order it was
sent in. Answer 200 `{"settings": <owner settings>}`.

| Situation | Answer |
|---|---|
| Another field, such as `channels`; a vendor other than the two; a number out of range; an unknown or repeated event; a field of the wrong type | 400 `BAD_REQUEST` |
| `fig_project` is not `null` and no project has that ID | 404 `UNKNOWN_PROJECT` |

A refused request changes nothing.

`PUT /api/settings/channels/<name>` with `{"value": "<address>"}` sets the
address of the channel `ntfy` or `slack`: `set` becomes true and `updated_at`
now. `DELETE /api/settings/channels/<name>` forgets it: `set` becomes false and
`updated_at` now. Both answer 200 `{"settings": <owner settings>}`.

| Situation | Answer |
|---|---|
| The name is not `ntfy` or `slack` | 404 `UNKNOWN_CHANNEL` |
| `value` is missing or not an address of the allowed form | 400 `BAD_REQUEST` |

No answer contains a channel's address.

## C-230  Notify the owner
Serves: J-41
Uses: C-229, EN-224, EN-202, EN-207, EN-209, C-203, C-205, C-206, C-209, C-214, C-232

When one of these events happens and its name is in the `events` of owner
settings, the board sends its text to every channel that is set:

| Event | Happens when | Text |
|---|---|---|
| `card` | a card of kind `question`, `escalation` or `disagreement` is created `open` | `Card <card ID> needs you: <question>` |
| `journey` | a verdict makes an in-scope journey's `items_verified` equal its `items_total` in the status | `<journey ID> is verified: <journey title>` |
| `project` | a verdict makes every target of the project `verified` | `Every target is verified.` |
| `judge_quiet` | a quiet spell of the judge starts | `Handed-in work is waiting and the judge is not running.` |
| `proposals` | a step-back review is finished with at least one proposal | `Step-back review <review ID> is done: <n> proposals to decide.`, with `1 proposal` when n is 1 |

The judge is quiet while `waiting_since` is more than 10 minutes before now and
`seen_at` is null or more than 10 minutes before now, as the judge's check-in
gives them. The board looks whenever a request reaches it. A quiet spell starts
when it finds the judge quiet and ends when it finds it not quiet, so each spell
is notified once. Its project is that of the submission `waiting_since` belongs
to.

When one verdict causes several events, they are sent in the order of the table,
journeys in natural order.

Each channel gets one `POST` to its address per event, within 10 seconds
of the event as a wall clock measures them; the request that caused the event does not wait for it:

| Channel | Body | Header |
|---|---|---|
| `ntfy` | the text, as `text/plain` UTF-8 | `Title: fig · <project name>` |
| `slack` | JSON `{"text": "fig · <project name>: <text>"}` | `Content-Type: application/json` |

A post answered with a status from 200 to 299 within 10 seconds is sent, and an
activity entry of kind `notified` with text `Notified <channel> of <event>.` is
recorded in the event's project. Any other outcome records `notify_failed` with
text `Could not notify <channel> of <event>.`, and the post is not tried again.
The entry's `target` is the card's target for `card`, otherwise null. Nothing is
sent, and nothing recorded, for an event the owner did not choose or when no
channel is set.
