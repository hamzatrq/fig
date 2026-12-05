# board: contracts for projects and the overseer

## C-215  Make and list projects
Serves: J-23, J-26, J-36
Uses: EN-209, EN-210, EN-205, L-205

`POST /api/projects` — role: `owner`.

Request: `{"id": "<project ID>", "name": "<text>", "repo": "<address>", "branch": "<name>", "origin": "<idea or code>"}`.
Only `id` is required. Without `name` the name is the ID; without `repo` it is
`null`; without `branch` it is `main`; without `origin` it is `null`.

| Situation | Answer |
|---|---|
| A field breaks the form the project's fields allow | 400 `BAD_REQUEST` |
| A project already has that ID | 409 `PROJECT_EXISTS` |

Otherwise the project is made, with no spec, `paused` false and the stage that
"made" in the project stage lifecycle gives for its `origin`, and the board
makes its three tokens. Answer 201:

```
{"project": <project>, "tokens": {"author": "fig_...", "worker": "fig_...", "overseer": "fig_..."}}
```

`GET /api/projects` — every role. Answer 200 `{"projects": [<project>, ...]}`:
for a board-wide token every project, in order of creation; for a project token
only its own project.

## C-216  Change a project
Serves: J-26, J-28, J-21
Uses: C-215, C-202, C-203, C-205, EN-209, EN-210

`PATCH /api/projects/<ID>` — role: `owner`.

Request: any of `name`, `repo`, `branch`, `delegate` and `launch`. A field that is
absent keeps its value; `repo` may be set to `null`. A field of the wrong form is
refused with 400 `BAD_REQUEST`, an ID no project has with 404
`UNKNOWN_PROJECT`. When the request changes `repo` or `branch`, the project's
`base` becomes `null`. Answer 200 `{"project": <project>}`.

`POST /api/projects/<ID>/tokens` — role: `owner`.

Request: `{"role": "<author, worker or overseer>"}`; another role is refused with
400 `BAD_REQUEST`. The board makes a new token for that role of the project and
the token it made before for that role stops working. Tokens set in the board's
environment are not affected. Answer 201 `{"role": "<role>", "token": "fig_..."}`.

## C-217  Projects are kept apart
Serves: J-26
Uses: R-203, EN-209, EN-210, EN-206, C-201, C-202, C-203, C-204, C-205, C-206, C-207, C-208, C-209, C-210, C-211

The endpoints of C-201 to C-203 and C-206 to C-211, and those of the overseer's
drafts and the actions list, act on the one project that the rule for which
project a request acts on gives. They read and change that project's data only.
A request with the owner's token and no `project` acts on the first project, so
a board with one project behaves as it did before projects existed.

Within a project everything works as those contracts say. Worker names belong to
a project: the same name in two projects is two workers, and the claim rule's
"module busy" and the limit of one piece of work per worker look within one
project only.

The judge's queue lists the pending submissions of every project, in order of
submission ID, each entry with its `project` and `repo`. A verdict changes only
the project of its submission. The judge's check-in time is board-wide.

## C-218  The overseer drafts an answer
Serves: J-28
Uses: C-207, EN-202, L-202, EN-210, EN-207, R-203

`POST /api/cards/<id>/draft` — role: `overseer`.

Request: `{"option": "<key>", "reasoning": "<text>"}`. `reasoning` is 1 to 2000
characters, otherwise 400 `BAD_REQUEST`.

| Situation | Answer |
|---|---|
| No card of the project has that ID | 404 `UNKNOWN_CARD` |
| The card is already answered | 409 `ALREADY_ANSWERED` |
| `option` is not one of the card's keys | 400 `BAD_OPTION` |

Otherwise "overseer drafts" happens to the card and an activity entry of kind
`drafted` is recorded. Answer 200 `{"card": <card>}`.

## C-219  What the overseer did for the owner
Serves: J-28
Uses: C-201, C-208, EN-211, EN-210, R-203

When a spec published with an `overseer` token is accepted, an action of kind
`published` is recorded; one that is refused records nothing. When the overseer
answers a card, an action of kind `answered` is recorded.

`GET /api/actions` — every role that may read cards. Answer 200
`{"actions": [<action>, ...]}`, the last recorded first. A project with no
actions answers `{"actions": []}`.
