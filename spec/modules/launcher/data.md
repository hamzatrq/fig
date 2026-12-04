# launcher: data

## EN-601  Launcher configuration
Uses: EN-402, EN-301

`fig launch --workdir DIR [--once] [--interval SECONDS]` reads from the
environment:

| Variable | Meaning |
|---|---|
| `FIG_BOARD_URL`, `FIG_TOKEN` | the board's address and the launcher token |
| `RAILWAY_TOKEN`, `RAILWAY_ENVIRONMENT_ID`, `FIG_RAILWAY_API` | as for making sandboxes |
| `FIG_SESSION_HOURS` | how long a session may run: a whole number of hours from 1 to 12; default 3 |

A missing variable without a default, or a value of the wrong form, such as a
`FIG_SESSION_HOURS` that is not a whole number from 1 to 12, makes the
command exit 2 with `error: CONFIG: <VARIABLE> is not set` or
`error: CONFIG: <VARIABLE> is not valid` before it contacts the board. Board
refusals and an unreachable board are reported as the client commands report
them. The launcher uses only the Python standard library.

## EN-602  A vendor's session in a sandbox
Uses: EN-212, EN-213, D-10

Every session's sandbox gets these variables: `FIG_BOARD_URL`, `FIG_TOKEN` (the
session token), `FIG_WORKER` and `FIG_VENDOR` (the session's), `GIT_AUTHOR_NAME`
and `GIT_COMMITTER_NAME` (the worker name), `GIT_AUTHOR_EMAIL` and
`GIT_COMMITTER_EMAIL` (`<worker>@fig.invalid`), and, when the `github`
connection is set, `FIG_GIT_TOKEN` holding it. Then, by vendor:

| Vendor | Connection | Also given | Command |
|---|---|---|---|
| `anthropic` | `claude` | the variable `CLAUDE_CODE_OAUTH_TOKEN` set to the connection | `claude -p "<prompt>" --dangerously-skip-permissions` |
| `openai` | `codex` | the file `~/.codex/auth.json` holding the connection, readable by its owner only | `codex exec --dangerously-bypass-approvals-and-sandbox "<prompt>"` |

The prompt of a worker's session is: `You are a fig worker for this repository. Use the fig skill: run whoami, then claim a target, do the work, commit, push and submit, and keep going until claim says there is nothing to claim. Before you stop, run fig retro.`

The project's repository is cloned at its `branch` into `~/repo` in the
sandbox, and when `FIG_GIT_TOKEN` is set git there is set up so that fetching
and pushing to that address authenticate with user name `x-access-token` and
`FIG_GIT_TOKEN` as password. The command runs in `~/repo` under the session name
`agent`.

Before the launcher sends a session's `tail` to the board it replaces every
connection value and the session token in it with `[hidden]`.
