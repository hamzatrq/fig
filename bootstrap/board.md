# Bootstrap board

fig did not exist while fig v1 was being built, so the board and the judge were
played by hand, following the same rules the spec gives them:

- The spec was written first and reviewed once by readers who had not seen it
  being written. Only findings with a concrete case were accepted.
- For every contract and screen, tests were written first, from the packet
  only, by an agent that never saw the implementation.
- A different agent built each module against those tests and was not allowed
  to edit them. A test believed to be wrong had to be disputed with a concrete
  case; the dispute was decided by the person playing owner.
- "Done" was decided by running the tests, never by an agent's report.
- Attempt budget: 3 per target.

This file is the record. Once fig could run, it was pointed at its own spec and
its own judge re-checked every target; that run is recorded at the end.

## Roles

| Role | Played by |
|---|---|
| Owner, author, judge | the orchestrating session |
| Test authors | separate agent sessions, one per module, given only the spec and the test harness |
| Builders | separate agent sessions, one per module, given the spec and the locked tests |

## Log

### Spec review (one round, two blind readers)

Each reader derived the outcome of every example from the contracts alone and
could report only problems with a concrete case.

| Reader | Examples derived | Matched | Findings accepted |
|---|---|---|---|
| board, console | 68 | 67 | 3: one wrong example (E-298); orderings that depended on timestamps; answering a card after its target moved on |
| specs, client, judge | 64 | 63 | 7: one wrong example (E-120); packet text not reproducible from parsed items; judge exit code on refusal; order of checks in `fig submit`; order of configuration checks; what `--json` prints; how the dispatcher reaches the board |

All ten were fixed in the spec. No second round: the stop rule is one round,
then the spec is frozen and later problems arrive as disputes with a concrete case.

Spec frozen at the commit that adds this entry.

### Test targets (27 of 27 verified)

Six test authors worked in parallel, one per group of items, from the spec and
the harness only. No implementation existed. The test gate (rule R-401) was run
on each item: test files exist, every example ID is named in them, the files load.

| Items | Tests | Examples traced | Attempt | Verdict | Disputes |
|---|---|---|---|---|---|
| C-101, C-102, C-103 (specs) | 31 | 27 | 1 | PASS | none |
| C-201 to C-205 (board) | 34 | 34 | 1 | PASS | none |
| C-206 to C-213 (board) | 26 | 27 | 1 | PASS | none |
| C-301 to C-306 (client) | 22 | 22 | 1 | PASS | none |
| C-401, C-402, C-403 (judge) | 15 | 15 | 1 | PASS | none |
| S-501, S-502 (console) | 10 | 10 | 1 | PASS | none |

The fingerprints of the 27 test files are in `bootstrap/locks.json`. From here
on a build that changes one of them fails.

### Build targets

| Target | Attempt | Verdict | Report |
|---|---|---|---|
| C-101.build | 1 | PASS | 19 passed |
| C-102.build | 1 | PASS | 7 passed |
| C-103.build | 1 | PASS | 5 passed |

After the specs module passed, it was run on fig's own spec: `ok: 234 items`,
54 targets. Until then the spec had only been checked by a throwaway script.

| C-201.build to C-213.build (13 targets) | 1 | PASS | 60 passed; specs regression 31 passed |

| C-401.build, C-402.build, C-403.build | 1 | PASS | 15 passed; regression 91 passed |
| C-301, C-303, C-304, C-305, C-306 .build | 1 | PASS | regression 91 passed |
| C-302.build | 1 | FAIL TESTS_FAILED | E-321 expects the feedback line `- NO_TESTS`; the board stored `Attempt 1 failed:\nNO_TESTS` |

### Dispute 1: what a feedback entry holds

The client builder did not work around the failing test and disputed it with a
concrete case: E-321 (client) expects the line `- NO_TESTS`, while the board
prefixes every failed report with `Attempt N failed:`. The board's own examples
only check that an entry *contains* the report, so both readings passed there.

