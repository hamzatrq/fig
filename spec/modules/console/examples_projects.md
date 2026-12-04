# console: examples for one project and for making one

## E-530  The project header and the summary
Checks: S-503
Uses: G-62

Given the morning's work
When the owner opens `/p/main`
Then the breadcrumb reads "Projects / main", the `h1` is "main", and the header shows "No repository · main · revision r1", "Building" and the buttons "Pause" and "Step back"
And the navigation "Project" holds "Overview", "Product", "Work", "Blockers", "Analytics", "Agent feedback", "Reports", "Activity" and "Settings" in that order, with "Overview" having `aria-current="page"`
And the summary heading is "On pace to finish about Dec 8, 2026."
And the page shows "4 of 6 targets verified", "4 targets verified this week (+4 on the week before)", "1.0 h to verify a target" and "0 cards wait for you"

## E-531  The chart of verified targets
Checks: S-503
Uses: G-62

Given the morning's work
When the owner opens `/p/main`
Then the chart's heading reads "4 of 6 targets verified, the rest expected about Dec 8, 2026", its legend names "Verified" and "All targets", and the page shows "Expected between Dec 7, 2026 and Dec 9, 2026 at this week's pace."
And after pressing "Show as table" a table with the columns "Day", "Verified" and "All targets" has 14 rows, the last one "Dec 4, 2026", "4", "6", and the button reads "Show as chart"

## E-532  Who works now and the latest results
Checks: S-503
Uses: G-62

Given the morning's work, then `oz` claimed `C-2.build` at 09:45
When the owner opens `/p/main`
Then under "Working now" the page shows a link `C-2.build` to `/p/main/item/C-2`, "In progress" and "oz (Codex)"
And under "Latest results" it shows four rows "Pass", the first with `S-1.test`
And under "Blocking the most" it shows "Nothing holds other work back."

## E-533  What blocks the most on a fresh spec
Checks: S-503
Uses: G-62

Given the shop spec published in `main` at 08:00 and nothing else
When the owner opens `/p/main`
Then the summary heading is "Too little was verified this week to tell when the rest will be done." and the page shows "– to verify a target"
And under "Blocking the most" it shows, in order, `C-1.test` "Ready" "Holds back 3 targets", `C-1.build` "Blocked" "Holds back 2 targets" and `C-2.test` "Ready" "Holds back 1 target", and a link "All blockers" to `/p/main/blockers`
And it shows "Nobody is working." and "No results yet."

## E-534  Before any spec
Checks: S-503
Uses: G-62

Given a fresh board
When the owner opens `/p/main`
Then the summary heading is "No spec has been published yet." and the header shows "No repository · main · nothing published"
And under "Stages" it shows "Building: since Dec 4, 2026"

## E-535  Pausing and resuming
Checks: S-503
Uses: G-62

Given the morning's work
When the owner opens `/p/main` and presses "Pause"
Then the page shows the status "Paused. No new work is handed out.", the header shows "Paused" and a button "Resume", the summary heading is "Paused with 4 of 6 targets verified.", and the board has `main` with `paused` true
And after pressing "Resume" the page shows the status "Resumed.", the header shows "Pause", and the board has `paused` false

## E-536  Asking for a step-back review
Checks: S-503
Uses: G-62

Given the morning's work
When the owner opens `/p/main` and presses "Step back"
Then the page shows the status "A step-back review has started. Its proposals will appear under Agent feedback, Step-back reviews." and the board has one review of `main` with trigger `owner`, state `open`
And after pressing "Step back" again the page shows the alert "A step-back review is already under way." and the board still has one review

## E-537  Stages of a project from an idea and one with code
Checks: S-503
Uses: G-62

Given a project `tutor` made at 08:00 with `origin` `idea` and a project `shop` made with `origin` `code`
When the owner opens `/p/tutor`
Then the header shows "Discover", the navigation "Project" starts with "Overview" and has no "Adoption", and under "Stages" the page shows "Discover: since Dec 4, 2026"
And on `/p/shop` the header shows "Adopting" and the navigation "Project" starts with "Adoption"

## E-538  The overview fits and is accessible
Checks: S-503
Uses: G-62

Given the morning's work
When the owner opens `/p/main`
Then it is checked as every page, and at 390 pixels the chart sits inside the page's width
And with the keyboard alone, Enter on "Show as table" shows the table and Enter on "Show as chart" brings the chart back

## E-540  Switches for workers and the overseer
Checks: S-511
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/p/cafe/settings` and presses "Start sessions when there is work" and then "Overseer may answer for me"
Then the page shows the status "Saved." and the board has `cafe` with `launch` true and `delegate` true
And after a reload both switches have `aria-checked="true"`

## E-541  Changing the repository
Checks: S-511
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/p/cafe/settings`, types `https://github.com/acme/cafe2` into "Repository" and `dev` into "Branch" and presses "Save"
Then the board has `cafe` with that `repo` and `branch` `dev`, and the header reads "https://github.com/acme/cafe2 · dev · nothing published"
And after typing `git@github.com:acme/cafe.git` into "Repository" and pressing "Save" the page shows the alert "Check the fields." and the board's `repo` is unchanged
And after emptying "Repository" and pressing "Save" the board has `repo` null

