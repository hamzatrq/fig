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
Uses: EN-301, EN-302, G-5, G-18, R-204

The skill bundle is a folder named `fig` holding two files:

- `SKILL.md`: instructions for an agent session. It starts with a front matter
  block (a line `---`, the lines `name: fig` and `description: <one sentence>`,
  a line `---`). The description says to use the skill when working on a
  project built with fig: claiming, building or testing a target, handing work
  in, asking the owner, giving feedback, or finding out what the session is
  working on. Every command is written as
  `python3 <this folder>/scripts/fig.pyz <command>`; the text says to prefer
  the tools whose names start with `fig_` when the session has them, and to run
  every `wait` in the background. The body tells the session, in this order:
  1. to run `whoami` first and, when it reports missing configuration, to ask
     the person once for the board address and token and save them with `init`;
  2. the work loop of `claim`, doing the work, committing and pushing, and
     `submit`. When `claim` prints a line starting `nothing to claim yet:`, the
     session runs `wait --for work --timeout 600` and claims again when it
     ends; after six waits in a row that time out it tells the person what is
     in progress and stops. Only a line that is exactly `nothing to claim`
     means to stop at once and tell the person;
  3. the rules for test targets and build targets of `AGENTS.md`; in a project
     in adoption, a test records what the code does now, and build targets are
     never claimed;
  4. when and how to `ask`, waiting for a blocking answer with
     `wait --for answer:<card ID>`, and to `submit --dispute`; `show` and
     `status` for reading;
  5. to run `feedback` as soon as something in the spec, the setup, its tools,
     the work or fig slows it down or could be better, and to end every
     session with `retro`;
  6. a last section for a session the person makes the project's overseer. It
     skips `whoami` and `init` and keeps the board address and the overseer
     token in its own `FIG_BOARD_URL` and `FIG_TOKEN`, not in the settings
     file that worker sessions use. It runs `wait --for card` again and again;
     for each card it looks into the code, the spec and the board, then runs
     `draft` with its reasons, or `answer` when the person has let it answer
     for them. When the spec is wrong it edits it, runs `spec lint` and
     publishes with `sync`. It takes open reports with `report take`, makes
     for each kind the change the triage table names (repeated in the text),
     and closes them with `report done`. Before building it saves its work
     with `draft --spec` and moves the project on with `stage` once the owner
     agrees. It groups feedback about fig with `themes` and `theme add`. It
     never claims or submits work.
- `scripts/fig.pyz`: a Python zip application holding every `fig` command
  except `fig board`. It runs on Python 3.11 or newer with nothing else
  installed. `fig board` from it exits 2 with a message on standard error that contains
  `full installation`. Building it twice from the same fig gives the same bytes.
