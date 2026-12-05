# board: data for projects, the overseer and launched sessions

## EN-209  Project
Uses: EN-204, G-17

| Field | Meaning |
|---|---|
| `id` | chosen by the owner when the project is made and never changed: 2 to 40 characters of lower-case letters, digits and `-`, starting with a letter |
| `name` | 1 to 80 characters |
| `repo` | the git address the judge and workers clone, starting with `https://`, `http://` or `file://`, or `null` |
| `branch` | the branch workers commit to; default `main` |
| `delegate` | whether the project's overseer may answer cards for the owner; default false |
| `launch` | whether the launcher starts worker sessions for the project; default false |
| `paused` | whether work on the project is stopped for now; default false |
| `origin` | `idea` when the project started from an idea, `code` when it came with code, or `null` for a project made without saying |
| `stage` | `discover`, `shape`, `detail`, `adopting` or `building` |
| `stages` | the stages it has been in, oldest first, each `{"stage": <stage>, "started_at": <time>, "ended_at": <time or null>}` |
| `base` | the commit of the last submission of the project that got a pass verdict, or `null` before any; a baseline pass never sets it, and a change of `repo` or `branch` makes it `null` |
| `created_at` | time |

A project made with `origin` `idea` starts in `discover`, one made with `code` in
`adopting`, and any other in `building`. The first project and every project
from before stages existed are in `building`, with one entry in `stages`
starting when the project was made.

Each project has its own published spec, targets, cards, submissions, actions
and activity. Every project uses the board's settings. Card IDs and submission IDs are counted across the whole board, so no
two projects share one.

The first project is the one made first. When the board starts on a database
without any project, it makes it: its `id` and `name` are the board's
`project` setting, `main` unless set otherwise, and `repo` is `null`. A database
from before projects existed keeps its spec, targets, cards and activity as the
first project's. Projects are never removed.

## EN-210  Project tokens
Uses: D-9, EN-205, EN-209

The `owner` and `runner` tokens act for the whole board, and so does a
`launcher` token when the board has one. Every other token belongs to one
project:

- the project's `author`, `worker` and `overseer` tokens, which the board makes
  when the project is made and when the owner asks for a new one. A token made
  by the board is `fig_` followed by 40 random lower-case letters and digits. The
  board keeps only its SHA-256 and shows it only in the answer that made it. A
  new token for a role stops the old one working at once;
- the author and worker tokens set in the board's environment, which act for the
  first project as well as its own tokens;
- a session token: a `worker` token made for one session, which stops working
  when the session ends or its time is up.

The owner may have the board make the `runner` or the `launcher` token. The
board then keeps only its SHA-256, and the token set for that role in the
board's environment, and any the board made for it before, stop working.

An `overseer` token may do everything an `author` token may in its project. A
project token used on an endpoint that acts for the whole board is refused with
403 `FORBIDDEN`, except an `overseer` token on the endpoints for themes of
feedback about fig.

## R-203  Which project a request acts on
Uses: EN-209, EN-210

Applies to every request to an endpoint that acts on one project. "Parameter"
is the query parameter `project`. "Same project" is yes when it names the
project the token belongs to.

| Token | Parameter | Same project | => Project |
|---|---|---|---|
| project | absent | any | the token's project |
| project | names an existing project | yes | the token's project |
| project | names an existing project | no | refuse 403 FORBIDDEN |
| project | names no project | any | refuse 404 UNKNOWN_PROJECT |
| board-wide | absent | any | the first project |
| board-wide | names an existing project | any | the named project |
| board-wide | names no project | any | refuse 404 UNKNOWN_PROJECT |

## EN-211  Action taken for the owner
Uses: EN-202, EN-209

A record of something the overseer did that the owner may want to look at
later. As JSON: `{"id": <number>, "at": <time>, "kind": <word>, "card": <card ID or null>, "text": <one sentence>}`.

| `kind` | Recorded when | `text` |
|---|---|---|
| `answered` | the overseer answers a card | `Answered card <ID> with "<label of the option>": <note>` |
| `published` | the overseer publishes a spec | `Published <revision>: <c> created, <ch> changed, <r> removed` |

Each project has its own actions; IDs increase in the order they are recorded.

## EN-212  Connection
Uses: D-10, D-11, G-21

The board holds at most one secret for each of these names:

| Name | Used for | What the owner gives |
|---|---|---|
| `claude` | sessions of vendor `anthropic` | the token printed by `claude setup-token` |
| `codex` | sessions of vendor `openai` | the contents of `~/.codex/auth.json` after `codex login --device-auth` |
| `github` | cloning and pushing every project's repository | a GitHub token allowed to read and push those repositories |

A value is 1 to 20000 characters. Connections belong to the whole board. As
JSON a connection is `{"name": <name>, "set": <true or false>, "updated_at": <time or null>}`;
only an answer to the launcher token adds `"value": <the secret or null>`.

## EN-213  Session
Uses: EN-209, EN-210, G-20

| Field | Meaning |
|---|---|
| `id` | a number, increasing in order of creation, counted across the whole board |
| `project` | project ID |
| `vendor` | `anthropic` or `openai` |
| `worker` | the session's worker name: `claude-<id>` for `anthropic`, `codex-<id>` for `openai` |
| `sandbox` | the sandbox the session runs in, as the launcher reported it, or `null` |
| `started_at`, `ends_at` | times; `ends_at` is when its time is up |
| `ended_at` | time it ended, or `null` |
| `exit_code` | the session's exit code, or `null` |
| `tail` | the last 4000 characters of its output, or `null` |
| `review` | the ID of the step-back review the session was started for, or `null` |
| `stop_requested_at` | time the owner asked for the session to be stopped, or `null` |

A session is running while `ended_at` is `null` and `ends_at` is later than now.
