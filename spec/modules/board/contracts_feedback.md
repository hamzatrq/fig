# board: contracts for feedback, reviews, themes and reports

## C-231  Feedback and retros
Serves: J-32
Uses: EN-216, EN-217, EN-221, EN-201, EN-205, EN-207, R-203

These endpoints act on one project. The two lists are paged: `page` is a
whole number from 1, default 1, and `size` from 1 to 100, default 20; `pages`
is ceil(`total` ÷ `size`), but at least 1, and a page past the last is empty. A
filter, `page` or `size` value out of range is refused with 400 `BAD_REQUEST`.

`POST /api/feedback` — roles: `worker`, `overseer`, `author`. Request:

```
{"about": "spec", "text": "<text>", "target": "C-1.build", "worker": "<name>", "vendor": "<vendor>"}
```

`target`, `worker` and `vendor` are optional. A `target` the project does not
have is refused with 404 `UNKNOWN_TARGET`. The feedback is made `new` and an
activity entry of kind `feedback` is recorded. Answer 201
`{"feedback": <feedback>}`.

`GET /api/feedback` — roles: `owner`, `overseer`. Paged, newest first:
`{"feedback": [<feedback>, ...], "page": 1, "pages": 1, "total": 2}`. The
optional parameters `about` and `state` keep only feedback with that value;
given together, both must match.

`PATCH /api/feedback/<id>` — role: `owner`. Request `{"state": "<noted, sent or dismissed>"}`.

| Situation | Answer |
|---|---|
| The project has no feedback with that ID | 404 `UNKNOWN_FEEDBACK` |
| The feedback is already `sent` | 409 `INVALID_STATE` |

Otherwise the feedback takes that state. Setting `sent` makes a report from it:
of kind `fig` when `about` is `fig` and otherwise `improvement`, with title
`Feedback <id> about <about>`, the feedback's text as text, and source the
feedback; the feedback's `report` names it. Answer 200 `{"feedback": <feedback>}`.

`POST /api/retros` — role: `worker`. Request:

```
{"worker": "<name>", "vendor": "<vendor>", "went_well": "<text>", "slowed_me": "<text>", "unclear": "<text>", "fig_should": "<text>"}
```

Every field is optional, but at least one of the four answers must be not
empty, otherwise 400 `BAD_REQUEST`. The retro is made and an activity entry of
kind `retro` is recorded. Answer 201 `{"retro": <retro>}`.

`GET /api/retros` — roles: `owner`, `overseer`. Paged, newest first:
`{"retros": [<retro>, ...], "page": 1, "pages": 1, "total": 1}`.

## C-232  Step-back reviews and proposals
Serves: J-33
Uses: EN-218, EN-219, EN-216, EN-217, EN-221, L-204, EN-205, EN-207, R-203

These endpoints act on one project. An ID of no review or proposal of the
project is refused with 404 `UNKNOWN_REVIEW` or `UNKNOWN_PROPOSAL`. Every
review that opens records activity `review_opened`.

`POST /api/reviews` — roles: `owner`, `overseer`. Request `{"reason": "<text>"}`,
`reason` optional, 1 to 2000 characters. While a review of the project is
`open` or `working`, refused with 409 `REVIEW_OPEN`. Otherwise a review opens
with the role as `trigger`. Answer 201 `{"review": <review>}`.

The board also opens reviews by itself, as the review entity says.

`GET /api/reviews` — all project roles. Answer 200 `{"reviews": [...]}`, newest first.

`POST /api/reviews/<id>/take` — roles: `worker`, `overseer`. Request
`{"worker": "<name>"}`, required from a worker token; the overseer's default is
`overseer`. An `open` review becomes `working` with that worker; a `working`
review taken again by the same name answers again; otherwise 409
`INVALID_STATE`. Answer 200, the brief:

```
{"review": <review>, "progress": {...}, "quality": {...}, "blockers": {...},
 "feedback": [<feedback>, ...], "retros": [<retro>, ...], "spec": {"items_by_kind": {"contract": 12}, "words": 9800}}
```

`progress`, `quality` and `blockers` equal the answers of
`GET /api/progress?days=14`, `GET /api/quality` and `GET /api/blockers?days=7`.
`feedback` and `retros` are the project's of the last 30 days, newest first.
`items_by_kind` counts the published spec's items per kind that occurs; `words`
sums their body words.

`POST /api/reviews/<id>/proposals`, request
`{"worker", "title", "problem", "change", "gain", "effort", "kind"}`, and
`POST /api/reviews/<id>/finish`, request `{"worker", "summary"}` with `summary`
1 to 4000 characters, take the roles `worker` and `overseer`. Both need the
review `working`, else 409 `INVALID_STATE`, and from a worker token the
`worker` that took it, else 409 `NOT_YOUR_REVIEW`. A proposal is made `new`,
the review's `proposals` grows by one and activity `proposed` is recorded;
answer 201 `{"proposal": <proposal>}`. Finishing makes the review `done` and
records `review_done`; answer 200 `{"review": <review>}`.

`GET /api/proposals` — all project roles; optional filters `review` and
`state`. Answer 200 `{"proposals": [...]}`, oldest first.

`POST /api/proposals/<id>/decide` — role: `owner`. Request
`{"decision": "<accept or decline>", "note": "<text>"}`, `note` optional, 1 to
2000 characters. Accepting makes a report of kind `fig` for kind `fig`, `setup`
for `setup` and `checks`, otherwise `improvement`, with the proposal's title,
the text `Problem: <problem>`, `Change: <change>` and `Gain: <gain>` on three
lines, and the proposal as source. Answer 200 `{"proposal": <proposal>}`.
