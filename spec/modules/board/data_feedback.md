# board: data for feedback, reviews, themes and reports

The IDs of feedback, retros, reviews, proposals, themes and reports are numbers,
each kind counted on its own across the whole board, increasing in order of
creation. Every one of them except a theme belongs to one project.

## EN-216  Feedback
Uses: G-23

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `about` | `spec`, `setup`, `tools`, `work` or `fig` |
| `text` | 1 to 2000 characters |
| `target` | the target ID it is about, or `null` |
| `worker`, `vendor` | who gave it, or `null` when the request named nobody |
| `state` | `new`, `noted`, `sent` or `dismissed` |
| `report` | the report it was sent as, `{"project": <project ID>, "id": <report ID>}`, or `null` |
| `created_at` | time |

Feedback starts as `new`. Once `sent` it no longer changes.

## EN-217  Retro
Uses: G-24

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `worker`, `vendor` | who gave it, or `null` |
| `went_well`, `slowed_me`, `unclear`, `fig_should` | the four answers, each 0 to 2000 characters; an answer not given is `""` |
| `targets` | the IDs of the targets of the project that this worker name has handed in, in natural order |
| `journeys` | the IDs of the in-scope journeys served by the items of those targets, in natural order |
| `created_at` | time |

`targets` and `journeys` are worked out when the retro is given and kept as they
were.

## EN-218  Step-back review
Uses: G-25

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `trigger` | `owner` or `overseer` when asked for, `slowdown` when the board opened it |
| `reason` | the reason given, the board's text for a slowdown, or `null` |
| `state` | `open`, `working` or `done` |
| `worker` | the name of whoever took it, or `null` while `open` |
| `summary` | the summary given when it was finished, or `null` |
| `proposals` | the number of proposals made in it |
| `opened_at`, `done_at` | times; `done_at` is `null` until `done` |

The board opens a review by itself whenever it records a verdict in a project
that has no review `open` or `working` and opened none in the 7 days before.
It looks at the entries of the project's targets into `verified` in "the last
5 days", the 120 hours up to the verdict, and in "the 5 days before", the 120
hours before those; entries made by a baseline pass are left out. Each entry
counts once, with the hours from that target's last entry into `ready` before
it. When each window holds at least 3 entries and the nearest-rank median of
the first is at least (100 + `review_slowdown`) percent of that of the second,
the medians compared exactly, a review opens with `trigger` `slowdown` and
`reason`
`Targets took <a> hours from ready to verified in the last 5 days, against <b> hours in the 5 days before.`,
the medians rounded half up to one decimal. The owner setting
`review_slowdown` is 30 unless the owner changed it.

## EN-219  Proposal
Uses: G-26, EN-218

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `review` | the ID of the review it was made in |
| `title` | 1 to 120 characters |
| `problem`, `change`, `gain` | what slows the work, what to change, and the time it expects to save; each 1 to 1000 characters |
| `effort` | `small`, `medium` or `large` |
| `kind` | `spec`, `checks`, `setup`, `process`, `tool` or `fig` |
| `state` | `new`, `accepted` or `declined` |
| `note` | the owner's note with the decision, or `null` |
| `report` | the report made when it was accepted, `{"project": <project ID>, "id": <report ID>}`, or `null` |
| `created_at` | time |

## EN-220  Theme
Uses: G-27, EN-216

A theme belongs to the whole board.

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `title` | 1 to 120 characters |
| `feedback` | the feedback it groups, oldest first, each `{"project": <project ID>, "id": <feedback ID>}` |
| `state` | `open`, `sent` or `dismissed` |
| `report` | the report it was sent as, `{"project": <project ID>, "id": <report ID>}`, or `null` |
| `created_at` | time |

Only feedback about `fig` is grouped, and one feedback is in at most one theme.

## EN-221  Report
Uses: G-28, G-35, EN-207

| Field | Meaning |
|---|---|
| `id` | a number counted across the whole board for this kind, increasing in order of creation |
| `kind` | `bug`, `feature`, `integration`, `debt`, `setup`, `fig`, `improvement` or `correction` |
| `title` | 1 to 120 characters |
| `text` | what is wrong or wanted; 1 to 4000 characters when a request gives it |
| `state` | `open`, `working`, `specced` or `declined` |
| `by` | the role of the request that made it: `owner`, `author`, `worker`, `overseer` or `runner` |
| `from_project` | the project it came from when it was made in another project, or `null` |
| `source` | what it was made from, `{"type": <type>, "id": <ID>}`, or `null` when it was reported directly |
| `revision` | the revision that took it in, or `null` |
| `reason` | why it was declined, or `null` |
| `created_at`, `closed_at` | times; `closed_at` is `null` until `specced` or `declined` |

A `source` type is `feedback`, `proposal`, `theme`, `disagreement` or
`journey`, and its `id` is the ID of that feedback, proposal, theme, card or
journey.

A report of kind `fig` is always made in fig's own project, the project named
by the owner setting `fig_project`, whatever project the request acts on. While
that setting is `null`, every request that would make a report of kind `fig` is
refused with 409 `NO_FIG_PROJECT` and changes nothing. Whenever a report is made the board records an activity
entry of kind `reported` in the project that holds it; whenever one becomes
`specced` or `declined`, one of kind `report_closed`.

## EN-226  Note
Uses: G-18

Something the owner tells a project's overseer, kept in that project:

| Field | Meaning |
|---|---|
| `id` | a number, increasing in order of creation, counted across the whole board |
| `text` | 1 to 4000 characters |
| `state` | `unread` until the overseer marks it read, then `read` |
| `created_at`, `read_at` | times; `read_at` is `null` while `unread` |
