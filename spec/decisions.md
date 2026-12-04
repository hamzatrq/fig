# Decisions

## D-1  The board is written in Python with FastAPI
Status: assumed

Chosen: Python 3.13 and FastAPI for the board; plain Python standard library for
everything a worker session runs. The console the board serves is a separate
TypeScript application.

Options considered: Python with FastAPI; TypeScript with a Node server.

Because: the owner's current board and test runner are Python with FastAPI and
run on Railway, and a worker-side tool with no dependencies installs in any
vendor's cloud session by copying files.

Would change if: the board's own logic starts needing what only the console's
libraries offer.

## D-2  The board stores its state in one SQLite file
Status: assumed

Chosen: SQLite.

Options considered: SQLite; PostgreSQL.

Because: one owner, one project and a few dozen agents is a small load; a single
file needs no second service and makes every test start from an empty database.

On Railway the database file must live on a volume (for example `FIG_DB=/data/fig.db`
with a volume mounted at `/data`); without one it is lost on every redeploy. A
service with a volume runs as one instance and is down for a few seconds on each
redeploy, which a board can afford: a command that finds the board down exits with
`UNREACHABLE` and is simply run again, and leases are an hour long.

One board serving several projects keeps the one file: a few projects with
a few workers each is still a small load.

Would change if: several board processes must share state, or the projects
together keep more than about fifty workers busy. Or brief downtime on deploys
becomes a problem.

## D-3  All workers commit to one integration branch
Status: assumed

Chosen: workers commit to one shared branch and submit a commit ID from it. The
judge checks that commit, which contains every earlier commit.

Options considered: one shared branch; a branch per target merged by a queue.

Because: tests live in one file per item and only one build per module is in
flight, so workers rarely touch the same file. A merge queue is a later journey.

Would change if: workers are seen overwriting each other's files.

## D-4  Four fixed roles, one shared secret each
Status: assumed

Chosen: the roles `owner`, `author`, `worker` and `runner` each have one secret
token given to the board through its environment. Worker names are chosen by the
workers themselves.

Because: the board serves one owner. Separate secrets stop a worker from
recording its own verdict, which is the one thing that must not be possible.

Would change if: more than one person uses the same board.

## D-5  The board can be created inside a test with its own database and clock
Status: confirmed

Chosen: the Python function `fig.board.app.create_app(db_path, tokens,
config=None, clock=None)` returns the complete web application. `tokens` maps
each role name to its secret. `config` maps setting names to values. `clock` is
a function returning the current time as a timezone-aware UTC datetime; when it
is not given the real time is used. Every time-dependent behaviour reads the
time through `clock`.

Because: tests must control time to check leases and must start from an empty
database.

## D-6  The worker-side and judge-side commands use only the standard library
Status: confirmed

Chosen: the code under `fig.specs`, `fig.client`, `fig.judge` and `fig.cli`
imports nothing outside the Python standard library and other `fig` packages
from that same list.

The command dispatcher in `fig.cli` loads the module for a command by name only
when that command is used, so `fig board serve` is the only command that needs
the board's web framework installed.

Because: these run inside vendor cloud sessions and must work by copying files.

## D-7  The judge does not know the project's language
Status: confirmed

Chosen: the judge runs shell commands taken from the project's own `fig.toml`
inside a temporary checkout of the submitted commit.

Because: fig builds many products in different languages.

## D-8  The judge runs the project's commands in a sandbox
Status: assumed

Chosen: the judge can run the project's commands either on its own machine, as
before, or each time in a fresh Railway sandbox made from setup commands the
project lists in its `fig.toml`. Run as a service for several projects, the judge
uses sandboxes, and its own container holds only fig and git.

Options considered: the project's own container for the judge; one judge image
for every project; a sandbox per check.

Because: one judge serves every project, and only each project knows
which tools its tests need. A sandbox also keeps the judge's token away from the
code being checked: a test that reads the environment finds nothing to forge a
verdict with. A trial run of fig's own 196 tests in a sandbox took two minutes
and cost well under a cent.

Would change if: sandboxes start too slowly for a project's checks, or the owner
leaves Railway.

## D-9  Projects have tokens of their own, made by the board
Status: assumed
Uses: D-4

Chosen: the `owner` and `runner` tokens of D-4 stay board-wide. Each project has
its own `author`, `worker` and `overseer` tokens, which the board makes, shows
once and keeps only as fingerprints. The `author` and `worker` tokens set in the
board's environment act for the first project.

Because: one owner runs several projects; a token that leaks reaches one project
only, and a project token can be replaced without touching the others.

Would change if: projects belong to different people.

## D-10  Workers run as headless sessions on the owner's own subscriptions
Status: assumed

Chosen: the launcher starts Claude Code with a token from `claude setup-token`
and Codex with the owner's ChatGPT login, each in its own sandbox. Antigravity is
not launched; the owner uses it interactively, as the overseer.

Options considered: vendor API keys; Railway's own cloud-agent tasks; the
vendors' command-line tools on the owner's subscriptions.

Because: the owner pays for subscriptions, not API use. Claude Code and Codex
support signing in without a browser on the machine; Antigravity does not, and
its maker does not invite running it unattended.

Would change if: a vendor stops allowing its subscription to be used this way,
or Antigravity gets a supported headless sign-in.

## D-11  The board keeps the connections' secrets and never shows them again
Status: assumed

Chosen: the owner pastes each connection's secret into the console once. The
board stores it in its database and hands it only to the launcher's token.

Because: the owner sets everything up from the console, without editing service
variables. The database already holds the project fingerprints and sits on a
private volume.

Accepted risk: every session gets the one `github` connection, which can push to
every project's repository, and an agent can read the subscription logins in its
own sandbox. The owner's projects trust each other's workers.

Would change if: more than one person can reach the board's database, or one
project's workers must not reach another project's repository.