## E-542  A new token, shown once
Checks: S-511
Uses: G-62

Given a board with the project `cafe` whose worker token is T1
When the owner opens `/p/cafe/settings`, presses "New worker token" and then "Cancel"
Then T1 still works
And after pressing "New worker token" the dialog "Make a new worker token?" says "The old one stops working at once."; after "Make a new token" the page shows "Worker token" with a token starting `fig_` and "Shown once. Copy it now."
And T1 is refused by the board with 401, and after pressing "Done" the new token is shown nowhere

## E-543  Sessions running for the project
Checks: S-511
Uses: G-62

Given the launcher started session 1 of `cafe` for `anthropic`
When the owner opens `/p/cafe/settings`
Then under "Workers" the page shows "claude-1 (Claude), ends Dec 4, 2026, 13:00 UTC"
And `/p/main/settings` shows "No sessions running."

## E-544  Moving through the stages
Checks: S-511
Uses: G-62

Given a project `tutor` made with `origin` `idea`, a project `shop` made with `origin` `code`, and `main`
When the owner opens `/p/tutor/settings` and presses "Move to Shape"
Then the board has `tutor` in `shape` and the page shows "Stage: Shape" and a button "Move to Detail"
And after pressing "Move to Detail" the page shows "Stage: Detail", "Move to Building" and "Publishing the spec also moves it to Building."
And `/p/shop/settings` shows "Stage: Adopting" and "Adoption ends on the Adoption tab." and `/p/main/settings` shows "Stage: Building", neither with a button starting "Move to"

## E-545  The project settings fit and are accessible
Checks: S-511
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/p/cafe/settings` and presses "New author token"
Then the open dialog passes axe-core with the tags of every page, holds the focus, and Escape closes it and gives focus back to "New author token"
And the page is checked as every page

## E-548  Starting from an idea
Checks: S-512
Uses: G-62

Given a fresh board
When the owner opens `/new`
Then the `h1` is "New project", the page asks "What are you starting from?" and shows the buttons "An idea" and "A product that already exists"
And after pressing "An idea" the `h1` is "Start from an idea", "Branch" holds `main`, and "What happens next" lists "Discover", "Shape", "Detail" and "Building"
And after typing `tutor` into "Project ID" and `Tutor` into "Name" and pressing "Create the project", the `h1` is "Tutor is ready" and the page shows "Stage: Discover", "Author token", "Worker token" and "Overseer token" each with a token starting `fig_`, and "Shown once. Copy it now."
And the page shows `fig init --url <origin> --token <the worker token shown>`, with `<origin>` the page's origin, such as `http://127.0.0.1:8000`, without a trailing slash
And the board has `tutor` with `name` `Tutor`, `repo` null, `branch` `main`, `origin` `idea` and `stage` `discover`

## E-549  Bringing an existing product
Checks: S-512
Uses: G-62

Given a fresh board
When the owner opens `/new`, presses "A product that already exists", types `shop` into "Project ID" and presses "Create the project"
Then the `h1` is "Bring an existing product", the page marks the field "Repository" with "Give the repository of the code." and the board has no project `shop`
And after typing `https://github.com/acme/shop` into "Repository" and pressing "Create the project", the `h1` is "shop is ready" and the page shows "Stage: Adopting"
And the board has `shop` with `origin` `code` and `stage` `adopting`, and pressing "Open the project" loads `/p/shop`

## E-550  Project IDs that are refused
Checks: S-512
Uses: G-62

Given a board with the project `cafe`
When the owner opens `/new`, presses "An idea", types `cafe` into "Project ID" and presses "Create the project"
Then the page marks the field "Project ID" with "That project ID is taken."
And with `Cafe`, and then with `x`, the page marks the field "Project ID" with "Check the project ID." and the board still has two projects
And with `bar` and the repository `git@github.com:acme/bar.git` the page shows the alert "Check the fields."

## E-551  Tokens are shown once
Checks: S-512
Uses: G-62

Given a fresh board where the owner made `tutor` on `/new` and sees its tokens
When the owner presses "Open the project" and then loads `/new` again
Then the page shows the first step, "What are you starting from?", and no token starting `fig_`

## E-552  The new project page fits and is accessible
Checks: S-512
Uses: G-62

Given a fresh board
When the owner opens `/new` and presses "An idea"
Then it is checked as every page
And with the keyboard alone the fields "Project ID", "Name", "Repository" and "Branch" and the button "Create the project" are reached in that order
