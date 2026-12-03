# client: data

## EN-301  Client configuration, output and exit codes
Uses: EN-205, D-6

The client commands read their configuration from the environment:

| Variable | Needed by | Meaning |
|---|---|---|
| `FIG_BOARD_URL` | every command | address of the board, such as `https://board.example.com` |
| `FIG_TOKEN` | every command | the token for the role the session has |
| `FIG_WORKER` | `claim`, `submit`, `ask` | the worker's name |
| `FIG_VENDOR` | `claim` | the worker's vendor |

A command checks the variables it needs in the order of the table, before it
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
