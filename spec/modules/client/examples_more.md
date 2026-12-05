# client: examples for waiting, feedback, reports, reviews and adoption

## G-59  Sessions in the client's other examples
Uses: G-48, G-40, G-42, G-55

The examples use the shop spec and the cast of G-40. "A session for
`ann`" is as in G-55; "an overseer session" has the
overseer token of the first project and no `FIG_WORKER` or `FIG_VENDOR`; "an
owner session" has the owner token. "A simple question" is
G-42. Feedback, report, review and theme IDs count from 1 on
a fresh board.

## E-910  Waiting for work claims it
Checks: C-313
Uses: G-59

Given a running fresh board and a session for `ann`
When `ann` runs `fig wait --for work --interval 1 --timeout 20` and the shop spec is published two seconds later
Then it prints only `claimed C-1.test` and exits 0
And `fig claim` then prints the first line `# C-1.test (test) attempt 1 of 3, state claimed`

## E-911  A wait runs out
Checks: C-313
Uses: G-59

Given a running fresh board and a session for `ann`
When `ann` runs `fig wait --for work --interval 1 --timeout 2`
Then after about two seconds it prints `timed out` and exits 3

## E-912  Waiting for a card that needs the overseer
Checks: C-313
Uses: G-59

Given a board with the shop spec published and no cards, where `ann` holds `C-1.test`
When an overseer session runs `fig wait --for card --interval 1 --timeout 30` and `ann` asks a simple question about `C-1.test` two seconds later
Then it prints `card 1 question C-1.test: Which fee applies to gift orders?` and exits 0

## E-913  Waiting for the owner's answer
Checks: C-313
Uses: G-59

Given `ann` asked a blocking simple question about `C-1.test`, which became card 1
When `ann` runs `fig wait --for answer:1 --interval 1 --timeout 30` and the owner answers `b` two seconds later
Then it prints `answer: b (No fee)` and exits 0

## E-914  Waiting for a review
Checks: C-313
Uses: G-59

Given a board with the shop spec published and no reviews
When an overseer session runs `fig wait --for review --interval 1 --timeout 30` and the owner opens a review two seconds later
Then it prints `review 1 open` and exits 0

## E-937  Waiting for a new report
Checks: C-313
Uses: G-59

Given a board with the shop spec published where report 1 `Fee ignores express` is open
When an overseer session runs `fig wait --for report --interval 1 --timeout 30` and the owner reports `Gift wrap` two seconds later
Then it prints `report 2 open: Gift wrap` and exits 0, ignoring report 1, which was open when it started

## E-915  A wrong wait and a board that is not there
Checks: C-313
Uses: G-59

Given a session for `ann` whose `FIG_BOARD_URL` points at a port nothing listens on
When `ann` runs `fig wait --for lunch`, then `fig wait --for card --interval 1 --timeout 2`
Then the first exits 2
And the second exits 2 after about two seconds with standard error starting `error: UNREACHABLE:`

## E-916  Feedback about the spec
Checks: C-314
Uses: G-59

Given a running board with the shop spec published and a session for `ann` who holds `C-1.test`
When `ann` runs `fig feedback --about spec --target C-1.test "C-1 does not say which fee table applies"`
Then it prints `saved feedback 1` and exits 0
And the board lists feedback 1 with `about` `spec`, `target` `C-1.test`, `worker` `ann`, `vendor` `anthropic` and `state` `new`
And `fig feedback --about lunch "x"` exits 1 with standard error starting `error: BAD_REQUEST:`

