# client: examples

## G-55  A session for ann
Uses: G-48, G-40

The examples use the shop spec and the cast of G-40. "A
session for `ann`" has `FIG_BOARD_URL` set to a running board, `FIG_TOKEN` set
to the worker token, `FIG_WORKER` `ann` and `FIG_VENDOR` `anthropic`.

## E-310  Publishing a spec from a directory
Checks: C-301
Uses: G-55

Given a running fresh board, a directory `spec` holding the shop spec, and `FIG_TOKEN` set to the author token
When the author runs `fig sync --revision r1`
Then it prints `synced r1: 16 items, 6 created, 0 changed, 0 removed, 0 unchanged` and exits 0
And the board's status has `revision` `r1`

## E-311  A refused spec prints the findings
Checks: C-301
Uses: G-55

Given a running fresh board and a directory `spec` holding the shop spec with `EN-9` added to the `Uses` of `C-1`
When the author runs `fig sync --revision r1`
Then standard output has a line containing ` DANGLING_LINK C-1 ` and the last line `findings: 1`
And the exit code is 1

## E-312  The revision defaults to the git commit
Checks: C-301
Uses: G-55

Given a running fresh board and a git repository with one commit whose `spec` directory holds the shop spec
When the author runs `fig sync` in the repository
Then the board's status has `revision` equal to the commit ID

## E-313  Configuration and connection problems
Checks: C-301
Uses: G-55

Given a directory `spec` holding the shop spec
When the author runs `fig sync` with `FIG_TOKEN` set but without `FIG_BOARD_URL`; with `FIG_TOKEN` set and `FIG_BOARD_URL` pointing at a port nothing listens on; and with the worker token against a running board
Then the exit codes are 2, 2 and 1
And standard error has `error: CONFIG: FIG_BOARD_URL is not set`, then a line starting `error: UNREACHABLE:`, then a line starting `error: FORBIDDEN:`

## E-320  Claiming prints the reminder and the packet
Checks: C-302
Uses: G-55

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig claim`
Then the first line is `# C-1.test (test) attempt 1 of 3, state claimed`
And the output contains the line `# Packet C-1 (<N> words)` and the heading line of `C-1`
And the exit code is 0 and the board shows `C-1.test` claimed by `ann`

## E-321  Feedback is shown on a later attempt
Checks: C-302
Uses: G-55

Given `C-1.test` failed once with report `NO_TESTS` and a session for `ann`
When `ann` runs `fig claim --target C-1.test`
Then the first line is `# C-1.test (test) attempt 2 of 3, state claimed`
And the output has the line `## Feedback from earlier attempts` followed by the line `- NO_TESTS`

## E-322  Nothing to claim
Checks: C-302
Uses: G-55

Given a running fresh board and a session for `ann`
When `ann` runs `fig claim`
Then it prints `nothing to claim` and exits 3

## E-323  Waiting for work
Checks: C-302
Uses: G-55

Given a running fresh board and a session for `ann`
When `ann` runs `fig claim --wait 20 --interval 1` and the shop spec is published two seconds later
Then the command exits 0 with first line `# C-1.test (test) attempt 1 of 3, state claimed`
And when nothing is published, `fig claim --wait 2 --interval 1` exits 3 after about two seconds