Owner's decision: the spec was open; EN-201 now says a failed verdict adds its
report unchanged and an owner's note adds `Owner's note: <note>`. The board's
build is reopened for that one change; the client is not changed.

### Spec change 1: settings the judge cannot read

The judge builder reported that a commit with a broken `fig.toml` makes the
judge crash instead of failing the submission, which would leave the target
`submitted` for ever. No example covered it, so it was not a test failure; it
was a gap in the spec. Added: `BAD_SETTINGS` as the first row of R-401 and
R-402, and examples E-414 (C-402) and E-426 (C-403). This makes the test and
build targets of C-402 and C-403 stale: new tests first, then the fix.

| C-302.build | 2 | PASS | after the board fix; regression 113 passed |
| C-202.build, C-205.build (reopened for EN-201) | 2 | PASS | board and client regression pass |
| C-402.test, C-403.test (stale after spec change 1) | 2 | PASS | new files `test_c_402_settings.py`, `test_c_403_settings.py`; both fail against the current judge for the right reason (it crashes on a broken `fig.toml`) |

| S-501.build, S-502.build | 1 | PASS | 10 passed; regression 118 passed |
| C-401.build, C-402.build, C-403.build (after spec change 1) | 2 | PASS | 17 judge tests; regression 123 passed |

All 27 items verified. `tools/gate`: 142 tests pass (2 unit, 140 acceptance).

### Self-hosting run 1

`bootstrap/selfhost.sh` published fig's own spec (236 items) to a fresh board
started with `fig board serve`. Two worker identities of different vendors
claimed every target with `fig claim` and handed in the current commit with
`fig submit`; `fig judge` checked each one out and ran its gates.

Result: 54 of 54 targets passed on the first attempt; status
`27 of 27 items verified, 0 cards open, questions 0/20`.

The status output showed one bug no test had caught: under journey J-5 the
board listed `S-502` before `C-403`. C-209 says a journey's items are in
natural order; the board used file order. The shop spec has only one module,
so every board test passed. Like spec change 1, it goes through the method:
a new example (E-293, C-209), a test written from it, then the fix.

| C-209.test (E-293 added) | 2 | PASS | new file `test_c_209_order.py`; fails against the old board: `['S-2', 'C-1', 'S-1']` |
| C-209.build | 2 | PASS | `tools/gate`: 143 tests pass |

### Self-hosting run 2 (incremental)

The same board database, restarted with new tokens, received the edited spec:
`237 items, 0 created, 2 changed, 0 removed, 52 unchanged`. Only C-209's two
targets went back to unbuilt; fig's judge verified both; status
`27 of 27 items verified`, with J-5 now listing `C-403` before `S-502`.
Screenshot: `docs/fig_on_itself.png`.

## Totals

| | |
|---|---|
| Spec | 237 items: 7 journeys in scope, 8 later; 27 contracts and screens; 136 examples |
| Acceptance tests | 141, in 30 locked files, written before the code they test |
| Code | about 2,750 lines of Python and one 21 KB page |
| Targets | 54, all verified by the hand-played judge and then by fig's own judge |
| Attempts that failed the judge | 1 (C-302, settled by dispute 1) |
| Disputes | 1, settled by the owner |
| Spec changes after freeze | 2, both from problems found while building or running |
| Questions to the owner | 0 |

## Adding the agent skill (J-8)

Asked by the owner after v1: "so no skill or plugin?". A research pass on the
three vendors' documentation found that a skill folder committed to the project
reaches every vendor (`.agents/skills/` for Codex, Gemini CLI and Antigravity;
`.claude/skills/` for Claude Code), while plugins are installed per user and,
per Claude's docs, do not reach its cloud sessions. The addition went through
the same method: journey J-8, items EN-302, EN-303, C-307, C-308, C-309 and
13 examples; fig's own lint caught one unlinked mention while writing them.

One blind reader derived all 13 examples: 3 findings, all accepted (which
commands need the board variables; what "no fig variable set" means given the
settings file; an exit code that could not tell a bundled board from a missing
token). Spec frozen at the commit that adds this entry.

| C-307.build, C-308.build | 1 | PASS | |
| C-309.build | 1 | FAIL TESTS_FAILED | E-392 and E-394 look for the text `fig.pyz whoami --hook`; the command C-309 requires has a quote after `fig.pyz` |

### Dispute 2: how the tests recognise the fig hook

The builder kept the command exactly as C-309 gives it and disputed two tests
instead of changing the command to suit them. The examples had said "the hook
running `fig.pyz whoami --hook`", which the test author read as literal text.
Owner's decision: the test is wrong. The examples now say "the fig hook", a
hook whose command is exactly C-309's; C-309's test target is reopened.

| C-309.test (dispute 2) | 2 | PASS | the hook is matched by its exact command |
| C-307.build, C-308.build, C-309.build | 1, 1, 2 | PASS | 14 new tests; regression 141 passed |

After the owner read the skill text, one sentence was sent back: it told a
worker to retry "if the target failed", but a worker never sees its verdict.
fig's own repository now has its skill (`fig skill install`); `docs/worker.md`
was removed in favour of it.

