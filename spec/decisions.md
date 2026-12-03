# Decisions

## D-1  The board is written in Python with FastAPI
Status: assumed

Chosen: Python 3.13 and FastAPI for the board; plain Python standard library for
everything a worker session runs.

Options considered: Python with FastAPI; TypeScript with a Node server.

Because: the owner's current board and test runner are Python with FastAPI and
run on Railway, and a worker-side tool with no dependencies installs in any
vendor's cloud session by copying files.

Would change if: the owner wants the board and its console to share one
TypeScript codebase.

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

Would change if: several board processes must share state, or one board serves
several projects with many concurrent workers. Or brief downtime on deploys becomes a
problem.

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

## D-8  The judge runs in the project's own container
Status: assumed

Chosen: fig provides no judge image. A project that runs its judge as a service
builds a container with its own test tools and fig, and starts the judge with an
empty directory and the address of the project's repository.

Options considered: one judge image for every project; the project's own image.

Because: the judge does not know the project's language, so only the project
knows which tools its tests need.

Would change if: most projects turn out to share one toolchain.
