# console: examples for a project's work pages

The cast of the board examples is used: the shop spec published in project
`main`, its targets `C-1.test` to `S-1.build`, all in module `orders`, with the
titles "Place an order" (`C-1`), "Cancel an order" (`C-2`) and "Order page"
(`S-1`); workers `ann` (anthropic) and `oz` (openai). The board's clock is a fake
clock and the day is Dec 3, 2026 unless an example says otherwise. "The owner
opens P" means a browser connected with the owner token loads the address P.

## E-561  One row per item with the state of both targets
Checks: S-505

Given `ann` verified `C-1.test` and `oz` holds `C-1.build`
When the owner opens `/p/main/work`
Then the table rows are `C-1`, `C-2`, `S-1` in that order, with their titles and module `orders`
And the row `C-1` shows Tests "Verified", Build "In progress" and Attempts "1"
And the row `C-2` shows Tests "Ready", Build "Blocked" and Attempts "–"
And the "Show" buttons read "All 3", "In progress 1", "Needs you 0", "Ready 2", "Failed 0", "Blocked 2" and "Verified 0"

## E-562  Filters are kept in the address
Checks: S-505

Given the shop spec is published
When the owner opens `/p/main/work`, presses "Ready" and types `cancel` into "Search by ID or title"
Then only the row `C-2` is shown and "Ready" has `aria-pressed` true
And the address holds `show=ready` and `q=cancel`
And after a reload only the row `C-2` is shown and the search field holds `cancel`

## E-563  Nothing matches
Checks: S-505

Given the shop spec is published
When the owner opens `/p/main/work?q=refund`
Then the page shows "No item matches." and no table
And after pressing "Clear the filters" the rows `C-1`, `C-2` and `S-1` are shown, "All" is pressed and the search field is empty

## E-564  Items that failed
Checks: S-505

Given `ann` handed in `C-1.test` and the runner recorded a fail with the report `test_e1 expects fee 5`
When the owner opens `/p/main/work` and presses "Failed 1"
Then only the row `C-1` is shown, with Tests "Ready" and Attempts "1"

## E-565  Filtering by vendor
Checks: S-505

Given `ann` verified `C-1.test` and `oz` holds `C-2.test`
When the owner opens `/p/main/work` and chooses "Codex" in "Vendor", then "Claude"
Then first only the row `C-2` is shown, then only the row `C-1`

## E-566  Sorting by title
Checks: S-505

Given the shop spec is published
When the owner opens `/p/main/work` and presses the column heading "Title", then presses it again
Then the rows are first `C-2`, `S-1`, `C-1` with "Title" marked `aria-sort` ascending
And then `C-1`, `S-1`, `C-2` with "Title" marked descending, and the address holds `sort=title` and `dir=desc`

## E-567  Rows come page by page
Checks: S-505

Given `main` has a published spec of 20 contracts `C-1` to `C-20` in module `orders`, each serving one journey
When the owner opens `/p/main/work`
Then it shows "Showing 1–15 of 20 items" and "Page 1 of 2", and "Previous page" is disabled
And after "Next page" it shows the rows `C-16` to `C-20`, "Showing 16–20 of 20 items" and "Page 2 of 2"
And after choosing 30 in "Rows per page" it shows "Showing 1–20 of 20 items" and "Page 1 of 1"

## E-568  Moving a target to the front
Checks: S-505

Given the shop spec is published and nothing is claimed
When the owner opens `/p/main/work` and presses `Move C-2.test to the front`
Then the page announces `C-2.test is next in line.` and the row `C-2` shows Tests "Ready Next in line"
And the row `C-2` now has the button `Move C-2.build to the front`
And the board's front of the queue is `C-2.test`
And when `ann` then claims without naming a target, she gets `C-2.test`

## E-569  A target that can no longer be moved
Checks: S-505

Given the owner has `/p/main/work` open and the row `C-1` shows `Move C-1.test to the front`
When `ann` claims `C-1.test` and the owner presses that button before the page reads the board again
Then the page announces `C-1.test is no longer waiting to be taken.`
And within 15 seconds the row `C-1` shows Tests "In progress"

## E-570  Before any spec
Checks: S-505

Given a fresh board
When the owner opens `/p/main/work`
Then the page shows "No spec has been published yet." and no table

## E-571  The item's own words
Checks: S-506