## E-917  A retro
Checks: C-314
Uses: G-59

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig retro --went-well "The packet was enough" --fig-should "Show the fee table in the packet"`, then `fig retro`
Then the first prints `saved retro 1` and exits 0, and the board's retro 1 has `slowed_me` and `unclear` empty
And the second exits 2 and the board still has one retro

## E-918  Reporting a bug
Checks: C-315
Uses: G-59

Given a running board with the shop spec published and an owner session
When the owner runs `fig report --kind bug --title "Fee ignores express" "Express orders from members cost 5"`, then `fig report --kind feature --title "Gift wrap"` with standard input `Let shoppers wrap gifts`
Then they print `report 1 open: Fee ignores express` and `report 2 open: Gift wrap`
And report 2 has the text `Let shoppers wrap gifts`
And `fig reports --kind bug` prints only `report 1 bug open: Fee ignores express`, and `fig reports --state working` prints `no reports`

## E-919  The overseer takes a report and closes it
Checks: C-315
Uses: G-59

Given report 1 of kind `bug` is open and the spec was published as `r1` and then as `r2`
When an overseer session runs `fig report take 1`, then `fig report done 1 --revision r9`, then `fig report done 1 --revision r2`
Then the first prints `report 1 working`
And the second exits 1 with standard error starting `error: UNKNOWN_REVISION:`
And the third prints `report 1 specced in r2` and exits 0

## E-920  Declining a report, and a missing reason
Checks: C-315
Uses: G-59

Given report 1 is open
When an owner session runs `fig report decline 1`, then `fig report decline 1 --reason "Works as specified"`
Then the first exits 2 and report 1 is still open
And the second prints `report 1 declined` and exits 0

## E-921  A report about fig without fig's own project
Checks: C-315
Uses: G-59

Given a running board whose owner settings have `fig_project` null and an owner session
When the owner runs `fig report --kind fig --title "Claim output is long" "Hard to read"`
Then it exits 1 with standard error starting `error: NO_FIG_PROJECT:`

## E-922  Opening a review
Checks: C-316
Uses: G-59

Given a running board with the shop spec published and an overseer session
When the overseer runs `fig review open --reason "Builds are slow"` twice
Then the first prints `review 1 open` and exits 0
And the second exits 1 with standard error starting `error: REVIEW_OPEN:`

## E-923  Taking a review prints its packet
Checks: C-316
Uses: G-59

Given review 1 is open with trigger `overseer` and reason `Builds are slow`, and a session for `ann`
When `ann` runs `fig review take 1`
Then the first line is `# Review 1 (overseer): Builds are slow`
And the rest of the output is one JSON object with the keys `review`, `progress`, `quality`, `blockers`, `feedback`, `retros` and `spec`
And the board shows review 1 in state `working`

## E-924  Proposing and finishing
Checks: C-316
Uses: G-59

Given `ann` took review 1
When `ann` runs `fig review propose 1 --title "Cache the test setup" --problem "Setup takes 4 minutes" --change "Keep the sandbox image" --gain "Checks start at once" --effort small --kind setup`, then the same without `--kind`, then `fig review finish 1 --summary "Setup takes most of the time"`
Then the first prints `proposal 1 for review 1: Cache the test setup`
And the second exits 2
And the third prints `review 1 done: 1 proposals` and exits 0

## E-925  Gathering feedback about fig into a theme
Checks: C-317
Uses: G-59

Given feedback F1 about `fig` in `main` with text `The packet hides the fee table`, then feedback F2 about `fig` in `cafe` with text `Claim output is long`, and an owner session
When the owner runs `fig themes`, then `fig theme add "Packets" --feedback main:F1`, then `fig theme link 1 --feedback cafe:F2`, then `fig themes`
Then the first prints the lines `cafe:F2 -: Claim output is long` and `main:F1 -: The packet hides the fee table`, in this order
And the second prints `theme 1: Packets (1 feedback)` and the third `theme 1: Packets (2 feedback)`
And the last prints `cafe:F2 1: Claim output is long` and `main:F1 1: The packet hides the fee table`

## E-926  A wrong feedback list
Checks: C-317
Uses: G-59

Given a running board and an owner session
When the owner runs `fig theme add "Packets" --feedback main`
Then it exits 2 and the board has no theme
And on a board with no feedback about fig, `fig themes` prints `no feedback about fig` and exits 0

## E-927  Saving a draft of the spec
Checks: C-318
Uses: G-59

Given the project `cafe` made with `origin` `idea` and moved to `detail`, a directory `spec` holding the shop spec, and `FIG_TOKEN` set to `cafe`'s overseer token
When the overseer runs `fig draft --note "First contracts"`
Then it prints `saved draft: 16 added, 0 changed, 0 removed` and exits 0
And `cafe`'s draft has the note `First contracts` and `cafe` still has no published spec

## E-928  A draft with findings is not saved
Checks: C-318
Uses: G-59

Given the project `cafe` in `detail`, a directory `spec` holding the shop spec with `EN-9` added to the `Uses` of `C-1`, and `FIG_TOKEN` set to `cafe`'s overseer token
When the overseer runs `fig draft`
Then standard output has a line containing ` DANGLING_LINK C-1 ` and the last line `findings: 1`
And the exit code is 1 and `cafe` has no draft

## E-929  Moving the stage
Checks: C-318
Uses: G-59

Given the project `cafe` made with `origin` `idea`, so in `discover`, and `FIG_TOKEN` set to `cafe`'s overseer token
When the overseer runs `fig stage shape`, then `fig stage lunch`
Then the first prints `cafe: stage shape` and `cafe` is in `shape`
And the second exits 2
And for the first project, which is in `building`, an overseer session running `fig stage shape` exits 1 with standard error starting `error: BAD_STAGE:`

## E-930  Saving ways in one by one and from a file
Checks: C-319
Uses: G-59

