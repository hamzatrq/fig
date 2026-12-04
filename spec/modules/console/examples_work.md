# console: examples for a project's work pages

## G-64  The work pages' examples
Uses: G-40, G-41

The cast of G-40 and G-41 is used: the shop spec published in project
`main`, its targets `C-1.test` to `S-1.build`, all in module `orders`, with the
titles "Place an order" (`C-1`), "Cancel an order" (`C-2`) and "Order page"
(`S-1`); workers `ann` (anthropic) and `oz` (openai). The board's clock is a fake
clock and the day is Dec 3, 2026 unless an example says otherwise. "The owner
opens P" means a browser connected with the owner token loads the address P.

## E-561  One row per item with the state of both targets
Checks: S-505
Uses: G-64

Given `ann` verified `C-1.test` and `oz` holds `C-1.build`
When the owner opens `/p/main/work`
Then the table rows are `C-1`, `C-2`, `S-1` in that order, with their titles and module `orders`
And the row `C-1` shows Tests "Verified", Build "In progress" and Attempts "1"
And the row `C-2` shows Tests "Ready", Build "Blocked" and Attempts "–"
And the "Show" buttons read "All 3", "In progress 1", "Needs you 0", "Ready 2", "Failed 0", "Blocked 2" and "Verified 0"

## E-562  Filters are kept in the address
Checks: S-505
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/work`, presses "Ready 3" and types `cancel` into "Search by ID or title"
Then only the row `C-2` is shown and the button now named "Ready 1" has `aria-pressed` true
And the address holds `show=ready` and `q=cancel`
And after a reload only the row `C-2` is shown and the search field holds `cancel`

## E-563  Nothing matches
Checks: S-505
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/work?q=refund`
Then the page shows "No item matches." and no table
And after pressing "Clear the filters" the rows `C-1`, `C-2` and `S-1` are shown, "All" is pressed and the search field is empty

## E-564  Items that failed
Checks: S-505
Uses: G-64

Given `ann` handed in `C-1.test` and the runner recorded a fail with the report `test_e1 expects fee 5`
When the owner opens `/p/main/work` and presses "Failed 1"
Then only the row `C-1` is shown, with Tests "Ready" and Attempts "1"

## E-565  Filtering by vendor
Checks: S-505
Uses: G-64

Given `ann` verified `C-1.test` and `oz` holds `C-2.test`
When the owner opens `/p/main/work` and chooses "Codex" in "Vendor", then "Claude"
Then first only the row `C-2` is shown, then only the row `C-1`

## E-566  Sorting by title
Checks: S-505
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/work` and presses the column heading "Title", then presses it again
Then the rows are first `C-2`, `S-1`, `C-1` with "Title" marked `aria-sort` ascending
And then `C-1`, `S-1`, `C-2` with "Title" marked descending, and the address holds `sort=title` and `dir=desc`

## E-567  Rows come page by page
Checks: S-505
Uses: G-64

Given `main` has a published spec of 20 contracts `C-1` to `C-20` in module `orders`, each serving one journey
When the owner opens `/p/main/work`
Then it shows "Showing 1–15 of 20 items" and "Page 1 of 2", and "Previous page" is disabled
And after "Next page" it shows the rows `C-16` to `C-20`, "Showing 16–20 of 20 items" and "Page 2 of 2"
And after choosing 30 in "Rows per page" it shows "Showing 1–20 of 20 items" and "Page 1 of 1"

## E-568  Moving a target to the front
Checks: S-505
Uses: G-64

Given the shop spec is published and nothing is claimed
When the owner opens `/p/main/work` and presses `Move to front: C-2.test`
Then the page shows the status `C-2.test is next in line.` and the row `C-2` shows Tests "Ready Next in line"
And the row `C-2` now has the button `Move to front: C-2.build`
And the board's front of the queue is `C-2.test`
And when `ann` then claims without naming a target, she gets `C-2.test`

## E-569  A target that can no longer be moved
Checks: S-505
Uses: G-64

Given the owner has `/p/main/work` open and the row `C-1` shows `Move to front: C-1.test`
When the test holds the page's reads of the board (Playwright `page.route`), `ann` claims `C-1.test` through the board's interface, the owner presses that button, and the test then lets the reads through
Then the page shows the alert `C-1.test is no longer waiting to be taken.`
And within 15 seconds the row `C-1` shows Tests "In progress"

## E-570  Before any spec
Checks: S-505
Uses: G-64

Given a fresh board
When the owner opens `/p/main/work`
Then the page shows "No spec has been published yet." and no table

## E-571  The item's own words
Checks: S-506
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/work` and presses the link `C-1`
Then the address is `/p/main/item/C-1` and the `h1` is `C-1 · Place an order`
And the breadcrumb ends `Work / C-1` and the line "Tests: Ready · Build: Blocked · Module: orders" is shown
And under "What the spec says" are `Serves: J-1`, `Uses: EN-1, L-1, R-1, I-1`, the titles of `E-1` and `E-2`, and `Used by: C-2, S-1, E-1, E-2`
And after pressing the link `S-1` the `h1` is `S-1 · Order page`

