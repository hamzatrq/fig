# console: examples for the owner's further controls

## E-1000  What each project card shows
Checks: S-501
Uses: G-62

Given the morning's work; the launcher started session 1 of `main` for `anthropic`; the owner opened a step-back review in `main` that `ann` took and in which she proposed `Cache the sandbox` and `Run small tests first`; and `cafe`'s overseer saved the shop spec as a draft
When the owner opens `/`
Then the article "main" shows "1 session running", "2 proposals" and no "Draft waiting"
And the article "cafe" shows "0 sessions running", "Draft waiting" and no "proposal"

## E-1001  The sparkline of a project card
Checks: S-501
Uses: G-62

Given the morning's work
When the owner opens `/`
Then the article "main" holds a chart with the heading "From 0 to 4 targets verified in 14 days" and a legend naming "Verified"
And after pressing "Show as table" in that article, a table with the columns "Day" and "Verified" has 14 rows, the first "Nov 21, 2026", "0" and the last "Dec 4, 2026", "4", and the button reads "Show as chart"

## E-1002  Step back in every project
Checks: S-501
Uses: G-62

Given the projects `main` and `cafe`, and a step-back review of `main` that is open
When the owner opens `/`, presses "Step back in every project", types `checks got slow` into "Why (optional)" and presses "Start reviews"
Then the page shows the status "Step-back reviews started in 1 project."
And the board has a review of `cafe` with trigger `owner` and reason `checks got slow`, and still one review of `main`
And after pressing "Step back in every project" and "Start reviews" again the page shows the status "Every project already has one open."

## E-1003  Cancelling a step back everywhere
Checks: S-501
Uses: G-62

Given the projects `main` and `cafe` with no review
When the owner opens `/`, presses "Step back in every project" and then "Cancel"
Then the dialog is gone, the button "Step back in every project" has the focus, and the board has no review
And with the dialog open, axe-core with the tags of every page finds no violation and Escape closes it

## E-1004  Accepting a proposal in the inbox
Checks: S-502
Uses: G-62

Given the owner opened a step-back review in `main` that `ann` took and in which she proposed `Cache the sandbox` with problem `Checks spend 4 minutes installing tools`, change `Keep a ready sandbox image`, gain `About 3 hours a week`, effort `small` and kind `setup`
When the owner opens `/inbox`
Then under "Proposals" the article "Cache the sandbox" shows "main", "Effort: Small", "Problem: Checks spend 4 minutes installing tools", "Change: Keep a ready sandbox image" and "Gain: About 3 hours a week"
And after typing `yes, this week` into its "Note (optional)" and pressing "Accept Cache the sandbox", the page shows the status "Accepted: Cache the sandbox." and has no heading "Proposals"
And the board has that proposal `accepted` with note `yes, this week`

## E-1005  Declining a proposal, and proposals follow the project
Checks: S-502
Uses: G-62

Given the shop spec published in `main` and in `cafe`; in each, the owner opened a step-back review that a worker of the project took, proposing `Cache the sandbox` in `main` and `Split the menu module` in `cafe`
When the owner opens `/inbox` and presses "cafe (0)"
Then under "Proposals" only "Split the menu module" is shown
And after pressing "Decline Split the menu module" the page shows the status "Declined: Split the menu module." and the board has that proposal `declined`
And after pressing "All projects (0)" "Cache the sandbox" is shown

## E-1006  Drafts to publish
Checks: S-502
Uses: G-62

Given `cafe`'s overseer saved the shop spec as a draft at 09:10 and `main` has no draft
When the owner opens `/inbox`
Then under "Drafts to publish" a link "Draft of cafe" goes to `/p/cafe/product?draft=1`, next to "Saved Dec 4, 2026, 09:10 UTC: 16 added, 0 changed, 0 removed", and there is no "Draft of main"
And after pressing "main (0)" there is no heading "Drafts to publish"

## E-1007  Where the board tokens come from
Checks: S-504
Uses: G-62

Given a board started with a runner token and a launcher token in its environment
When the owner opens `/settings`
Then under "Board tokens" the page shows "The owner token is set where the board runs." and the groups "Runner token" and "Launcher token" each say "Set where the board runs"

## E-1008  A new runner token
Checks: S-504
Uses: G-62

Given a board started with the runner token R1
When the owner opens `/settings`, presses "New runner token" and in the dialog "Make a new runner token?" presses "Make a new token"
Then the page shows "Runner token" with a token starting `fig_`, "Shown once. Copy it now." and a button "Copy runner token"
And reading the judge's queue with R1 is refused with 401 and with the new token answers 200
And after pressing "Done" the token is shown nowhere and the group "Runner token" says "Made here on Dec 4, 2026"

## E-1009  Cancelling a new board token
Checks: S-504
Uses: G-62

