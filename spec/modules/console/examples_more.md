# console: examples for feedback, activity, adoption and reports

## G-63  Projects in the console's other examples
Uses: G-64

The cast and wording of G-64 are used. "The
project `billing`" is a project the owner made with `origin` `code`, so it is
adopting; "fig's own project" is a project `fig` that the owner settings name
as `fig_project`. Feedback, reports and the other records are the first of
their kind on the board unless the example says otherwise.

## E-950  Feedback from agents
Checks: S-509
Uses: G-63

Given `oz` gave feedback about `spec` on `C-2.test` with the text `The hour is not defined.` at 10:00, and `ann` gave feedback about `fig` without a target with the text `Checks are slow.` at 11:00
When the owner opens `/p/main/feedback`
Then the tabs read "Feedback (2 new)", "Retros" and "Step-back reviews", and the "About" buttons read "Anything 2", "Spec 1", "Setup 0", "Tools 0", "Work 0" and "fig 1"
And the first feedback shows "fig", "ann (Claude)" and `Checks are slow.`, and the buttons "Send to fig", "Dismiss" and "Mark as noted"
And the second shows "Spec", "oz (Codex)", "while on" with a link `C-2.test`, `The hour is not defined.`, and the button "Send on"

## E-951  Marking feedback as noted
Checks: S-509
Uses: G-63

Given the feedback of `E-950`
When the owner opens `/p/main/feedback` and presses "Mark as noted" on the feedback of `oz`
Then the page shows the status "Marked as noted.", the list holds only the feedback of `ann`, and the tab reads "Feedback (1 new)"
And the board has that feedback in state `noted`
And after choosing "Noted" in "State" it is listed with the buttons "Send on" and "Dismiss" and without "Mark as noted"

## E-952  Sending feedback on as a report
Checks: S-509
Uses: G-63

Given the feedback of `E-950`
When the owner opens `/p/main/feedback` and presses "Send on" on the feedback of `oz`
Then the page shows the status "Sent on as report 1."
And the board has that feedback `sent` and a report 1 in `main` of kind `improvement` made from it
And after choosing "Sent on" in "State" it shows "Sent as report 1" and no buttons

## E-953  Sending to fig before fig's own project is chosen
Checks: S-509
Uses: G-63

Given the feedback of `E-950` and the owner settings have `fig_project` null
When the owner opens `/p/main/feedback` and presses "Send to fig"
Then the page shows the alert "Choose fig's own project in Settings first."
And the feedback of `ann` is still listed and still `new` on the board

## E-954  A session's retro
Checks: S-509
Uses: G-63

Given `ann` verified `C-1.test` and gave a retro with went_well `Small packets.`, slowed_me empty, unclear `Fee rounding.` and fig_should `Run tests before handing in.`
When the owner opens `/p/main/feedback?tab=retros`
Then the retro shows "ann (Claude)", "Went well" with `Small packets.`, "Was unclear" with `Fee rounding.` and "fig should" with `Run tests before handing in.`
And it shows no "Slowed me down"
And it shows `Targets: C-1.test` and `Journeys: J-1`

## E-955  A step-back review and its proposal
Checks: S-509
Uses: G-63

Given the owner opened a review with the reason `Builds are slow`, `ann` took it and proposed the title `Cache the sandbox`, problem `Setup takes 4 minutes.`, change `Keep a ready sandbox.`, gain `3 minutes a check`, effort `small`, kind `setup`
When the owner opens `/p/main/feedback` and presses "Step-back reviews"
Then the page shows "Review 1", "Asked by you", `Builds are slow` and "Under way with ann"
And the proposal shows the heading "Cache the sandbox", "Setup", "Effort: Small", "Problem: Setup takes 4 minutes.", "Change: Keep a ready sandbox." and "Gain: 3 minutes a check"
And it has a field "Note (optional)" and the buttons "Accept" and "Decline"

## E-956  Accepting a proposal
Checks: S-509
Uses: G-63

Given the review and proposal of `E-955`
When the owner opens `/p/main/feedback?tab=reviews`, types `Yes, please` into "Note (optional)" and presses "Accept"
Then the page shows the status "Accepted: Cache the sandbox."
And the proposal shows "Accepted. It became report 1." and "Your note: Yes, please", and no "Accept"
And the board has the proposal `accepted` with note `Yes, please` and a report 1 of kind `setup`

