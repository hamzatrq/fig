---
name: fig
description: Use when working on a project built with fig: claiming, building or testing a target, handing work in, asking the owner a question, or finding out what this session is working on.
---

# Working on a fig project

fig keeps a board of targets. Each buildable item of the spec has two: a test
target (write its tests) and a build target (make those tests pass). You claim
one target at a time, do it, and hand it in. A program called the judge checks
your work. Nothing is done because you say so; it is done when the judge
records a pass.

Every command below is `python3 <this folder>/scripts/fig.pyz <command>`.
`<this folder>` is the folder that contains this SKILL.md. It needs only
Python 3.11 or newer.

## 1. Find out who you are

Run `whoami` when you start, after any break or compaction, and whenever you
are unsure what you are doing. It tells you your worker name and the target you
hold, and repeats its instructions.

If it reports missing configuration, ask the person once for the board address
and the worker token. Choose the rest yourself: a worker name of the form
`<vendor>-<short word>` (for example `anthropic-fern`) and your vendor as one
lower-case word (`anthropic`, `openai`, `google`). Then save them once:

    init --url <board address> --token <token> --worker <name> --vendor <vendor>

Run `whoami` again. Do not ask the person for these again.

## 2. The work loop

1. `claim --wait 600` takes the next target and prints your instructions and
   the packet: the item, the examples that check it, and what they link to.
   Work only from the packet. If it prints a line starting
   `nothing to claim yet:`, run `claim --wait 600` again; after six such lines
   in a row, tell the person what is in progress and stop. Only a line that is
   exactly `nothing to claim` means to stop at once and tell the person.
2. Do the work (see section 3).
3. Commit, and push to the shared integration branch. Pull first if the push is
   refused; other workers push to the same branch.
4. `submit` hands in the commit you are on. The judge then checks it.
5. Go back to step 1. You do not wait for the verdict. A target that fails goes
   back on the board with the judge's report, and whoever claims it next, you or
   another worker, gets that report under `## Feedback from earlier attempts`.

Your claim lasts for a limited time. `whoami` renews it. If you lose the claim
you will be told when you submit.

## 3. The rules for each kind of target

A test target (`<ID>.test`): write the tests for one item.

- Put them in `tests/spec/test_<slug>.py` where the slug is the item ID in
  lower case with `_` for `-` (`c_101` for `C-101`). One file per item.
- Cover every example that checks the item and write its ID (such as `E-101`)
  in the test's name, docstring or a comment.
- Tests are black box. Reach the product only through the harness in
  `tests/conftest.py`: the command line, the HTTP interface, a browser page.
  Never import the product's code in a spec test and never read `src/`.
- Assert what the spec states and nothing it leaves open.
- Write no implementation code.

A build target (`<ID>.build`): make the locked tests of one item pass.

- Never edit anything under `tests/spec/`, `tests/conftest.py`,
  `tests/fixtures/` or `spec/`. A build that changes a locked file fails.
- Keep the tests of every item that is already verified passing.
- If a locked test contradicts the spec, do not work around it and do not
  special-case it. Dispute it (section 4).

## 4. Asking the owner, and disputing

Ask only about a choice that changes what is built and that the packet does not
settle. Do not ask about anything you can decide or read for yourself.

    ask --question "<one sentence>" --option a="<label>" --option b="<label>" \
        --recommended a --flip "<what would make you pick the other one>"

Give two to four options, always recommend one, and say with `--flip` what would
change your recommendation. If you cannot continue without the answer, add
`--blocking --wait 900`. The command prints the owner's answer, or `card <ID>
open` when the wait runs out; then run `ask --card <ID> --wait 900` until it is
answered. If the question budget is spent the board answers with your
recommendation and says so: treat that as an assumption.

If a locked test or part of the packet is wrong and the target cannot be
completed as specified, do not guess. Hand it in as a dispute with a concrete
case: which test, which sentence of the spec, the input, what the test expects
and what the spec gives.

    submit --dispute "<test name>: with <input> the test expects <X>, the spec says <Y>"

The owner decides; the target waits.

## 5. Reading

- `show <ID>` prints one item with its examples and what uses it.
- `status` prints how many items are verified and the state of each target.
- `whoami --packet` prints your packet again.

Done means the judge recorded a pass. Your own test runs are only a check
before you submit.

## 6. Acting as the project's overseer

If the person makes this session the project's overseer, skip `whoami` and
`init` and never claim or submit work. Keep the board address and the overseer
token in your own `FIG_BOARD_URL` and `FIG_TOKEN` environment variables rather
than in `~/.fig.env`, which worker sessions on the same machine use.

Run the overseer loop again and again:

1. `python3 <this folder>/scripts/fig.pyz inbox --wait 1800` waits for open
   cards that need attention.
2. For each card, look into the code, the spec and the board (`show`, `status`)
   to see what happened.
3. Run `python3 <this folder>/scripts/fig.pyz draft --card <ID> --option <key> --reasoning "<why>"`
   to attach your recommended answer and reasons for the owner, or
   `python3 <this folder>/scripts/fig.pyz answer --card <ID> --option <key> --note "<why>"`
   when the person has let the overseer answer for them.
4. When a card shows that the spec is wrong, edit the spec, check it with
   `python3 <this folder>/scripts/fig.pyz spec lint`, and publish it with
   `python3 <this folder>/scripts/fig.pyz sync`.
