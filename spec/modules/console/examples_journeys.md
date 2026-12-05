# console: examples for journey tests on the work pages

## E-1190  A journey test among the rows of Work
Checks: S-505
Uses: G-64, G-49

Given `main` has the shop spec published with the shop flow in `J-1`
When the owner opens `/p/main/work`
Then the first row is `J-1` with the title "Shopper places an order", module "product", Tests "Ready" and Build "–"
And there is no row `J-2`, and the rows `C-1`, `C-2` and `S-1` follow

## E-1191  Only the journey tests
Checks: S-505
Uses: G-64, G-49

Given `main` has the shop spec published with the shop flow in `J-1`
When the owner opens `/p/main/work` and chooses "Journey tests" in "Kind"
Then the only row is `J-1` and the address holds `kind=journeys`
And after choosing "Contracts and screens" the rows are `C-1`, `C-2` and `S-1`

## E-1192  A journey whose test is not written yet
Checks: S-506
Uses: G-64, G-49

Given `main` has the shop spec published with the shop flow in `J-1`
When the owner opens `/p/main/item/J-1`
Then the `h1` is `J-1 · Shopper places an order` and the page shows "Journey test: Ready · Journey test not written"
And under "Runs end to end" it shows "No run yet."

## E-1193  The runs of a journey test
Checks: S-506
Uses: G-64, G-49

Given `ann` verified `J-1.test`, and the runner posted a run of `J-1` that failed at 10:00 on commit `bad0000` followed by 33 zeros with the report `step 2: no button Place order`, and one that passed at 11:00 on commit `c0ffee0` followed by 33 zeros
When the owner opens `/p/main/item/J-1`
Then the page shows "Journey test: Verified · Works end to end"
And under "Runs end to end" the first run shows "Passed", "Commit c0ffee0" and "Dec 3, 2026, 11:00 UTC", the second "Failed", "Commit bad0000" and "Dec 3, 2026, 10:00 UTC"
And the page does not show `step 2: no button Place order` until "Details" of the second run is pressed

## E-1194  A journey that fails end to end
Checks: S-506
Uses: G-64, G-49

Given `ann` verified `J-1.test` and the runner posted a run of `J-1` that failed at 10:00
When the owner opens `/p/main/item/J-1`
Then the page shows "Journey test: Verified · Fails end to end since Dec 3, 2026, 10:00 UTC"

## E-1195  Many runs come page by page
Checks: S-506
Uses: G-64, G-49

Given `ann` verified `J-1.test` and the runner posted 12 runs of `J-1`
When the owner opens `/p/main/item/J-1`
Then "Runs end to end" lists 10 runs and shows "Page 1 of 2"
And after "Next page" it lists 2 runs and shows "Page 2 of 2"

## E-1196  Journey results in the activity
Checks: S-510
Uses: G-63, G-49

Given `ann` verified `J-1.test` and the runner posted a run of `J-1` that failed at 10:00 and one that passed at 11:00
When the owner opens `/p/main/activity`
Then the first row shows "Dec 3, 2026, 11:00 UTC" and "Works end to end", and a later row "Dec 3, 2026, 10:00 UTC" and "Fails end to end"
And no row shows `journey_passed` or `journey_failed`

## E-1197  Work sent back because it was not on the latest work
Checks: S-510
Uses: G-63

Given `oz` verified `C-1.test` and `C-1.build`, then `ann` handed in `C-2.test` at 10:00 on a commit without `C-1.build`'s pass, and the runner answered with `stale` at 10:05
When the owner opens `/p/main/activity`, then `/p/main/item/C-2`
Then the first row of the activity shows "Dec 3, 2026, 10:05 UTC", "Sent back: not on the latest work" and the link `C-2.test`
And the item's "History" has the row "Dec 3, 2026, 10:05 UTC", `C-2.test`, "Sent back: not on the latest work", "With the judge", "In progress", "ann (Claude)"
