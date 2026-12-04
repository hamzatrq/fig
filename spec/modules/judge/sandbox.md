# judge: one judge for every project, and checks in sandboxes

## EN-402  Making sandboxes
Uses: D-8, G-19

The judge and the launcher make sandboxes with Railway's API. They read from the
environment:

| Variable | Meaning |
|---|---|
| `RAILWAY_TOKEN` | a Railway project token for the environment the sandboxes run in |
| `RAILWAY_ENVIRONMENT_ID` | that environment's ID |
| `FIG_RAILWAY_API` | the API's address; default `https://backboard.railway.com` |

Requests to `<API>/graphql/v2` are POSTs with the header
`Project-Access-Token: <token>` and a JSON body `{"query": ..., "variables": ...}`.
An answer that is not 200, or holds `errors`, counts as a refusal.

To make a sandbox: the mutation `sandboxCreate(input: SandboxCreateInput!)`
selecting `id` and `status`, with the input
`{"environmentId": ..., "idleTimeoutMinutes": 30, "template": {"instructions": [<commands>]}, "variables": {<name>: <value>}}`.
`template` is left out when there are no commands, `variables` when there are
none. Then the query `sandbox(environmentId: String!, id: String!)` selecting
`status`, every 5 seconds, until it is `RUNNING`. When it is `FAILED` or
`DESTROYED`, or still not `RUNNING` after 20 minutes, the sandbox could not be
made.

To destroy one: the mutation `sandboxDestroy(environmentId: String!, id: String!)`.

## EN-403  Running commands in a sandbox
Uses: EN-402

`POST <API>/api/v1/shell-sessions` with the header `Project-Access-Token` and the
body `{"environmentId": ..., "instanceId": "<sandbox ID>", "kind": "sandbox", "scope": "shell"}`
answers `{"token": ..., "baseUrl": ..., "expiresInSec": ...}`. The requests below
go to `baseUrl` with the header `Authorization: Bearer <token>`; a new token is
fetched before the old one runs out.

To run a command: `POST /http/exec` with
`{"command": ..., "cwd": ..., "sessionName": ..., "timeoutSec": ..., "wait": true}`.
While the answer is 202, `GET /http/exec/<sessionName>?wait=true` until
`running` is false. The command's exit code is the answer's `exitCode`; its
output is read from `GET /http/exec/<sessionName>/logs`, newline-separated JSON
records of type `stdout` and `stderr` in order, ending with one of type `exit`.

To put bytes on a command's standard input: start it with `"stdin": true` and
without `wait`, `POST /http/exec/<sessionName>/stdin?close=true` with the bytes
as the body, then wait for the command as above.

To stop a command: `POST /http/exec/<sessionName>/kill` with `{"signal": "TERM"}`,
then wait for it as above.

A session name is 1 to 64 lower-case letters, digits and `-`, used once per
sandbox. Each sandbox has its own home directory, which `HOME` and `~` name in
its commands.

## C-406  One judge for every project
Serves: J-26, J-27
Uses: C-401, C-404, C-405, EN-206

`fig judge --workdir DIR [--sandbox] [--once] [--interval SECONDS]`

With `--workdir` in place of `--repo`, the judge works as C-401 says, except
that each queue entry is judged in the repository `DIR/<project>` of the
entry's project. When that directory does not exist the judge first clones the
entry's `repo` into it, as C-404 clones, `FIG_GIT_TOKEN` included; later
entries of the project reuse it.

An entry whose `repo` is `null` fails with code `NO_REPO`. When a clone fails the
judge writes `clone failed: <address>, retrying` on standard error, removes what
it created, leaves the entry in the queue and goes on with the next entry.

`--workdir` together with `--repo` or `--source` is a usage error. A judge
started with `--repo` judges only the entries of the first project, the first
one `GET /api/projects` lists, and leaves the others in the queue, so a judge
started for one project keeps working when the owner adds another.

## C-407  Checks run in a sandbox
Serves: J-29
Uses: C-401, C-402, C-403, C-405, EN-401, EN-402, EN-403

With `--sandbox` the judge runs the project's commands in a sandbox instead of
on its own machine. Everything else, reading the settings, finding the test
files, tracing examples and taking fingerprints, it still does in its own
checkout of the commit.

For each queue entry, before its first command, the judge makes a sandbox whose
template commands are the `setup` of the commit's settings, with no variables.
It copies the files of the commit, without the `.git` directory, into the
directory `FIG_SANDBOX_DIR` of the sandbox (default `/work`), and runs each
command there with that directory as current directory and `timeout_seconds` as
its time limit. Exit codes and output count as they do on its own machine. When
the entry is done the sandbox is destroyed, whatever happened.

When the sandbox could not be made the verdict is a fail with code
`SETUP_FAILED` and the reason. When the sandbox service cannot be reached or
refuses anything else, the judge writes `sandbox unavailable, retrying` on
standard error, records no verdict and leaves the entry in the queue; with
`--once` it then exits 2.

The judge's token, `FIG_GIT_TOKEN` and `RAILWAY_TOKEN` never reach a sandbox: not
in a variable, a command, a file or a template. With `--sandbox` and
`RAILWAY_TOKEN` or `RAILWAY_ENVIRONMENT_ID` not set the judge exits 2 with
`error: CONFIG: <VARIABLE> is not set`.
