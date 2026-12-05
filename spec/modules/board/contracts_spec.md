# board: contracts for reading the spec, drafts, changes and stages

## C-235  Read the spec as items
Serves: J-35, J-23
Uses: EN-101, EN-102, EN-106, EN-109, EN-222, EN-205, R-103, R-203

`GET /api/spec` — all project roles. It acts on one project.

Answer 200 `{"revision": <label or null>, "items": [<spec item>, ...]}`, the
items in natural order, `revision` the label of the project's published spec.
A spec item is:

| Field | Meaning |
|---|---|
| `id`, `kind`, `title`, `module`, `file`, `meta`, `body` | as in the parsed item |
| `links` | the item's links, in the order its metadata gives them |
| `table` | the rows of the item's first table, each an object from column name to cell, with `null` for a cell that has no value; `null` when the item has no table |
| `flow` | for a journey with a flow table, its rows, each `{"step": <label>, "actor": <text>, "does": <text>, "item": <ID or null>, "next": [<label>, ...]}`, where `next` is empty for `-`; otherwise `null` |
| `initial` | for a lifecycle, its initial state: the value of its `Initial`, or the first name in its `States` when it has none; otherwise `null` |
| `change` | only with `draft=true`: `added`, `changed`, `removed` or `same` |

In the `table` of a lifecycle, a row whose `To` begins with `refuse ` is a
refusal: the event is refused with the code that follows, and the state does
not change. Every other row moves from its `From` to its `To`.

Without `draft`, or with `draft=false`, the items are those of the published
spec; when there is none the answer is 404 `NO_SPEC`.

With `draft=true` the items are those of the project's draft, each with the
`change` the draft's lists give it and `same` when they give none, together with
the published spec's items the draft removes, as they are published, with
`change` `removed`. Without a draft the answer is 404 `NO_DRAFT`.

Another value of `draft` is refused with 400 `BAD_REQUEST`.

## C-236  Drafts
Serves: J-23
Uses: C-201, EN-108, EN-222, EN-205, EN-207, R-203

These endpoints act on one project, in any stage.

`POST /api/drafts` — roles: `author`, `overseer`. Request:

```
{"files": {"<relative path>": "<file text>", ...}, "note": "<text>", "limits": {"item_words": 400}}
```

`files` is required and not empty. `note` is optional, up to 2000 characters;
an empty or absent note is `null`. `limits` is optional and holds the settings
of EN-108, as in a publish. The board checks the files as a publish checks them; with
findings nothing changes and the answer is the same 422 `SPEC_INVALID` with
`findings`. Otherwise the files and limits are saved as the project's draft,
and any draft saved before is gone. An activity entry of kind `draft_saved` is
recorded. Answer 201 `{"draft": <draft>}`.

`GET /api/draft` — all project roles. Answer 200 `{"draft": <draft or null>}`.

`POST /api/draft/publish` — role: `owner`. Request `{"revision": "<label>"}`.
Without a draft the answer is 404 `NO_DRAFT`. Otherwise the draft's files and
limits are published under that revision exactly as a publish request with
them would be, with the same refusals and the same answer. When the publish is
accepted the draft is deleted; when it is refused the draft stays.

`DELETE /api/draft` — roles: `owner`, `overseer`. The draft, if there is one,
is deleted. Answer 200 `{"draft": null}`.

A publish request that does not come from the draft leaves the draft as it is.

## C-237  What each revision changed
Serves: J-39, J-35
Uses: EN-223, EN-205, R-203

`GET /api/changes` — all project roles. It acts on one project.

Answer 200 `{"changes": [<revision record>, ...], "page": 1, "pages": 1, "total": 2}`,
the project's revision records, the last accepted first. The list is paged:
`page` is a whole number from 1, default 1, and `size` from 1 to 100, default
20; `pages` is ceil(`total` ÷ `size`), but at least 1, and a page past the last
is empty; a `page` or `size` value out of range is refused with 400
`BAD_REQUEST`.

