# console: examples for the whole board

## G-62  The console examples' cast
Uses: G-40, G-41, G-42

The cast of G-40 and G-41 is used: the shop spec, workers `ann` and `amy`
(`anthropic`) and `oz` (`openai`), the first project `main`, the project `cafe`
with repository `https://github.com/acme/cafe`, and "a simple question". The
board was made at Dec 4, 2026, 08:00 UTC and its clock reads Dec 4, 2026, 10:00
UTC unless an example says otherwise. The board has a launcher token, and "the launcher" is a request made
with it.

- "The owner opens P" means: a browser 1280 CSS pixels wide loads P of the
  running board, types the owner token into "Board token" and presses
  "Connect".
- "The morning's work": in `main` the shop spec is published with revision `r1`
  at 08:00; `ann` verifies `C-1.test` at 09:00; `oz` verifies `C-1.build` at
  09:30; `ann` verifies `C-2.test` and then `S-1.test` at 09:30.
- "Checked as every page" means: at widths 320, 390, 768, 1280 and 1920, in the
  light and the dark colour scheme, axe-core with the tags `wcag2a`, `wcag2aa`,
  `wcag21a` and `wcag21aa` finds no violation, the page has one `h1` and one
  `main`, the first Tab focuses "Skip to content", and the document's scroll
  width is not larger than the viewport's.

## E-501  Connecting
Checks: S-501
Uses: G-62

Given a board with the shop spec published in `main`
When a browser loads `/`
Then the page title is `fig`, the `h1` is "Connect to your board", the page shows the field "Board token" and the button "Connect", and there is no navigation
And after typing `wrong` and pressing "Connect", and again after typing `main`'s worker token, the page shows the alert "That token was not accepted."
And after typing the owner token and pressing "Connect" the `h1` is "Projects"
And after a reload the `h1` is "Projects" without the token being asked for

## E-502  Every route loads by its address
Checks: S-501
Uses: G-62

Given a fresh board
When the owner opens `/settings`
Then the `h1` is "Settings"
And loading `/nowhere` shows the `h1` "Page not found", "This page does not exist." and a link "Projects"
And loading `/p/zzz` shows the `h1` "Project not found" and "There is no project zzz.", and no navigation "Project"

## E-503  The side navigation on a wide screen
Checks: S-501
Uses: G-62

Given `main` with the shop spec published, `ann` verified `C-1.test`, then claimed `C-2.test` and asked a simple question about it; and the project `cafe` with no spec
When the owner opens `/`
Then the navigation "Board" holds the links "Projects", "Inbox (1)", "Improve fig", "Settings", "main 1/6", "cafe 0/0" and "New project", in that order
And the link "Projects" has `aria-current="page"` and there is no navigation "Tabs"

## E-504  The top bar and bottom tabs on a phone
Checks: S-501
Uses: G-62

Given the board of "The side navigation on a wide screen"
When the owner opens `/` in a browser 390 CSS pixels wide
Then there is no navigation "Board"; the select "Go to a project" has the options "All projects", "main", "cafe" and "New project"; and the navigation "Tabs" holds "Projects", "Inbox (1)", "Improve" and "Settings", each at least 44 by 44 pixels
And choosing "cafe" in "Go to a project" loads `/p/cafe` with the `h1` "cafe"

## E-505  One card per project
Checks: S-501
Uses: G-62

Given the morning's work, then `oz` claimed `C-2.build` and asked a simple question about it; and the project `cafe`, paused
When the owner opens `/`
Then the summary heading is "1 card waits for you." followed by a link "Open the inbox", and the page shows "4 targets verified today"
And the article "main" shows "Building", "No repository", "4 of 6 targets verified", "Verified today: 4", "Waits for you: 1" and "Finish: about Dec 8, 2026"
And the article "cafe" shows "Paused", `https://github.com/acme/cafe`, "0 of 0 targets verified", "Waits for you: nothing" and "Finish: not known yet"
And pressing the link "main" loads `/p/main`

## E-506  A finished project and one being adopted
Checks: S-501
Uses: G-62

Given `main` where all six targets of the shop spec are verified, and a project `shop` made with `origin` `code`
When the owner opens `/`
Then the summary heading is "Nothing waits for you." and there is no link "Open the inbox"
And the article "main" shows "Finish: done"
And the article "shop" shows "Adopting" and "Changes are locked until adoption ends."

## E-507  When the judge last checked in
Checks: S-501
Uses: G-62

Given a board with the shop spec published at 10:00 where the runner read the queue at 10:00
When the clock is at 10:07 and the owner opens `/`
Then the page shows "Judge last checked in 7 minutes ago" and not "Handed-in work is waiting and the judge is not running."
And on another board with the shop spec published where the runner never read the queue, the page shows "The judge has not checked in yet"

