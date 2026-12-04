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
  in, asking the owner, or giving feedback. Commands are written as
  `python3 <this folder>/scripts/fig.pyz <command>`; the tools named `fig_...`
  are preferred when the session has them, and every `wait` runs in the
  background. The body says, in this order:
  1. run `whoami` first; when it reports missing configuration, ask the person
     once for the board address and token and save them with `init`;
  2. the loop of `claim`, work, commit and push, `submit`. After a line
     starting `nothing to claim yet:`, run `wait --for work --timeout 600`,
     then `claim`; after six such waits time out in a row, tell the person
     what is in progress and stop. After exactly `nothing to claim`, stop and
     tell the person;
  3. the rules for test and build targets of `AGENTS.md`; in adoption, a test
     records what the code does now, and build targets are never claimed;
  4. `ask`, with `wait --for answer:<card ID>` for a blocking one, and
     `submit --dispute`; `show` and `status` for reading;
  5. `feedback` as soon as something slows the work or could be better, and
     `retro` at the end of every session;
  6. for the project's overseer: skip `whoami` and `init`; keep the address
     and overseer token in its own `FIG_BOARD_URL` and `FIG_TOKEN`, not in the
     settings file; repeat `wait --for card`, study each card, then `draft`
     with reasons, or `answer` when allowed; fix a wrong spec, run
     `spec lint` and publish with `sync`; take reports with `report take`,
     make the change R-204 gives for its kind (the text copies R-204), close
     it with `report done`; before building, save work with `draft --spec`
     and move on with `stage` when the owner agrees; group
     feedback about fig with `themes` and `theme add`; never claim or submit.
- `scripts/fig.pyz`: a Python zip application holding every `fig` command
  except `fig board`. It runs on Python 3.11 or newer with nothing else
  installed. `fig board` from it exits 2, with `full installation` in its
  message on standard error. Building it twice from the same fig gives the same bytes.