Given a board started with the runner token R1
When the owner opens `/settings`, presses "New runner token" and then "Cancel"
Then no token is shown, the group "Runner token" still says "Set where the board runs", and R1 still reads the judge's queue

## E-1010  Stopping a session
Checks: S-511
Uses: G-62

Given the launcher started session 1 of `cafe` for `anthropic` at 10:00 with 3 hours
When the owner opens `/p/cafe/settings`
Then under "Workers" the page shows "claude-1 (Claude), ends Dec 4, 2026, 13:00 UTC" and a button "Stop claude-1"
And after pressing it, the dialog "Stop claude-1?" says "Its work goes back to ready."; after "Stop session" the page shows the status "Stopping claude-1.", shows "Stopping" in place of the button, and the board has session 1 with `stop_requested_at` set
And the launcher's list of what to start holds `"stop": [1]`

## E-1011  Not stopping, and a session that already ended
Checks: S-511
Uses: G-62

Given the launcher started session 1 of `cafe` for `anthropic`
When the owner opens `/p/cafe/settings`, presses "Stop claude-1" and then "Cancel"
Then the board has session 1 with `stop_requested_at` null and the button "Stop claude-1" is still shown
And after the owner presses "Stop claude-1" again, the launcher ends session 1, and the owner presses "Stop session", the page shows the alert "claude-1 has already ended."

## E-1012  Telling the overseer
Checks: S-511
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/p/cafe/settings` and presses "Tell the overseer"
Then a dialog "Tell the overseer" holds the field "What should the overseer know?" and the buttons "Send" and "Cancel"
And after pressing "Send" with the field empty, the page marks the field with "Write a note." and the board has no note
And after typing `Stop new work at 23:00` and pressing "Send", the page shows the status "Sent to the overseer." and `cafe`'s notes hold one `unread` note with that text, and `main`'s none

## E-1013  The dialog to tell the overseer
Checks: S-511
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/p/cafe/settings`, presses "Tell the overseer", types `Use the new menu` and presses "Send"
Then the page shows the status "Sent to the overseer." and `cafe`'s notes hold that note
And with the dialog open, axe-core with the tags of every page finds no violation, and Escape closes it and gives focus back to "Tell the overseer"

## E-1180  Journeys on the overview before their tests exist
Checks: S-503
Uses: G-62, G-49

Given `main` with the shop spec published at 08:00, its `J-1` holding the shop flow and `J-2` no flow table
When the owner opens `/p/main`
Then under "Journeys" the row `J-1 Shopper places an order` shows "0 of 2 items verified" and "Journey test not written"
And the row `J-2 Shopper cancels an order` shows "0 of 2 items verified" and "No flow"
And neither row shows "Done"

## E-1181  A journey test written but not run
Checks: S-503
Uses: G-62, G-49

Given the board of "Journeys on the overview before their tests exist", where `ann` then verified `J-1.test`
When the owner opens `/p/main`
Then the row `J-1 Shopper places an order` shows "Not run yet" and not "Done"

## E-1182  A journey that fails end to end
Checks: S-503
Uses: G-62, G-49

Given the board of "A journey test written but not run", where the runner then posted a run of `J-1` with result `fail` and report `test_step_2_places_the_order failed` at 09:50
When the owner opens `/p/main`
Then the row `J-1 Shopper places an order` shows "Fails end to end since Dec 4, 2026, 09:50 UTC" and not "Done"

## E-1183  A journey that works end to end but is not done
Checks: S-503
Uses: G-62, G-49

Given the board of "A journey test written but not run", where `C-1.test` and `S-1.test` are verified, `C-1.build` is not, and the runner posted a run of `J-1` with result `pass` at 09:55
When the owner opens `/p/main`
Then the row `J-1 Shopper places an order` shows "Works end to end" and not "Done"

## E-1184  A journey that is done
Checks: S-503
Uses: G-62, G-49

Given `main` with the shop spec published, its `J-1` holding the shop flow; every target of the spec is verified, `J-1.test` included, and the runner posted a run of `J-1` with result `pass` at 09:55
When the owner opens `/p/main`
Then the row `J-1 Shopper places an order` shows "2 of 2 items verified", "Works end to end" and "Done"
And the row `J-2 Shopper cancels an order` shows "2 of 2 items verified" and "No flow", and not "Done"

## E-1185  Journeys done on the project cards
Checks: S-501
Uses: G-62, G-49

Given the board of "A journey that is done", and the project `cafe` with no spec
When the owner opens `/`
Then the article "main" shows "1 of 2 journeys done"
And the article "cafe" shows "0 of 0 journeys done"

## E-1186  No journey is done before its test passes
Checks: S-501
Uses: G-62, G-49

Given the board of "A journey test written but not run"
When the owner opens `/`
Then the article "main" shows "0 of 2 journeys done"