## E-508  Work waiting for a judge that is not running
Checks: S-501
Uses: G-62

Given a board with the shop spec published where `ann` handed in `C-1.test` at 10:00 and the runner never read the queue
When the clock is at 10:11 and the owner opens `/`
Then the page shows "The judge has not checked in yet" and "Handed-in work is waiting and the judge is not running."
And after the runner reads the queue, within 15 seconds and without a reload the page shows "Judge last checked in less than a minute ago" and not the warning

## E-509  The warning starts after ten minutes
Checks: S-501
Uses: G-62

Given a board with the shop spec published where the runner read the queue at 10:00 and `ann` handed in `C-1.test` at 10:00
When the clock is at 10:10 and the owner opens `/`
Then the page shows "Judge last checked in 10 minutes ago" and not "Handed-in work is waiting and the judge is not running."
And when the clock is at 10:11 and the page is reloaded it shows "Judge last checked in 11 minutes ago" and the warning

## E-510  The projects page fits and is accessible
Checks: S-501
Uses: G-62

Given the board of "The side navigation on a wide screen"
When the owner opens `/`
Then it is checked as every page
And with the keyboard alone, pressing Tab until the link "cafe 0/0" has a visible focus and pressing Enter loads `/p/cafe`

## E-511  An empty inbox
Checks: S-502
Uses: G-62

Given a fresh board
When the owner opens `/inbox`
Then the page shows "Nothing needs you right now." and no heading "Answered", "Assumptions made for you" or "Done for you"

## E-512  Answering a question with one press
Checks: S-502
Uses: G-62

Given `ann` holds `C-1.test` of `main` and asked a blocking question `Which fee applies to gift orders?` with options `a` "Standard fee" and `b` "No fee", recommending `a`, with flip `gift orders become common`; it is card 1
When the owner opens `/inbox`
Then the article "Which fee applies to gift orders?" shows "Question", "main", "card 1", a link `C-1.test` to `/p/main/item/C-1` and "Would change if: gift orders become common"
And its buttons are named "Standard fee" and "No fee", and only "Standard fee" is described by the text "Recommended" next to it
And after typing `gifts ship free` into "Note (optional)" and pressing "No fee", the page shows the status "Answered card 1: No fee.", the page shows "Nothing needs you right now." and, under "Answered", "You chose: No fee"
And the board has card 1 answered with `b` and note `gifts ship free`, and `C-1.test` is `claimed`

## E-513  Stuck work shows its detail only on request
Checks: S-502
Uses: G-62

Given `ann` verified `C-1.test` and `oz` disputed `C-1.build` with the text `test_place expects fee 7`
When the owner opens `/inbox`
Then the card shows "Stuck", `C-1.build` and the buttons "Try again" and "Rewrite the tests", and not `test_place expects fee 7`
And after pressing "Details" it shows `test_place expects fee 7`, and after pressing it again it does not
And after pressing "Rewrite the tests" the board has `C-1.test` `ready` and `C-1.build` `blocked`

## E-514  Assumptions are listed apart
Checks: S-502
Uses: G-62

Given a board with `question_budget` 0 where `ann` asked a simple question
When the owner opens `/inbox`
Then the page shows "Nothing needs you right now."
And under "Assumptions made for you" it shows `Which fee applies to gift orders?` and "Assumed: Standard fee"
And there is no heading "Answered"

## E-515  Cards from every project, filtered by project
Checks: S-502
Uses: G-62

Given the shop spec is published in `main` and in `cafe`; in `main`, `ann` asked a simple question (card 1); in `cafe`, its worker `amy` claimed `C-1.test` and asked a simple question (card 2)
When the owner opens `/inbox`
Then the group "Project" holds "All projects (2)", "main (1)" and "cafe (1)", "All projects (2)" is pressed, and card 1 comes before card 2
And after pressing "cafe (1)" the address is `/inbox?project=cafe` and only card 2 is shown, also after a reload

## E-516  Filtering by kind
Checks: S-502
Uses: G-62

Given in `main` `ann` verified `C-1.test`, claimed `C-2.test` and asked a simple question (card 1), and `oz` claimed `C-1.build` and disputed it (card 2)
When the owner opens `/inbox` and chooses "Stuck" in "Kind"
Then only card 2 is shown
And after choosing "Questions" only card 1 is shown

## E-517  A card the overseer drafted
Checks: S-502
Uses: G-62

