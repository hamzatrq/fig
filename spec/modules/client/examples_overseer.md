# client: examples for the overseer

## G-56  An overseer session
Uses: G-48, G-40, G-42

The examples use the shop spec and the cast of G-40. "An
overseer session" has `FIG_BOARD_URL` set to a running board and `FIG_TOKEN` set
to the overseer token of the board's first project. "A simple question" is
G-42.

## E-795  The overseer's inbox lists cards without a draft
Checks: C-310
Uses: G-56

Given a board with the shop spec published where card 1 is an open simple question the overseer drafted, card 2 an open blocking simple question from `ann` about `C-1.test`, and card 3 a question the owner answered
When an overseer session runs `fig inbox`
Then it prints only `card 2 question C-1.test: Which fee applies to gift orders?` and exits 0

## E-796  Nothing needs the overseer
Checks: C-310
Uses: G-56

Given a board where every open card has a draft
When an overseer session runs `fig inbox`, then `fig inbox --wait 2 --interval 1`
Then each prints `nothing needs you` and exits 3, the second after about two seconds

## E-797  Waiting until a card opens
Checks: C-310
Uses: G-56

Given a board with the shop spec published and no cards, where `ann` holds `C-1.test`
When an overseer session runs `fig inbox --wait 30 --interval 1` and `ann` asks a simple question about `C-1.test` two seconds later
Then the command prints `card 1 question C-1.test: Which fee applies to gift orders?` and exits 0 before 30 seconds have passed

## E-798  Drafting and answering from the command line
Checks: C-311
Uses: G-56

Given a board where card 1 is an open simple question and the first project has `delegate` false
When an overseer session runs `fig draft --card 1 --option b --reasoning "Gifts were free before."`, then `fig answer --card 1 --option a --note "Fee table says so."`
Then the first prints `drafted card 1: No fee` and exits 0
And the second exits 1 with `error: NOT_DELEGATED:` at the start of standard error

## E-799  Answering for the owner when allowed
Checks: C-311
Uses: G-56

Given a board where card 1 is an open simple question and the first project has `delegate` true
When an overseer session runs `fig answer --card 1 --option a --note "Fee table says so."`
Then it prints `answered card 1: Standard fee` and exits 0, and card 1 has `answered_by` `overseer`

## E-794  The skill tells an overseer session what to do
Checks: C-309
Uses: G-56

Given an empty directory
When `fig skill install --dir <it>` runs
Then the skill text names `wait --for card`, `draft`, `answer`, `spec lint` and `sync`
