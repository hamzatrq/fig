# fig

A build system for specs.

The spec is the source. Coding agents are the compiler. fig keeps track of every
contract and screen in the spec, and of two pieces of work for each: its tests
and its build. Nothing is done because an agent says so: a target is done when
fig's judge checked out the commit, ran the locked tests and they passed.

```
 author ──fig sync──▶ ┌──────────┐ ◀──fig claim / submit / ask── worker sessions
                      │  board   │                               (any vendor, any device)
 owner ──browser────▶ │ (web app)│ ◀──queue / verdicts────────── fig judge
                      └──────────┘                               (runs the project's tests)
```

## What it does

- **Checks a spec before anyone builds from it.** `fig spec lint` finds broken
  links, items nothing needs, lifecycles with missing cases, decision tables
  with gaps or overlaps, examples that check nothing, and items too long to
  hand to an agent.
- **Works out the work.** Every contract and screen in scope becomes a test
  target and a build target. A build waits for its tests and for what it uses.
- **Hands each agent exactly what it needs.** `fig claim` returns one target
  and its packet: the item, the journeys it serves, its examples, and
  everything they link to.
- **Keeps agents honest.** Tests are written first, by a different vendor than
  the build. Once verified they are locked by content fingerprint. A build
  that edits them, breaks an item verified earlier, or fails its tests is
  rejected by the judge, not by another agent's opinion.
- **Stops loops.** Three failed attempts and a target stops being handed out
  and comes to you as one card. Questions to you are capped; past the cap the
  board takes the recommended option and records it as an assumption.
- **Knows what changed.** Publish an edited spec and only the targets whose
  packet changed go back to unbuilt.
- **Reminds each session of its job.** `fig whoami` says who the session is
  and what it holds; the installed hook runs it after every compaction.
- **Shows you the state in plain words** at `/` of the board: coverage per
  journey, and an inbox of questions you answer with one press.

## Quick start

Board (any machine; on Railway, mount a volume at `/data`):

```bash
pip install "fig[board] @ git+https://github.com/hamzatrq/fig"
```

```bash
export FIG_OWNER_TOKEN=… FIG_AUTHOR_TOKEN=… FIG_WORKER_TOKEN=… FIG_RUNNER_TOKEN=…
export FIG_DB=/data/fig.db
fig board serve --host 0.0.0.0
```

Or deploy the `Dockerfile` in this repository (Railway builds it as is): set the
four tokens as variables, each a different random string, and mount a volume
at `/data`. The board serves on `$PORT` and answers `/healthz` for health checks.

Your project needs a `spec/` directory in fig's format (see `spec/` here for a
full example: fig's own spec) and optionally a `fig.toml` (see this repository's).

```bash
fig spec lint
```

```bash
FIG_BOARD_URL=… FIG_TOKEN=<author token> fig sync
```

Judge (where the project's tests can run):

```bash
FIG_BOARD_URL=… FIG_TOKEN=<runner token> fig judge --repo /path/to/project
```

Agent sessions: run this once in the project and commit the result.

```bash
fig skill install
```

It writes a skill to `.agents/skills/fig/` (read by Codex, Gemini CLI and
Antigravity) and `.claude/skills/fig/` (read by Claude Code), each with a
self-contained `fig.pyz` that needs only Python, plus a Claude Code hook that
runs `whoami` when a session starts, resumes or is compacted. A session asks
you once for the board address and a worker token and saves them with
`fig init`. Nothing has to be installed in the vendor's session.

## The spec format, in one screen

Items are Markdown headings with an ID: `## C-7  Cancel an order`. The prefix is
the kind: `J` journey, `G` term, `D` decision, `EN` entity, `L` lifecycle,
`R` rule, `C` contract, `S` screen, `I` invariant, `E` example. Lines right
under the heading link items: `Serves: J-2`, `Uses: EN-1, L-1`, `Checks: C-7`.
Lifecycles and rules are tables that fig checks for missing and overlapping
cases. Journeys carry `Status: in | later | never`; that list is the scope.
The full definition is `spec/modules/specs/`.

## How fig was built

fig was built with its own method before it existed: the spec first, one blind
review round, tests written from the spec by separate agents, builds by other
agents against locked tests, verdicts by running the tests. The record,
including the one dispute and the one spec change that came up, is
[`bootstrap/board.md`](bootstrap/board.md). Once it ran, fig published its own
spec to its own board and its own judge re-verified all 54 of its targets.

## Development

```bash
pip install -e ".[board,dev]"
```

```bash
tools/gate
```

`tools/gate` runs the unit checks and every acceptance test. The acceptance
tests in `tests/spec/` are locked; see [`AGENTS.md`](AGENTS.md) for the rules.