Given card 1 is an open simple question that the overseer drafted with option `b` and reasoning `Gift orders were free in the old shop.`
When the owner opens `/inbox`
Then card 1 shows "Overseer suggests: No fee" and `Gift orders were free in the old shop.`
And its button "Standard fee" is still the one described by "Recommended"

## E-518  What the overseer did for the owner
Checks: S-502
Uses: G-62

Given `main` has `delegate` true and the overseer answered card 1, an open simple question, with option `a` and note `Matches the fee table.`
When the owner opens `/inbox`
Then the page says "Nothing needs you right now." and has no heading "Answered"
And under "Done for you" it shows "main" and `Answered card 1 with "Standard fee": Matches the fee table.`

## E-519  A card someone else answered first
Checks: S-502
Uses: G-62

Given card 1 is an open simple question in `main`, `main` has `delegate` true, and the owner has `/inbox` open showing card 1
When the test holds the page's reads of the board (Playwright `page.route` on `/api/` GET requests), the overseer answers card 1 with `a` through the board's interface, the test releases the reads, and the owner presses "No fee" before the page shows the change
Then the page shows the alert "Someone answered this card already." and card 1 is no longer shown among the open cards
And the board still has card 1 answered with `a`

## E-520  No developer text
Checks: S-502
Uses: G-62

Given an open simple question and the owner has `/inbox` open
When the board stops answering
Then within 15 seconds the page shows the alert "Cannot reach the board. Trying again." and still shows the question
And the page shows none of `{`, `Traceback`, `undefined`, `null` or `NetworkError`

## E-521  The inbox fits and is accessible
Checks: S-502
Uses: G-62

Given `ann` holds `C-1.test` and asked a simple question about it
When the owner opens `/inbox`
Then it is checked as every page, and every option button is at least 44 by 44 pixels
And with the keyboard alone, Tab reaches "Note (optional)" and then the option buttons, and Enter on "Standard fee" answers the card

## E-522  Connecting Claude
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings`, types `sk-ant-oat01-e522` into "Claude token" and presses "Save Claude token"
Then the page shows the status "Saved." and the group "Claude" says "Connected, updated Dec 4, 2026"; "Codex" and "GitHub" say "Not connected"
And the page's text and fields hold `sk-ant-oat01-e522` nowhere, also after a reload
And after pressing "Remove Claude token" the group says "Not connected", the page shows the status "Removed.", and the board's `claude` connection is not set

## E-523  Help for each connection
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings`
Then the group "Claude" shows `claude setup-token`, the group "Codex" shows `codex login --device-auth` and `~/.codex/auth.json`, and the group "GitHub" shows "read and push"

## E-524  Sessions at once
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings`
Then "Claude sessions at once" and "Codex sessions at once" each hold 1
And after pressing "More Claude sessions" twice the field holds 3, the page shows the status "Saved." and the board's owner settings have `limits` `{"anthropic": 3, "openai": 1}`
And after pressing "Fewer Codex sessions" the board has `openai` 0 and "Fewer Codex sessions" is disabled

## E-525  A notification channel
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings`, types `http://ntfy.sh/fig-e525` into "ntfy topic address" and presses "Save ntfy topic address"
Then the page marks the field "ntfy topic address" with "Give an address that starts with https://." and the board's `ntfy` channel is not set
And after typing `https://ntfy.sh/fig-e525` and pressing "Save ntfy topic address", "Phone (ntfy)" says "Set, updated Dec 4, 2026", "Slack" says "Not set", the board's `ntfy` channel is set, and `fig-e525` is shown nowhere

## E-526  Choosing what to be told about
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings`
Then the five checkboxes of "Tell me when" are checked
And after unchecking "A journey is verified" the board's owner settings have `events` `["card", "project", "judge_quiet", "proposals"]`, and after a reload that box is still unchecked

## E-527  When a review starts by itself, and fig's own project
Checks: S-504
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/settings`
Then "Start a review when targets take longer by (%)" holds 30 and "Reports about fig go to" shows "Nowhere yet"
And after typing 50 and pressing "Save" the board has `review_slowdown` 50; after typing 5 and pressing "Save" the page marks the field with "Choose a number from 10 to 500." and the board still has 50
And after choosing "cafe" in "Reports about fig go to" the board has `fig_project` `cafe`

## E-528  Disconnecting this browser
Checks: S-504
Uses: G-62

Given a fresh board
When the owner opens `/settings` and presses "Disconnect"
Then the page shows the connect page, with the `h1` "Connect to your board", also after a reload

## E-529  The settings page fits and is accessible
Checks: S-504
Uses: G-62

Given the Claude connection is set
When the owner opens `/settings`
Then it is checked as every page
And with the keyboard alone, Space on "A card needs me" unchecks it and the page shows the status "Saved."