Given the shop spec is published
When the owner opens `/p/main/work` and presses the link `C-1`
Then the address is `/p/main/item/C-1` and the `h1` is `C-1 · Place an order`
And the breadcrumb ends `Work / C-1` and the line "Tests: Ready · Build: Blocked · Module: orders" is shown
And under "What the spec says" are `Serves: J-1`, `Uses: EN-1, L-1, R-1, I-1`, the titles of `E-1` and `E-2`, and `Used by: C-2, S-1, E-1, E-2`
And after pressing the link `S-1` the `h1` is `S-1 · Order page`

## E-572  The latest report on request
Checks: S-506

Given `ann` handed in `C-1.test` with commit `a1b2c3d` followed by 33 zeros and the runner recorded a fail with the report `test_e1 expects fee 5`
When the owner opens `/p/main/item/C-1`
Then under "Attempts and results" `C-1.test` shows "Ready", "Attempt 1 of 3" and "Commit a1b2c3d", and no "Held by"
And the page does not show `test_e1 expects fee 5`
And after pressing "Show the latest report" it shows `test_e1 expects fee 5` and the button reads "Hide the latest report"

## E-573  Who holds a target
Checks: S-506

Given `oz` holds `C-2.test`
When the owner opens `/p/main/item/C-2`
Then under "Attempts and results" `C-2.test` shows "In progress", "Attempt 0 of 3" and "Held by oz (Codex)"

## E-574  What an item waits for and what waits for it
Checks: S-506

Given the shop spec is published
When the owner opens `/p/main/item/C-1`, then `/p/main/item/C-2`
Then for `C-1` "Depends on" says "Nothing." and "Waiting on it" lists `C-2.build` and `S-1.build`, each "Blocked"
And for `C-2` "Depends on" lists `C-1.build` "Blocked" and "Waiting on it" says "Nothing."

## E-575  The history of an item
Checks: S-506

Given the shop spec was published at 10:00, `ann` claimed `C-1.test` at 10:05 and handed it in at 10:20, and the runner recorded a pass at 10:30
When the owner opens `/p/main/item/C-1`
Then the "History" table has 5 rows
And the first row is "Dec 3, 2026, 10:30 UTC", `C-1.build`, "Ready to take", "Blocked", "Ready", "–"
And a row is "Dec 3, 2026, 10:05 UTC", `C-1.test`, "Claimed", "Ready", "In progress", "ann (Claude)"
And the last row is "Dec 3, 2026, 10:00 UTC", `C-1.test`, "Ready to take", "Blocked", "Ready", "–"

## E-576  What agents said about an item
Checks: S-506

Given `oz` holds `C-2.test` and gave feedback about `spec` on `C-2.test` with the text `The spec does not say what happens after the hour.`
When the owner opens `/p/main/item/C-2`, then `/p/main/item/C-1`
Then under "Agents said" the first shows "oz (Codex), about Spec:" and the text
And the second shows "No feedback on this item."

## E-577  An item that is not in the spec
Checks: S-506

Given the shop spec is published
When the owner opens `/p/main/item/C-9`
Then the page shows `There is no item C-9 in the published spec.` and a link "Work"

## E-578  Where the time went
Checks: S-507

Given the shop spec was published at 08:00 and nothing has been claimed
When the clock is at 12:00 and the owner opens `/p/main/blockers`
Then the first chart is headed "Most time went to waiting for a worker: 12.0 of 12.0 h in 7 days"
And after its "Show as table" the row "Waiting for a worker" shows "12.0 h", "0.0 h" and "new", and the row "Agent working" shows "0.0 h", "0.0 h" and "–"

## E-579  A project where nothing moves
Checks: S-507

Given a fresh board
When the owner opens `/p/main/blockers`
Then the page shows "No target moved in the last 7 days", "Nothing is holding up other work.", "No work has to wait for other work.", "No check reported its times in the last 7 days", "No build is waiting." and "No check failed in the last 7 days"

## E-580  Blockers ranked by what they hold
Checks: S-507

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers`
Then under "Blocking the most" the rows are `C-1.test` "3 waiting" "Ready", `C-1.build` "2 waiting" "Blocked", `C-2.test` "1 waiting" and `S-1.test` "1 waiting", in that order
And the first row has a button "Move to front" named `Move C-1.test to the front`

## E-581  Moving a blocker to the front
Checks: S-507

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers` and presses `Move C-1.build to the front`
Then the page announces `C-1.build is next in line.` and the row `C-1.build` shows "Next in line" and no "Move to front"
And the board's front of the queue is `C-1.build`

## E-582  A blocker that needs the owner
Checks: S-507

Given `ann` claimed `C-1.test` at 09:00 and disputed it at 09:30
When the owner opens `/p/main/blockers`
Then the row `C-1.test` shows "3 waiting", "Stuck", "ann (Claude)" and "since Dec 3, 2026, 09:30 UTC"
And it has a link "Answer in the Inbox" to `/inbox` and no "Move to front"