## E-572  The latest report on request
Checks: S-506
Uses: G-64

Given `ann` handed in `C-1.test` with commit `a1b2c3d` followed by 33 zeros and the runner recorded a fail with the report `test_e1 expects fee 5`
When the owner opens `/p/main/item/C-1`
Then under "Attempts and results" `C-1.test` shows "Ready", "Attempt 1 of 3" and "Commit a1b2c3d", and no "Held by"
And the page does not show `test_e1 expects fee 5`
And after pressing "Show the latest report" it shows `test_e1 expects fee 5` and the button reads "Hide the latest report"

## E-573  Who holds a target
Checks: S-506
Uses: G-64

Given `oz` holds `C-2.test`
When the owner opens `/p/main/item/C-2`
Then under "Attempts and results" `C-2.test` shows "In progress", "Attempt 0 of 3" and "Held by oz (Codex)"

## E-574  What an item waits for and what waits for it
Checks: S-506
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/item/C-1`, then `/p/main/item/C-2`
Then for `C-1` "Depends on" says "Nothing." and "Waiting on it" lists `C-2.build` and `S-1.build`, each "Blocked"
And for `C-2` "Depends on" lists `C-1.build` "Blocked" and "Waiting on it" says "Nothing."

## E-575  The history of an item
Checks: S-506
Uses: G-64

Given the shop spec was published at 10:00, `ann` claimed `C-1.test` at 10:05 and handed it in at 10:20, and the runner recorded a pass at 10:30
When the owner opens `/p/main/item/C-1`
Then the "History" table has 5 rows
And the first row is "Dec 3, 2026, 10:30 UTC", `C-1.build`, "Ready to take", "Blocked", "Ready", "–"
And a row is "Dec 3, 2026, 10:05 UTC", `C-1.test`, "Claimed", "Ready", "In progress", "ann (Claude)"
And the last row is "Dec 3, 2026, 10:00 UTC", `C-1.test`, "Ready to take", "Blocked", "Ready", "–"

## E-576  What agents said about an item
Checks: S-506
Uses: G-64

Given `oz` holds `C-2.test` and gave feedback about `spec` on `C-2.test` with the text `The spec does not say what happens after the hour.`
When the owner opens `/p/main/item/C-2`, then `/p/main/item/C-1`
Then under "Agents said" the first shows "oz (Codex), about Spec:" and the text
And the second shows "No feedback on this item."

## E-577  An item that is not in the spec
Checks: S-506
Uses: G-64

Given the shop spec is published
When the owner opens `/p/main/item/C-9`
Then the page shows `There is no item C-9 in the published spec.` and a link "Work"
