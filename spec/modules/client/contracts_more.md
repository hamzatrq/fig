# client: contracts for waiting, feedback, reports, reviews and adoption

Every command here follows the configuration, `--json` and exit codes of the
client's configuration and output rules. A missing required option or argument
is a usage error.

## C-313  Command: wait for something to happen
Serves: J-40
Uses: C-202, C-207, C-310, C-232, C-234, C-244, EN-301

`fig wait --for WHAT [--timeout SECONDS] [--interval SECONDS] [--json]`

Asks the board at once and then every `--interval` seconds (default 5) until
what it waits for has happened, then prints one line and exits 0. When
`--timeout` seconds (default 3600) pass first, it prints `timed out` and exits
3. It never sleeps past the timeout: the last pause is cut to the time left,
and the board is asked once more when the timeout is reached. It prints
nothing before it ends, so an agent can run it in the background and read its
output when it exits.

| `WHAT` | Asks | Happened when | Line |
|---|---|---|---|
| `work` | `POST /api/claims` as `fig claim` asks it | a target is returned | `claimed <target ID>` |
| `card` | `GET /api/cards?status=open` | an open card has no draft | the line `fig inbox` prints for the lowest such card |
| `answer:<card ID>` | `GET /api/cards/<card ID>` | the card is answered | `answer: <key> (<label>)` |
| `review` | `GET /api/reviews` | a review is in state `open` | `review <ID> open`, for the lowest such ID |
| `report` | `GET /api/reports?state=open&size=100` | an open report is listed that the first answer did not list | `report <ID> open: <title>`, for the lowest such ID |
| `note` | `GET /api/notes?state=unread` | an unread note is listed that the first answer did not list | `note <ID> unread: <first line>`, the note's text up to its first line break, for the lowest such ID |

Waiting for work claims the target, so a later `fig claim` hands back the same
target with its packet; it needs `FIG_WORKER` and `FIG_VENDOR`. Any other
`WHAT` is a usage error.

A refusal ends the wait at once with exit code 1. A board that cannot be
reached is asked again at the next interval; when the timeout passes and the
last try could not reach it, the command exits 2 with
`error: UNREACHABLE: <address>` instead of `timed out`. With `--json` it
prints the board's last answer instead of the line, also when it times out.

## C-314  Commands: give feedback and a retro
Serves: J-32, J-34
Uses: C-231, EN-301

`fig feedback --about ABOUT [--target ID] [--json] TEXT`

Sends `TEXT` as feedback with `about` (`spec`, `setup`, `tools`, `work` or
`fig`; the board checks it) and the target when given. Prints
`saved feedback <ID>` and exits 0.

`fig retro [--went-well TEXT] [--slowed-me TEXT] [--unclear TEXT] [--fig-should TEXT] [--json]`

Sends the session's retrospective, with an empty text for each option not
given. Without any of the four options it is a usage error and nothing is sent.
Prints `saved retro <ID>` and exits 0.

Both send `worker` and `vendor` from `FIG_WORKER` and `FIG_VENDOR` when those
are set, and leave them out otherwise.

## C-315  Commands: reports
Serves: J-38
Uses: C-234, EN-301

`fig report --kind KIND --title TITLE [--json] [TEXT]`

Sends a report. Without `TEXT` the text is read from standard input. Prints
`report <ID> open: <title>` and exits 0. A report of kind `fig` goes to fig's
own project and prints the same.

`fig reports [--state STATE] [--kind KIND] [--json]`

Lists the first page of up to 100 reports, filtered by the options given, in
the board's order, one line each: `report <ID> <kind> <state>: <title>`. With
none it prints `no reports`. It exits 0.

When the first argument after `report` is `take`, `done` or `decline`, the
command acts on the report with the ID that follows:

| Command | Line printed |
|---|---|
| `fig report take ID` | `report <ID> working` |
| `fig report done ID --revision LABEL` | `report <ID> specced in <LABEL>` |
| `fig report decline ID --reason TEXT` | `report <ID> declined` |

