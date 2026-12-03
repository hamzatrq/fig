# console: examples

The examples use the shop spec and the cast described in the board module. "The
owner opens the console" means: a browser loads `/` of a running board, the
owner types the owner token into "Board token" and presses "Connect".

## E-501  Connecting
Checks: S-501

Given a running board with the shop spec published
When a browser loads `/`
Then the page title is `fig` and the page shows the field "Board token" and the button "Connect", and no journey title
And after typing `wrong` and pressing "Connect" the page says "That token was not accepted."
And after typing the owner token and pressing "Connect" the page shows "0 of 3 items verified"
And after a reload the page shows "0 of 3 items verified" without asking for the token

## E-502  Journeys, items and states in plain words
Checks: S-501

Given a board with the shop spec published where `ann` verified `C-1.test` and `oz` holds `C-1.build`
When the owner opens the console
Then there are sections headed "Shopper places an order" and "Shopper cancels an order", each with the line "0 of 2 verified"
And the row for `C-1` shows its title, "Tests: verified" and "Build: in progress"
And the row for `C-2` shows "Tests: ready" and "Build: waiting on other items"
And a section "Later" lists "Shopper earns loyalty points" and there is no section "Not building"

## E-503  Opening an item to know more
Checks: S-501

Given a board with the shop spec published
When the owner opens the console and presses the row for `C-1`
Then a panel shows the title and the body of `C-1`, the heading "Examples" with the titles and bodies of `E-1` and `E-2`, and the line `Used by: C-2, S-1, E-1, E-2`
And after pressing "Close" the panel is gone

## E-504  Before any spec
Checks: S-501

Given a fresh board
When the owner opens the console
Then the page shows "No spec has been published yet."

## E-505  The view follows the board without a reload
Checks: S-501

Given the owner has the console open on a board with the shop spec published
When `ann` claims `C-1.test`
Then within 15 seconds the row for `C-1` shows "Tests: in progress"

## E-506  When the judge last checked in
Checks: S-501

Given a board with the shop spec published at 10:00 where the runner read the queue at 10:00
When the clock is at 10:07 and the owner opens the console
Then the page shows "Judge last checked in 7 minutes ago" and not "Handed-in work is waiting and the judge is not running."
And on another board with the shop spec published where the runner never read the queue, the page shows "The judge has not checked in yet"

## E-507  Work waiting for a judge that is not running
Checks: S-501

Given a board with the shop spec published where `ann` handed in `C-1.test` at 10:00 and the runner never read the queue
When the clock is at 10:11 and the owner opens the console
Then the page shows "The judge has not checked in yet" and "Handed-in work is waiting and the judge is not running."
And after the runner reads the queue, within 15 seconds and without a reload the page shows "Judge last checked in less than a minute ago" and not the warning

## E-508  The warning starts after ten minutes
Checks: S-501

Given a board with the shop spec published where the runner read the queue at 10:00 and `ann` handed in `C-1.test` at 10:00
When the clock is at 10:10 and the owner opens the console
Then the page shows "Judge last checked in 10 minutes ago" and not "Handed-in work is waiting and the judge is not running."
And when the clock is at 10:11 and the page is reloaded it shows "Judge last checked in 11 minutes ago" and "Handed-in work is waiting and the judge is not running."

## E-510  An empty inbox
Checks: S-502

Given a board with the shop spec published
When the owner opens the console and presses "Inbox"
Then the page shows "Nothing needs you right now."

## E-511  Answering a question with one press
Checks: S-502

Given `ann` asked a blocking question `Which fee applies to gift orders?` about `C-1.test` with options `a` "Standard fee" and `b` "No fee", recommending `a`, with flip `gift orders become common`
When the owner opens the console
Then the link at the top reads "Inbox (1)"
And after pressing it the page shows "Question", `C-1.test`, the question, "Would change if: gift orders become common", and buttons "Standard fee" and "No fee" of which only "Standard fee" carries "Recommended"
And after typing `gifts ship free` into "Note (optional)" and pressing "No fee", the page shows "Nothing needs you right now." and, under "Answered", "You chose: No fee"
And the board has the card answered with `b` and note `gifts ship free`, and `C-1.test` is `claimed`

## E-512  A stuck target shows its detail only on request
Checks: S-502

Given `ann` verified `C-1.test` and `oz` disputed `C-1.build` with the text `test_place expects fee 7`
When the owner opens the console and presses "Inbox (1)"
Then the page shows "Stuck", `C-1.build` and buttons "Try again" and "Rewrite the tests", and does not show `test_place expects fee 7`
And after pressing "Details" the page shows `test_place expects fee 7`
And after pressing "Rewrite the tests" the board shows `C-1.test` `ready` and `C-1.build` `blocked`

## E-513  Assumptions are listed apart
Checks: S-502

Given a board with `question_budget` 0 where `ann` asked `Which fee applies to gift orders?` with options `a` "Standard fee" and `b` "No fee", recommending `a`
When the owner opens the console and presses "Inbox"
Then the page shows "Nothing needs you right now."
And under "Assumptions made for you" it shows the question and "Assumed: Standard fee"
And there is no section "Answered"

## E-514  No developer text
Checks: S-502

Given a board with the shop spec published and the owner has the console open on "Inbox"
When the board stops answering
Then within 15 seconds the page says "Cannot reach the board. Trying again."
And the page shows none of `{`, `Traceback`, `undefined`, `null` or `NetworkError`