Given the project `cafe` made with `origin` `code`, the shop spec published to it, `FIG_TOKEN` set to `cafe`'s author token, and a file `ways.md` holding a table with the header `| Way in | Kind | Area | Item |`, a separator row, a row whose cells are `POST /orders/<n>/cancel` written between backticks, `endpoint`, `orders` and `C-2`, and the row `| Order page | page | orders | - |`
When the author runs `fig adopt way --key "POST /orders/<n>/place" --kind endpoint --area orders --item C-1`, then `fig adopt ways --file ways.md`
Then they print `saved ways in: 1` and `saved ways in: 2`
And `cafe` has three ways in, among them `POST /orders/<n>/cancel` with item `C-2` and `Order page` with item null

## E-931  A file without the table
Checks: C-319
Uses: G-59

Given the project `cafe` in `adopting`, `FIG_TOKEN` set to `cafe`'s author token, and a file `notes.md` holding only the line `no table here`
When the author runs `fig adopt ways --file notes.md`
Then it exits 2, standard error contains `notes.md`, and `cafe` has no ways in

## E-932  The adoption status
Checks: C-319
Uses: G-59

Given the project `cafe` in `adopting` with the shop spec published, one way in naming `C-1`, no verified target and no open disagreement, and `FIG_TOKEN` set to `cafe`'s author token
When the author runs `fig adopt status`
Then the first lines are `adoption: not ready`, `ways in: 1`, `orders: 0 of 3 settled, 0 verified` and `disagreements open: 0`
And at least one line starts with `missing: `, and the exit code is 0

## E-933  The author is told which tests to delete
Checks: C-301
Uses: G-59

Given a fresh board on which the author published the shop spec as `r1`, and a directory `spec` holding the shop spec without `S-1` and `E-4`
When the author runs `fig sync --revision r2`
Then it prints `synced r2: 14 items, 0 created, 0 changed, 2 removed, 4 unchanged` and then `Delete the tests of removed item S-1: tests/spec/test_s_1.py and tests/spec/test_s_1_*.py`, and exits 0
And on another such board, with a `fig.toml` whose `[judge]` sets `test_dir` to `checks`, the same command prints `Delete the tests of removed item S-1: checks/test_s_1.py and checks/test_s_1_*.py`

## E-934  The MCP server is registered for every vendor
Checks: C-309
Uses: G-59

Given an empty directory D
When `fig skill install --dir D` runs
Then `D/.mcp.json` has `mcpServers.fig` equal to `{"command": "python3", "args": [".claude/skills/fig/scripts/fig.pyz", "mcp"]}`
And the output has the lines `Codex: codex mcp add fig -- python3 <D>/.agents/skills/fig/scripts/fig.pyz mcp` and one starting `Antigravity: `, where `<D>` is the absolute path of D
And the bundled command of `D/.claude/skills/fig` run with `mcp` answers an `initialize` line with `serverInfo.name` `fig`

## E-935  Other MCP servers are kept
Checks: C-309
Uses: G-59

Given a directory whose `.mcp.json` registers a server `other`, and a second directory whose `.mcp.json` is the text `{oops`
When `fig skill install --dir <it>` runs in each
Then the first `.mcp.json` keeps `other` and has `fig`, and a second run there prints `unchanged .mcp.json`
And the run in the second directory exits 2, standard error names `.mcp.json`, and that directory has no `.agents` folder

## E-936  The skill tells sessions how to wait, give feedback and oversee
Checks: C-309
Uses: G-59

Given an empty directory
When `fig skill install --dir <it>` runs
Then the skill text names `fig_`, `wait --for work`, `wait --for answer:`, `feedback`, `--about`, `tools`, `retro`, `report`, `reports --state open`, `wait --for card`, `wait --for report`, `report take`, `report done`, `draft --spec`, `stage`, `adopt ways`, `adopt status`, `themes`, `theme add`, `wait --for review`, `review take`, `review propose` and `review finish`

## E-938  Publishing the draft tells the owner which tests to delete
Checks: C-318
Uses: G-59

Given a fresh board on which the author published the shop spec as `r1`, and the overseer saved as the draft the shop spec without `S-1` and `E-4`
When an owner session runs `fig draft publish --revision r2`
Then it prints `synced r2: 14 items, 0 created, 0 changed, 2 removed, 4 unchanged` and then `Delete the tests of removed item S-1: tests/spec/test_s_1.py and tests/spec/test_s_1_*.py`, and exits 0
And the board's revision is `r2` and the first project has no draft

## E-1174  The skill tells sessions to rebase and how to write journey tests
Checks: C-309
Uses: G-59

Given an empty directory
When `fig skill install --dir <it>` runs
Then the skill text names `rebase`, `stale`, `tests/spec/test_j_` and `trace each journey`
