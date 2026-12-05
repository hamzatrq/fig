# client: data

## EN-301  Client configuration, output and exit codes
Uses: EN-205, D-6

The client commands read their configuration from the environment and, for a
variable the environment does not set, from the settings file:

| Variable | Needed by | Meaning |
|---|---|---|
| `FIG_BOARD_URL` | every command that talks to the board except `init` | address of the board, such as `https://board.example.com` |
| `FIG_TOKEN` | every command that talks to the board except `init` | the token for the role the session has |
| `FIG_WORKER` | `claim`, `submit`, `ask`, `whoami`, `wait --for work` | the worker's name |
| `FIG_VENDOR` | `claim`, `whoami`, `wait --for work` | the worker's vendor |

`init`, `skill install`, `mcp`, the `spec` commands and `board serve` check
none of these variables. A command checks the variables it needs in the order of the table, before it
contacts the board, and reports only the first one that is missing.

Every client command accepts `--json`. It changes one thing: after a successful
answer from the board, the command prints the body of the last answer it
received, unchanged, instead of the plain text. Exit codes stay the same, and
refusals and findings are reported as without it. A command that stops before
contacting the board for its main request prints nothing with `--json`.

| Situation | Exit code | Standard error |
|---|---|---|
| The command did what was asked | 0 | - |
| The board refused | 1 | `error: <CODE>: <message>` from the refusal |
| A needed variable is not set | 2 | `error: CONFIG: <VARIABLE> is not set` |
| The arguments are wrong | 2 | a usage message |
| The board cannot be reached | 2 | `error: UNREACHABLE: <address>` |
| There is nothing to do or the wait ran out | 3 | - |

## EN-302  Settings file
Uses: EN-301

The settings file is `~/.fig.env`, or the file named by the environment variable
`FIG_CONFIG` when it is set. Each line is `NAME=value` for one of the four
variables of EN-301; other lines are ignored. A variable set in the environment
wins over the file. A missing file is the same as an empty one.

## EN-303  Skill bundle
Uses: EN-301, EN-302, EN-306, G-5

The skill bundle is a folder named `fig` holding two files:

- `SKILL.md`: instructions for an agent session. It starts with a front matter
  block (a line `---`, the lines `name: fig` and `description: <one sentence>`,
  a line `---`). The description says to use the skill when working on a
  project built with fig: claiming, building or testing a target, handing work
  in, asking the owner, giving feedback, reporting, overseeing or reviewing.
  Commands are written as `python3 <this folder>/scripts/fig.pyz <command>`.
  The text says to prefer the tools named `fig_...` when the session has them,
  and to wait only with the `wait` command run in the background, never
  through a tool. The body says, in this order:
  1. run `whoami` first; when it reports missing configuration, ask the person
     once for the board address and token and save them with `init`;
  2. the loop of `claim`, work, commit, fetch and rebase onto the head of the
     project's branch, which holds the latest pass, push, `submit`. A hand-in
     given back as `stale` costs no attempt and returns the target to
     `ready`: the session just claims again and rebases what it gets. After a line
     starting `nothing to claim yet:`, run `wait --for work --timeout 600`,
     then `claim`; after six such waits time out in a row, tell the person
     what is in progress and stop. After exactly `nothing to claim`, stop and
     tell the person;
  3. the rules for test and build targets of `AGENTS.md`, and those for
     journey targets of EN-306; in adoption, a test records what the code does
     now, and build targets are never claimed;
  4. `ask`, with `wait --for answer:<card ID>` for a blocking one, and
     `submit --dispute`; `show` and `status` for reading;
  5. `feedback` as soon as something slows the work or could be better, with
     `--about` `spec`, `setup`, `tools`, `work` or `fig`; `report` with its
     kind for a bug, a missing feature or another problem found on the way;
     and, in a worker session only, `retro` before it stops;
  6. the sections for the overseer and for reviewers.
- `scripts/fig.pyz`: a Python zip application holding every `fig` command
  except `fig board`. It runs on Python 3.11 or newer with nothing else
  installed. `fig board` from it exits 2, with `full installation` in its
  message on standard error. Building it twice from the same fig gives the
  same bytes.

## EN-305  Skill text for the overseer and reviewers
Uses: EN-303, G-18

The last two sections of the skill's `SKILL.md`:

- For a session the person makes the project's overseer. It skips `whoami`
  and `init` and keeps the board address and overseer token in its own
  `FIG_BOARD_URL` and `FIG_TOKEN`, not in the settings file worker sessions
  use. Its loop: handle what `inbox`, `reports --state open` and `notes` list,
  then run `wait --for card`, `wait --for report` and `wait --for note` in the
  background and start again when one ends. A note is an instruction from the
  owner: it does what the note asks within the overseer's rights, then marks
  it with `note read`. For a card it looks into the code, the spec and the board,
  then runs `draft` with its reasons, or `answer` when the person has let it.
  When the spec is wrong it edits it, runs `spec lint` and publishes with
  `sync`. It takes a report with `report take`, makes the change the triage
  rule `R-204` gives for its kind (the text copies that rule's table), and
  closes it with
  `report done --revision`. Before the project builds it saves its work with
  `draft --spec` and moves it on with `stage` once the owner agrees. In a
  project in adoption it lists every way into the code with `adopt ways` and
  follows `adopt status` until it is ready. It groups feedback about fig with
  `themes` and `theme add`. It never claims or submits work and runs no
  `retro`.
- For a step-back reviewer: take the review it was given, or one that
  `wait --for review` finds, with `review take`; study the packet and the
  repository; trace each journey in scope through the code along its flow,
  step by step, and `review propose` every break found; `review propose` each
  other change that would get the work done faster, however far from the
  current way of working; end with `review finish --summary`.

## EN-306  Skill text for journey targets
Uses: EN-303, EN-109

The part of the skill's `SKILL.md` for a journey target `J-<n>.test`, whose
packet is the journey, its flow and the items of the flow:

- the tests go in `tests/spec/test_j_<n>.py`;
- there is one test function for each step of the flow, in the flow's order,
  with the step's label in its name;
- each step is driven as the step's own actor would drive it, through the
  command line, the board's HTTP interface or the browser only, never by
  importing fig; a step whose actor is the board is checked by its effect,
  read through the board's HTTP interface; a step whose actor is the judge is
  driven by running `fig judge --once`;
- they are expected to fail until the items of the flow exist, but they must
  be collected without errors, since collecting them is what the judge checks
  before locking them.
