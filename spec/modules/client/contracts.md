# client: contracts

## C-301  Command: publish the spec
Serves: J-2, J-39
Uses: C-201, EN-301, EN-108, EN-401

`fig sync [--spec DIR] [--config FILE] [--revision LABEL] [--json]`

Sends every `.md` file under `DIR` (default `spec`) to the board as one publish,
with paths relative to `DIR`. The limits come from the project settings file;
without one no limits are sent. The revision is `LABEL`; without `--revision` it
is the output of `git rev-parse HEAD` run in the current directory, or
`unversioned` when that fails.

On success it prints
`synced <revision>: <items> items, <c> created, <ch> changed, <r> removed, <u> unchanged`
and exits 0. After it, for each removed target that is a test target, in the
board's order, it prints
`Delete the tests of removed item <item ID>: <test_dir>/test_<slug>.py and <test_dir>/test_<slug>_*.py`,
the item's test files by the judge's naming, where `test_dir` is the judge
setting of that name read from the same project settings file (default
`tests/spec`) and the slug is the judge's slug of the item.

When the board answers `SPEC_INVALID` it prints one line per finding in the form
C-201's findings have under `fig spec lint`, namely
`<file>:<line> <CODE> <item ID or -> <message>`, then `findings: <N>`, prints
nothing on standard error, and exits 1.

A missing `DIR` is a usage error.

## C-302  Command: claim work
Serves: J-3
Uses: C-202, EN-301, EN-104

`fig claim [--target ID] [--wait SECONDS] [--interval SECONDS] [--json]`

Claims a target for the worker named by the environment.

When a target is returned it prints, and exits 0:

1. the line `# <target ID> (<kind>) attempt <attempts + 1> of <attempt_budget>, state <state>`
2. the reminder
3. when there is feedback, the line `## Feedback from earlier attempts` and one
   line `- <text>` per entry, with line breaks inside an entry replaced by spaces
4. the packet as text

When no target is returned it exits 3 and prints one line that depends on the
answer's `in_progress`:

| `in_progress` | Line |
|---|---|
| 0 | `nothing to claim` |
| 1 | `nothing to claim yet: 1 target in progress` |
| N, more than 1 | `nothing to claim yet: <N> targets in progress` |

With `--wait` it instead asks again every `--interval` seconds (default 5) until
a target is returned or `SECONDS` have passed; the line then follows the last
answer. With `--json` it prints the board's answer unchanged instead of the
line, also when no target is returned.

## C-303  Command: hand work in
Serves: J-4, J-5, J-20
Uses: C-203, C-205, C-210, EN-301

`fig submit [--target ID] [--commit ID] [--note TEXT] [--dispute TEXT] [--json]`

Hands in a target for the worker named by the environment.

Without `--target` it uses the target the worker holds in `claimed`, found by
listing targets; when there is none it prints `nothing to submit` and exits 3.
This is settled before the commit is looked for.

Without `--commit`, and without `--dispute`, it uses the output of
`git rev-parse HEAD` run in the current directory; when that fails it exits 2
with `error: CONFIG: no commit` on standard error.

On success it prints
`submitted <target ID> at <first 12 characters of the commit> (attempt <attempts> of <attempt_budget>)`.

With `--dispute` it prints `disputed <target ID>: card <card ID> opened`.

## C-304  Command: ask the owner
Serves: J-6
Uses: C-206, C-207, C-210, EN-301

`fig ask --question TEXT --option KEY=LABEL ... --recommended KEY [--flip TEXT] [--target ID] [--blocking] [--wait SECONDS] [--interval SECONDS] [--json]`

`fig ask --card ID [--wait SECONDS] [--interval SECONDS] [--json]`

The first form asks a question; `--option` is given once per option. Without
`--target` the question is about the target the worker holds in `claimed`, or
about no target when there is none.

The second form looks at a card that already exists.

Both forms then print, and exit, by the card's status:

| Card | Output | Exit code |
|---|---|---|
| Answered by the owner | `answer: <key> (<label>)` and, when there is a note, `note: <note>` | 0 |
| Answered by the budget | `answer: <key> (<label>)` and `assumed: the question budget is used up` | 0 |
| Open, no `--wait` | `card <ID> open` | 0 |
| Still open after waiting | `card <ID> open` | 3 |

With `--wait` the command reads the card again every `--interval` seconds
(default 5) until it is answered or `SECONDS` have passed.

## C-305  Command: read an item
Serves: J-7
Uses: C-211, EN-301

`fig show <ID> [--json]`

Prints what the board holds for one item:

1. the item's heading line `## <ID>  <title>`, then its body
2. when examples check it, the line `Examples:` and one line `  <ID>  <title>` each
3. when other items link to it, the line `Used by: <IDs separated by ", ">`
4. when it has targets, the line `Tests: <state>  Build: <state>`

## C-306  Command: project status
Serves: J-7
Uses: C-209, C-247, EN-301

`fig status [--json]`

Prints:

1. `<revision>: <items_verified> of <items_total> items verified, <cards_open> cards open, questions <questions_used>/<question_budget>`
2. for each journey with status `in`: `<journey ID> <title>: <items_verified>/<items_total>`
3. under it, the line `  journey test: <state>`, the `state` of the journey's
   `test` (`none`, `unwritten`, `not_run`, `passing` or `failing`), with
   `, done` added when the journey's `done` is true
4. under each journey, for each of its items: `  <item ID> test=<state> build=<state>`

Before any spec is published it prints `no spec published` and exits 0.