## C-238  Move a project to its next stage
Serves: J-23
Uses: L-205, EN-209, EN-205, EN-207, EN-210

`POST /api/projects/<ID>/stage` — roles: `owner`, `overseer`.

Request: `{"stage": "<shape, detail or building>"}`. Another value is refused
with 400 `BAD_REQUEST`.

| Situation | Answer |
|---|---|
| No project has that ID | 404 `UNKNOWN_PROJECT` |
| An `overseer` token of another project | 403 `FORBIDDEN` |

Otherwise the event "move to shape", "move to detail" or "move to building" of
the project stage lifecycle happens to the project; its refusal is answered
with 409 `BAD_STAGE`. A move records an activity entry of kind `staged`. Answer
200 `{"project": <project>}`.

## C-245  Move a journey in or out of scope
Serves: J-23, J-35
Uses: C-236, EN-222, EN-205, EN-207, EN-229, R-203, C-201, C-209, C-235

`POST /api/journeys/<ID>/status` — role: `owner`. It acts on one project.
Request `{"status": "<in or later>"}`; another value is refused with 400
`BAD_REQUEST`.

The board takes the files and limits of the project's draft, or, when it has
none, those of its published spec. In the file that holds the journey it sets
the journey's `Status:` line to the new status and changes nothing else.

| Situation | Answer |
|---|---|
| No draft and no published spec | 409 `NO_SPEC` |
| The spec taken has no journey with that ID | 404 `UNKNOWN_JOURNEY` |
| The journey already has that status | 200 with the draft or `null`; nothing changes |
| The changed files have findings | 422 `SPEC_INVALID` with `findings`, as for a draft; nothing changes |

Otherwise the changed files and limits are saved as the project's draft, with
`by` `owner`. Its note is `Move <ID> to <status>`; when the draft already had a
note, that line is added after it on a new line. An activity entry of kind
`journey_moved` is recorded, and no `draft_saved` entry. Answer 200 `{"draft": <draft>}`, the draft as
reading the draft gives it. The draft is published like any other.

## C-247  Journey tests and their runs
Serves: J-42
Uses: EN-228, EN-229, EN-201, EN-221, R-206, EN-205, EN-207, R-203, C-234

These endpoints act on one project. A journey's "journey target" is its target
`<journey ID>.test`, of kind `journey`.

`GET /api/journey-tests` — role: `runner`. Answer 200:

```
{"journeys": [{"journey": "J-4", "files": ["tests/spec/test_j_4.py"], "locks": {"tests/spec/test_j_4.py": "<fingerprint>"}, "last_commit": "<commit or null>"}]}
```

One entry for every journey whose journey target is `verified`, in natural
order. `locks` are the journey target's locks and `files` their paths, sorted;
`last_commit` is the commit of the journey's latest run, or `null`.

`POST /api/journey-runs` — role: `runner`. Request
`{"journey": "J-4", "commit": "<commit ID>", "result": "pass", "report": "<text>"}`.
`result` is `pass` or `fail` and `report` is required; another form is refused
with 400 `BAD_REQUEST`, and a `commit` that is not 40 lower-case hex characters
with 400 `BAD_COMMIT`. A journey without a `verified` journey target, or one the
spec does not have, is refused with 409 `NOT_LOCKED`. Otherwise the run is
recorded. Of the kinds `journey_passed` and `journey_failed`, an entry is
recorded for the first current run, and for a current run whose result differs
from the current run before it. Then R-206 decides whether a report opens. Answer
201 `{"run": <run>, "report": <the report opened, or null>}`.

`GET /api/journey-runs` — all project roles. The optional `journey` keeps only
that journey's runs. Answer 200
`{"runs": [<run>, ...], "page": 1, "pages": 1, "total": 3}`, newest first, paged
as the activity list pages: `page` from 1, default 1; `size` 1 to 100, default
20; `pages` at least 1. A `page` or `size` out of range is refused with 400
`BAD_REQUEST`.