## C-316  Commands: step-back reviews
Serves: J-33
Uses: C-232, EN-301

| Command | Line printed on success |
|---|---|
| `fig review open [--reason TEXT]` | `review <ID> open` |
| `fig review propose ID --title T --problem T --change T --gain T --effort E --kind K` | `proposal <proposal ID> for review <ID>: <title>` |
| `fig review finish ID --summary TEXT` | `review <ID> done: <proposals> proposals` |

All six options of `propose` are required. `take`, `propose` and `finish`
send `worker` from `FIG_WORKER` when it is set and leave it out otherwise.
`fig review take ID` takes the review and prints the line
`# Review <ID> (<trigger>): <reason, or - when it has none>`, then the board's
answer, the review packet, as JSON indented by two spaces with the keys in the
board's order. Each command exits 0 on success.

## C-317  Commands: themes of feedback about fig
Serves: J-34
Uses: C-233, EN-301

`fig themes [--json]` lists the feedback about fig from every project, in the
board's order, one line each:
`<project>:<feedback ID> <theme ID, or - when it has none>: <text>`, with line
breaks inside the text replaced by spaces. With none it prints
`no feedback about fig`. It exits 0.

`fig theme add TITLE --feedback LIST [--json]` makes a theme of the feedback
listed. `fig theme link ID --feedback LIST [--json]` adds the feedback listed
to theme `ID`. `LIST` is `<project>:<feedback ID>` entries separated by commas;
any other form is a usage error. Both print
`theme <ID>: <title> (<N> feedback)`, where `N` counts the theme's feedback
after the change, and exit 0.

## C-318  Commands: drafts and stages
Serves: J-23, J-39
Uses: C-236, C-238, C-215, C-301, EN-301

`fig draft [--spec DIR] [--config FILE] [--note TEXT] [--json]`

Without `--card` or a first argument `publish`, `fig draft` saves the spec as
the project's draft: it sends the files under `DIR` (default `spec`) and the
limits of the project settings file exactly as `fig sync` sends them, with
`note` when given. On success it prints
`saved draft: <a> added, <c> changed, <r> removed`, the lengths of the draft's
three lists, and exits 0. A missing `DIR` is a usage error.

`fig draft publish [--revision LABEL] [--config FILE] [--json]`

Publishes the project's draft, with the revision chosen as `fig sync` chooses
it. Its output and exit code, the delete lines for removed items included, are
those of `fig sync` for the board's answer.

When the board answers `SPEC_INVALID`, both forms print the findings and their
count as `fig sync` does, print nothing on standard error, and exit 1.

`fig stage STAGE [--json]`

`STAGE` is `shape`, `detail` or `building`; any other is a usage error. The
command reads the project list and moves the first project listed, which for
a project token is its own project, to `STAGE`. It prints
`<project ID>: stage <STAGE>` and exits 0.

## C-319  Commands: ways in and the adoption status
Serves: J-37
Uses: C-239, EN-301

`fig adopt way --key KEY --kind KIND --area AREA [--item ID] [--json]` saves
one way in, with `item` null without `--item`.

`fig adopt ways --file FILE [--json]` saves the ways in of the first Markdown
table in `FILE` whose header cells are exactly `Way in`, `Kind`, `Area` and
`Item`, in this order. A table row is split into cells at every `|`, leaving
out the empty text before a leading `|` and after a trailing one. Each row
after the separator row is one way in: cells are trimmed, one pair of
backticks around a whole cell is removed, and an `Item` of `-` or empty is
null. All rows go in one request. A missing file, no such table, a table with
no rows, or a row with another number of cells is a usage error naming the
file, and nothing is sent.

Both print `saved ways in: <N>`, `N` being the number sent, and exit 0.

`fig adopt status [--json]` prints, and exits 0:

1. `adoption: ready` or `adoption: not ready`
2. `ways in: <number of ways in>`
3. for each area, in the board's order:
   `<area>: <settled> of <build_targets> settled, <verified> verified`
4. `disagreements open: <disagreements_open>`
5. for each entry of `missing`: `missing: <text>`