## E-957  No review yet
Checks: S-509
Uses: G-63

Given the shop spec is published and no review was ever opened
When the owner opens `/p/main/feedback?tab=reviews`
Then the page shows "No step-back review yet. Press Step back to start one."

## E-958  The activity, last first
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` at 10:00 and handed it in at 10:20
When the owner opens `/p/main/activity`
Then the first row of the table shows "Dec 3, 2026, 10:20 UTC", "Handed in", the link `C-1.test`, and the text of the board's `submitted` entry
And the second row shows "Dec 3, 2026, 10:00 UTC", "Claimed" and the link `C-1.test`

## E-959  Activity of one kind
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` and `oz` claimed `C-2.test`
When the owner opens `/p/main/activity` and chooses "Claimed" in "Kind"
Then the page shows "2 entries", every row shows "Claimed", and the address holds `kind=claimed`

## E-960  Activity of one target
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` and `oz` claimed `C-2.test`
When the owner opens `/p/main/activity`, types `C-2.test` into "Target" and presses Enter
Then every row shows the link `C-2.test`, and the address holds `target=C-2.test`

## E-961  Activity page by page
Checks: S-510
Uses: G-63

Given the owner moved `C-1.test` to the front 45 times
When the owner opens `/p/main/activity?kind=fronted`
Then the page shows "45 entries", "Page 1 of 3" and 20 rows, and "Previous page" is disabled
And after "Next page" it shows "Page 2 of 3" and the address holds `page=2`
And after choosing 50 in "Rows per page" it shows "Page 1 of 1" and 45 rows

## E-962  No activity of a kind
Checks: S-510
Uses: G-63

Given the shop spec is published
When the owner opens `/p/main/activity` and chooses "Retro" in "Kind"
Then the page shows "No activity matches." and "0 entries"

## E-963  A project that is not adopting
Checks: S-513
Uses: G-63

Given the shop spec is published in `main`, which is in stage `building`
When the owner opens `/p/main/adoption`
Then the page shows "This project is not being adopted." and no "Areas"

## E-964  Not ready to finish adoption
Checks: S-513
Uses: G-63

Given the project `billing` with nothing published and no way in
When the owner opens `/p/billing/adoption`
Then the page shows "Not ready to finish adoption", each text of the board's `missing` as a list item, "0 ways in" and "0 disagreements open"
And there is no button "Finish adoption"

## E-965  Areas and ways in
Checks: S-513
Uses: G-63

Given the shop spec is published in `billing` with the ways in `POST /orders/<n>/place` (`endpoint`, area `orders`, item `C-1`) and `shop export` (`command`, area `orders`, no item)
When the owner opens `/p/billing/adoption`
Then the "Areas" table has the row "orders", 3, 0, 0, "0%", "Not yet"
And the "Ways in" table has the row `POST /orders/<n>/place`, "Endpoint", "orders" and the link `C-1` to `/p/billing/item/C-1`
And the row `shop export`, "Command", "orders", "No item yet"

## E-966  Settling a disagreement
Checks: S-513
Uses: G-63

Given the shop spec is published in `billing`, `ann` verified `C-1.test` there and the runner posted a failing baseline for `C-1.build` with the report `fee was 7`
When the owner opens `/p/billing/adoption`
Then under "Where the code and the spec disagree" the card shows "Card 1", the link `C-1.build` and the board's question, and not `fee was 7`
And after pressing "Details" it shows `fee was 7`
And its buttons read "The spec is right: change the code after adoption" and "The code is right: change the spec", only the second carrying "Recommended"
And after pressing the second the page shows the status "Answered: The code is right: change the spec." and shows "No disagreement is open."
And the board has the card answered with `change_spec` and a report of kind `correction`

## E-967  Finishing adoption
Checks: S-513
Uses: G-63

Given the shop spec is published in `billing` with the way in `POST /orders/<n>/place` naming `C-1`, its three test targets verified and a passing baseline posted for each build target
When the owner opens `/p/billing/adoption` and presses "Finish adoption"
Then the page shows "Ready to finish adoption" before the press, and afterwards shows the status "Adoption finished. Workers may now change the code."
And the project header shows "Building" and the tab "Adoption" is gone
And the board has `billing` in stage `building`

## E-968  Themes of feedback about fig
Checks: S-518
Uses: G-63

Given `ann` gave feedback about `fig` in `main` with the text `Checks are slow.`, `oz` gave feedback about `fig` in the project `cafe` with the text `Setup takes minutes.`, and the overseer grouped both in the theme `Slow checks`
When the owner opens `/improve`
Then the page shows "Feedback about fig: 2", "Open themes: 1" and "Sent to fig: 0"
And under "Themes" the heading "Slow checks" with "Open", "2 feedback", "main: 1", "cafe: 1", `Checks are slow.` with "ann in main" and `Setup takes minutes.` with "oz in cafe"
And the page shows "Every piece of feedback about fig is in a theme."

## E-969  Sending a theme to fig
Checks: S-518
Uses: G-63

Given the theme of `E-968` and fig's own project
When the owner opens `/improve` and presses "Send to fig"
Then the page shows the status "Sent to fig as report 1." and the theme shows "Sent to fig" and "Sent to fig as report 1", and no button "Send to fig"
And the board has report 1 of kind `fig` in the project `fig`, and the theme `sent`

## E-970  Sending a theme with no fig project
Checks: S-518
Uses: G-63

Given the theme of `E-968` and the owner settings have `fig_project` null
When the owner opens `/improve` and presses "Send to fig"
Then the page shows the alert "Choose fig's own project in Settings first." and the theme still shows "Open"

## E-971  Feedback about fig not yet in a theme
Checks: S-518
Uses: G-63

Given `oz` gave feedback about `fig` in `main` with the text `The packet is too long.` at 10:00
When the owner opens `/improve`
Then under "Not in a theme yet" the page shows `The packet is too long.`, "oz (Codex) in main" and "Dec 3, 2026, 10:00 UTC"
And under "Themes" it shows "No theme yet. The overseer groups feedback about fig into themes."

## E-972  Reporting a bug
Checks: S-519
Uses: G-63

Given the shop spec is published
When the owner opens `/p/main/reports`, chooses "Bug" in "Kind", types `Gift orders cost 5` into "Title" and `Gift orders should ship free.` into "What should change" and presses "Send report"
Then the page shows the status "Report 1 sent." and the form is empty
And the list shows "Report 1", the heading "Gift orders cost 5", "Bug", "Open" and "From you"
And the board has report 1 in `main` of kind `bug` by `owner`

## E-973  A report without a title
Checks: S-519
Uses: G-63

Given the shop spec is published
When the owner opens `/p/main/reports`, types `Gift orders should ship free.` into "What should change" and presses "Send report"
Then the field "Title" is marked with "Give a title." and `aria-invalid`, and the board has no report

## E-974  A report about fig
Checks: S-519
Uses: G-63

Given fig's own project
When the owner opens `/p/main/reports`, chooses "Problem with fig", types `Slow checks` and `Checks take 7 minutes.` and presses "Send report"
Then the page shows the status "Report 1 sent to fig's own project." and its list shows "No report matches."
And `/p/fig/reports` shows "Report 1" with "Problem with fig" and "From you in main"

## E-975  A report about fig with no fig project
Checks: S-519
Uses: G-63

Given the owner settings have `fig_project` null
When the owner sends a report of kind "Problem with fig" from `/p/main/reports`
Then the page shows the alert "Choose fig's own project in Settings first." and the board has no report

## E-976  Declining a report
Checks: S-519
Uses: G-63

Given report 1 in `main` is `open`
When the owner opens `/p/main/reports`, presses "Decline" and then "Decline report" with "Why" empty
Then the field "Why" is marked with "Say why." and the report is still `open`
And after typing `Works as intended.` into "Why" and pressing "Decline report" it shows the status "Report 1 declined." and shows "Declined" and "Declined: Works as intended."
And the board has report 1 `declined` with that reason

## E-977  Reports by state
Checks: S-519
Uses: G-63

Given report 1 in `main` is `open` and report 2 is `declined` with the reason `Duplicate.`
When the owner opens `/p/main/reports` and chooses "Declined" in "State"
Then only "Report 2" is listed, with "Declined: Duplicate.", and the address holds `state=declined`

## E-978  A report taken into the spec
Checks: S-519
Uses: G-63

Given the overseer took report 1 in `main`, the author published revision `r2`, and the overseer marked report 1 done with revision `r2`
When the owner opens `/p/main/reports`
Then report 1 shows "In the spec" and "In the spec since revision r2", and no button "Decline"