## E-324  The raw answer
Checks: C-302
Uses: G-55

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig claim --json`
Then standard output is one JSON object with the keys `target`, `packet`, `reminder` and `feedback`
And on a fresh board `fig claim --json` prints `{"target": null, "in_progress": 0, "paused": false}` and exits 3

## E-325  Nothing yet, or nothing at all
Checks: C-302
Uses: G-55

Given a running board with the shop spec published where `ann` verified `C-1.test`, `C-2.test` and `S-1.test`, `oz` claimed `C-1.build`, and a session for `amy` with vendor `anthropic`
When `amy` runs `fig claim`
Then it prints `nothing to claim yet: 1 target in progress` and exits 3
And after `oz` hands `C-1.build` in and the runner records a pass for it, `fig claim` for `amy` prints `nothing to claim` and exits 3

## E-330  Handing in the current commit of the held target
Checks: C-303
Uses: G-55

Given a session for `ann` who holds `C-1.test`, in a git repository with one commit
When `ann` runs `fig submit`
Then it prints `submitted C-1.test at <first 12 characters of the commit ID> (attempt 1 of 3)` and exits 0
And the board shows `C-1.test` `submitted` with that commit ID

## E-331  Nothing held, and no commit
Checks: C-303
Uses: G-55

Given a running board with the shop spec published and a session for `ann`
When `ann`, holding nothing, runs `fig submit`
Then it prints `nothing to submit` and exits 3
And when `ann` holds `C-1.test` and runs `fig submit` in a directory that is not a git repository, it exits 2 with `error: CONFIG: no commit` on standard error

## E-332  A dispute
Checks: C-303
Uses: G-55

Given `ann` verified `C-1.test` and a session for `oz` who holds `C-1.build`
When `oz` runs `fig submit --dispute "test_place expects fee 7 but the fee table gives 5"`
Then it prints `disputed C-1.build: card <ID> opened` with the ID of the new card and exits 0
And the board shows `C-1.build` `escalated`

## E-333  A refusal from the board
Checks: C-303
Uses: G-55

Given a session for `oz` and `ann` holding `C-1.test`
When `oz` runs `fig submit --target C-1.test --commit <a good commit ID>`
Then the exit code is 1 and standard error starts with `error: NOT_YOUR_CLAIM:`

## E-340  Asking without waiting
Checks: C-304
Uses: G-55

Given a session for `ann` who holds `C-1.test`
When `ann` runs `fig ask --question "Which fee applies to gift orders?" --option a="Standard fee" --option b="No fee" --recommended a`
Then it prints `card <ID> open` and exits 0
And the board has an open question card about `C-1.test` with those two options that does not block

## E-341  Waiting for the owner's answer
Checks: C-304
Uses: G-55

Given a session for `ann` who holds `C-1.test`
When `ann` runs the same question with `--blocking --wait 20 --interval 1` and the owner answers `b` with note `gifts ship free` two seconds later
Then it prints `answer: b (No fee)` and `note: gifts ship free` and exits 0

## E-342  The wait runs out, and the card is read again later
Checks: C-304
Uses: G-55

Given a session for `ann` who holds `C-1.test`
When `ann` runs the same question with `--blocking --wait 2 --interval 1` and nobody answers
Then it prints `card <ID> open` and exits 3
And after the owner answers `a`, `fig ask --card <ID>` prints `answer: a (Standard fee)` and exits 0

## E-343  An assumption is reported as one
Checks: C-304
Uses: G-55

Given a board with `question_budget` 0 and a session for `ann` who holds `C-1.test`
When `ann` runs the same question
Then it prints `answer: a (Standard fee)` and `assumed: the question budget is used up` and exits 0

## E-344  A question the board refuses
Checks: C-304
Uses: G-55

Given a session for `ann` who holds `C-1.test`
When `ann` runs `fig ask --question "Pick" --option a="Only one" --recommended a`
Then the exit code is 1 and standard error starts with `error: BAD_QUESTION:`

## E-350  Reading a buildable item
Checks: C-305
Uses: G-55

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig show C-1`
Then the first line starts with `## C-1` and the output contains the body of `C-1`
And it has the line `Examples:` followed by lines starting `  E-1` and `  E-2`
And it has the lines `Used by: C-2, S-1, E-1, E-2` and `Tests: ready  Build: blocked`

## E-351  Reading an item without targets, and an unknown item
Checks: C-305
Uses: G-55

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig show EN-1` and then `fig show C-99`
Then the first output has no line starting with `Tests:` and exits 0
And the second exits 1 with standard error starting `error: UNKNOWN_ITEM:`

## E-360  The status of a published spec
Checks: C-306
Uses: G-55

Given a running board with the shop spec published as `r1` and a session for `ann`
When `ann` runs `fig status`
Then the first line is `r1: 0 of 3 items verified, 0 cards open, questions 0/20`
And the output has the lines `J-1 Shopper places an order: 0/2` and `  C-1 test=ready build=blocked`
And no line starts with `J-3`

## E-361  Status before a spec, and as JSON
Checks: C-306
Uses: G-55

Given a running fresh board and a session for `ann`
When `ann` runs `fig status` and then `fig status --json`
Then the first prints `no spec published` and exits 0
And the second prints one JSON object whose `revision` is null

## E-1170  Status shows whether a journey has a test
Checks: C-306
Uses: G-55, G-49

Given a running board with the shop spec published as `r1`, where the body of `J-1` gains the shop flow, and a session for `ann`
When `ann` runs `fig status`
Then the line after `J-1 Shopper places an order: 0/2` is `  journey test: unwritten`
And the line after `J-2 Shopper cancels an order: 0/2` is `  journey test: none`

## E-1171  A passing journey test is not yet a done journey
Checks: C-306
Uses: G-55, G-49

Given the board of the example before, where `ann` verified `J-1.test` and the runner then recorded a passing run of `J-1`
When `ann` runs `fig status`
Then the line after `J-1 Shopper places an order: 0/2` is `  journey test: passing`

## E-1172  A done journey
Checks: C-306
Uses: G-55, G-49

Given the board of the example before, where every target of `C-1` and `S-1` is also verified
When `ann` runs `fig status`
Then the line after `J-1 Shopper places an order: 2/2` is `  journey test: passing, done`

## E-1173  Handing in again after a stale verdict
Checks: C-303
Uses: G-55

Given `ann` handed in `C-1.test` at commit A as attempt 1, the runner recorded a `stale` verdict for it, so `C-1.test` is `ready` again, and a session for `ann` in a git repository whose head is commit B
When `ann` runs `fig claim --target C-1.test` and then `fig submit`
Then the claim's first line is `# C-1.test (test) attempt 1 of 3, state claimed`
And the submit prints `submitted C-1.test at <first 12 characters of B> (attempt 1 of 3)` and exits 0
And the board shows `C-1.test` `submitted` with commit B
