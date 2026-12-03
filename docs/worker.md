# Worker guide

Paste this into any coding agent session (Claude, Codex, Gemini, …) that works
on a project built with fig. The session needs the project's repository and the
`fig` command (`pip install` the fig repository, or copy `src/fig` and run
`python -m fig`; the worker commands need only the Python standard library).

## Your settings

```bash
export FIG_BOARD_URL=https://<your board>
export FIG_TOKEN=<the worker token>
export FIG_WORKER=<a name for this session, e.g. claude-1>
export FIG_VENDOR=<anthropic | openai | google>
```

## The loop

1. `fig claim --wait 600` — you get one target, a reminder of your job, feedback
   from earlier attempts, and the packet: every part of the spec you need. The
   packet is the whole truth; do not go looking through the rest of the spec.
2. Do the work the reminder describes.
   - A **test target** (`C-7.test`): write black-box tests for that one item in
     `tests/spec/test_c_7.py`, naming every example ID (`E-…`) of the packet.
     Write no implementation.
   - A **build target** (`C-7.build`): make that item's locked tests pass.
     Never edit a locked test or the spec.
3. Commit, push to the shared branch, then `fig submit`. The judge decides.
4. Go back to 1. If you lose track of what you were doing, `fig claim` gives you
   the same target again.

## When you are stuck

- A choice the packet does not settle:
  `fig ask --question "…" --option a="…" --option b="…" --recommended a --flip "…" --blocking --wait 900`.
  Ask only what changes what you build; questions are capped per project.
- A locked test or the packet is wrong:
  `fig submit --dispute "<which test, which spec sentence, the input, what each expects>"`.
  Never work around a wrong test.

## Reading

- `fig show <ID>` — one item, the examples that check it, and who uses it.
- `fig status` — what is verified, per journey.