## E-583  The longest chain
Checks: S-507

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers`
Then the page shows "The longest chain left: 3 targets" and the list `C-1.test`, `C-1.build`, `C-2.build`
And it has the button `Move C-1.test to the front`

## E-584  The judge's time
Checks: S-507

Given two verdicts recorded today with timing setup 300, checks 60, tests 240 seconds, and setup 180, checks 0, tests 120 seconds
When the owner opens `/p/main/blockers`
Then a chart is headed "Making the sandbox and setup took 53% of the judge's time in 2 checks"
And its table shows "Making the sandbox and setup" 8.0, "Project checks" 1.0 and "Running the tests" 6.0

## E-585  Why checks failed
Checks: S-507

Given fail verdicts recorded today with the codes `TESTS_FAILED`, `TESTS_FAILED`, `SETUP_FAILED` and none
When the owner opens `/p/main/blockers`
Then a chart is headed "Most failed checks: Tests failed (2 of 4)"
And its table shows "Tests failed" 2, "Setup failed" 1 and "Other reason" 1, and no code

## E-586  Builds waiting by who wrote their tests
Checks: S-507

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test` and `oz` verified `C-1.build`
When the owner opens `/p/main/blockers`
Then under "Builds waiting for a worker" the page shows "2 with tests by Claude"

## E-587  When the rest is likely done
Checks: S-508

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test` today
When the owner opens `/p/main/analytics`
Then the page shows "At 0.4 a day, the rest is likely done on Dec 10, 2026 (between Dec 9, 2026 and Dec 13, 2026)."

## E-588  No finish date without pace
Checks: S-508

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/analytics`
Then the page shows "Nothing was verified in the last 7 days, so there is no finish date yet."
And after `ann` and `oz` verify all six targets, within 15 seconds it shows "Every target is verified."

## E-589  Verified each day, by vendor
Checks: S-508

Given `ann` verified `C-1.test` and `C-2.test` on Dec 2 and `oz` verified `C-1.build` on Dec 3
When the owner opens `/p/main/analytics` and presses "Last 7 days"
Then the address holds `days=7` and a chart is headed "3 targets verified in 7 days, 0.4 a day"
And its table has the columns "Date", "Claude", "Codex" and "Total" and 7 rows, with "Dec 2, 2026" 2, 0, 2 and "Dec 3, 2026" 0, 1, 1

## E-590  The time to verify a target
Checks: S-508

Given the shop spec was published on Dec 2 at 08:00 and `ann` verified `C-1.test` at 10:00 that day
And on Dec 3 at 08:00 the author published the spec with one word changed in `C-2`, and `ann` verified `C-2.test` at 11:00
When the owner opens `/p/main/analytics`
Then a chart is headed "Time to verify a target rose 50% to 3.0 h"
And its table shows "Dec 2, 2026" with Typical 2.0 and Targets 1, and "Dec 3, 2026" with Typical 3.0 and Targets 1

## E-591  First tries by vendor
Checks: S-508

Given `ann` handed in `C-1.test` and `S-1.test` and each passed at once, and `oz` handed in `C-2.test`, which failed once and then passed
When the owner opens `/p/main/analytics`
Then a chart is headed "Claude passes on the first try most often: 100% of 2 hand-ins"
And its table shows "Claude" 2, 2, "100%" and "Codex" 1, 0, "0%"

## E-592  Attempts verified targets needed
Checks: S-508

Given the same work as in `E-591`
When the owner opens `/p/main/analytics`
Then a chart is headed "67% of verified targets passed on their first attempt"
And its table shows "1 attempt" 2, "2 attempts" 1, "3 attempts" 0 and "Stuck" 0

## E-593  Questions and answers
Checks: S-508

Given `main` has `delegate` true and `ann` asked two simple questions at 10:00
And the owner answered the first at 10:30, and the overseer drafted option `a` for the second and answered it with `a` at 10:50
When the owner opens `/p/main/analytics`
Then under "Questions and answers" it shows "2 questions asked", "1 answered by you", "1 answered by the overseer", "0 assumptions made for you", "30 min typical wait for an answer" and "100% of the overseer's drafts you kept"

## E-594  Work by module
Checks: S-508

Given the shop spec was published at 10:00 and `ann` claimed `C-1.test` at 10:00, handed it in at 10:30 and the runner recorded a pass at 11:00
When the owner opens `/p/main/analytics`
Then the "By module" table has one row: "orders", "1 of 6", "100%", "1.0 h" and "0.5 h"
