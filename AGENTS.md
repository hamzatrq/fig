# Working in this repository

fig is built with its own method. The spec in `spec/` is the source; the code is
its output. Read `spec/product.md` first.

## The two kinds of work

Every contract (`C-…`) and screen (`S-…`) in the spec has two targets.

**Test target — you write the tests for one item.**

- Work only from the item's packet: the item, the journeys it serves, the
  examples that check it, and what those link to with `Uses`.
- Put the tests in `tests/spec/test_<slug>.py` (or `test_<slug>_<anything>.py`),
  where the slug is the item ID in lower case with `_` for `-`: `c_101` for
  `C-101`.
- Cover every example that checks the item and write its ID (such as `E-101`) in
  the test's name, docstring or a comment.
- Tests are black-box. Reach fig only through the harness in `tests/conftest.py`:
  the command line, the board's HTTP interface, a browser page. Never import
  from `fig` inside a spec test and never look at `src/`.
- Assert what the spec states and nothing it leaves open.
- Do not write implementation code.

**Journey test target (`J-<n>.test`) — you write the end-to-end test of one journey.**

- Work from the journey's packet: the journey, its flow table and the items in it.
- Put the tests in `tests/spec/test_j_<n>.py`, one test per flow step, in order,
  named after the step. Drive each step the way its own actor would: the command
  line, the board's HTTP interface, the browser; a judge step by running
  `fig judge --once`. Check a board step by its effect through HTTP. No
  shortcuts into storage.
- The tests fail until the journey's items are built; they only have to be
  collected. The judge runs them on the latest code apart from any verdict.

**Build target — you make one item's locked tests pass.**

- Never edit anything under `tests/spec/`, `tests/conftest.py`,
  `tests/fixtures/` or `spec/`.
- If a locked test contradicts the packet, do not work around it. Stop and
  dispute it with one concrete case: which test, which spec sentence, what
  input, what each expects.
- Keep earlier items working: the tests of every verified item still have to pass.

## Handing in

Before `submit`, fetch and rebase onto the latest head of the branch. The judge
gives back any hand-in that does not contain the project's latest verified
work (verdict `stale`). It costs no attempt: the target goes back to `ready`
with the report saying why, so claim again, rebase and submit.

## Done

Nothing is done because someone says so. A target is done when the judge ran
the checks for it and recorded a pass.

## Changing the spec

Only the author and the overseer change `spec/`. A packet holds items only, never
the loose lines at the top of a file, so the shared setup that examples rely on
(the shop spec, the cast, a clock, a fake service) is a term (`G-…`) at the top
of the examples file, and every example that relies on it lists it in `Uses`.
Run `fig spec lint` before publishing; packets stay under the `packet_words`
limit in `fig.toml`.

## Where code lives

| Path | Holds | May import |
|---|---|---|
| `src/fig/specs/` | reading, checking, packets, targets; `cli.py` for `fig spec …` | standard library only |
| `src/fig/client/` | `fig sync`, `claim`, `submit`, `ask`, `show`, `status`, `init`, `whoami`, `skill` in `cli.py`; the skill text in `skill/SKILL.md` | standard library, `fig.specs` |
| `src/fig/judge/` | `fig judge` in `cli.py` | standard library, `fig.specs`, `fig.client` |
| `src/fig/board/` | the web application (`app.py` with `create_app`), `cli.py` for `fig board serve`, `static/` for the console | anything, including `fig.specs` |
| `src/fig/cli/main.py` | the command dispatcher; every command is already listed, do not change | standard library |
| `console/` | the console, a React application in TypeScript (D-12); read `console/README.md` before working in it | its pinned npm packages only |

Each module's `cli.py` exposes `main(argv: list[str]) -> int`. `argv` is the
whole argument list including the command word; the return value is the exit code.

## Checks

```bash
python -m pytest -q tests/unit
```

```bash
python -m pytest -q tests/spec/test_c_101.py
```

```bash
tools/gate
```

The console's own checks, which the judge also runs on every build:

```bash
npm --prefix console ci && npm --prefix console run verify
```

Browser tests open the console's build in `src/fig/board/console/`; the
`console_build` fixture makes it when it is missing or out of date. Use
`axe_violations(page)` and `scrolls_sideways(page)` from `tests/conftest.py` for
the accessibility and responsive checks, and `page_at(width, dark=..., touch=..., reduced_motion=...)`
for other sizes and the dark colour scheme.
