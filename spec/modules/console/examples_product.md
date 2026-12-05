# console: examples for the Product tab

## G-65  The shop spec with pictures
Uses: G-40, G-41, G-48

The cast of G-40 and G-41 is used, with the first project `main` and the
project `cafe`. "The owner opens P" means: a browser connected with the owner
token loads the address P of a running board. Times are the board clock's.

"The shop spec with pictures" is the shop spec with these additions:

- `J-1` holds this flow table:

```
| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | shopper | Opens the draft order | S-1 | 2 |
| 2 | shopper | Presses "Place order" | C-1 | 3 |
| 3 | shop | Fixes the delivery fee | R-1 | - |
```

- `EN-1` also uses the new entity `EN-2  Shopper`, and each has a table with
  the column `Field`: rows `number`, `lines`, `speed`, `state` for `EN-1` and
  `name`, `member` for `EN-2`.
- Decision `D-1  Fees come from one table` has `Status: assumed` and the
  paragraphs "Chosen: one delivery fee table for every order." and "Because:
  the owner changes fees often."; decision
  `D-2  Orders can be cancelled for one hour` has `Status: confirmed`.

It has 19 items. "The refund draft" is the shop spec with pictures where the
body of `C-2` gains a sentence and a contract `C-4  Refund an order`, serving
`J-2`, and an example `E-5` checking it are added.

## E-980  The sections of the Product tab
Checks: S-514
Uses: G-65

Given a board where `main` has the shop spec with pictures published
When the owner opens `/p/main/product`
Then the navigation "Product" has the links "Map", "Flows", "Screens", "Data", "Lifecycles", "Changes", "Decisions" and "Glossary" in that order, and "Map" has `aria-current="page"`
And after pressing "Glossary" the address is `/p/main/product/glossary` and "Glossary" has `aria-current="page"`
And the list "Stages" holds only "Building · now"

## E-981  The stages of a project that started from an idea
Checks: S-514
Uses: G-65

Given the owner made `cafe` with `origin` `idea` on 2026-12-01 at 10:00, and its overseer moved it to `shape` on 2026-12-02 at 10:00 and to `detail` on 2026-12-03 at 10:00
When the owner opens `/p/cafe/product`
Then the list "Stages" reads "Discover · ended Dec 2, 2026", "Shape · ended Dec 3, 2026", "Detail · now" and "Building", in that order
And only "Detail · now" has `aria-current="step"`

## E-982  Nothing to draw yet
Checks: S-514
Uses: G-65

Given `cafe` was made with `origin` `idea` and has no published spec and no draft
When the owner opens `/p/cafe/product`
Then the page shows "Discover · now" and "Nothing to draw yet. The overseer's first draft will appear here."
And there is no region "Draft"

## E-983  A first draft is drawn before anything is published
Checks: S-514
Uses: G-65

Given `cafe` is in `detail` with no published spec, and at 2026-12-04 10:00 its overseer saved the shop spec with pictures as a draft with the note `First journeys`
When the owner opens `/p/cafe/product`
Then the region "Draft" says "A draft was saved on Dec 4, 2026, 10:00 UTC: 19 added, 0 changed, 0 removed." and "First journeys"
And the region has no switch "Show the draft", and the page shows "You are looking at the draft. It is not published."
And after pressing "Show as text" under the map, the row for `J-1` and `C-1` shows "New in the draft"

## E-984  Showing and hiding a draft
Checks: S-514
Uses: G-65

Given `main` has the shop spec with pictures published as `r1` and its overseer saved the refund draft
When the owner opens `/p/main/product`, presses "Show as text" and turns on "Show the draft"
Then the address ends with `draft=1` and the page shows "You are looking at the draft. It is not published."
And the table has a row for `J-2` and `C-4` showing "New in the draft", and the row for `J-2` and `C-2` shows "Changed in the draft"
And after turning "Show the draft" off the table has no row for `C-4`

## E-985  Publishing the draft from the page
Checks: S-514
Uses: G-65

Given `cafe` is in `detail` with no published spec, and at 2026-12-04 10:00 its overseer saved the shop spec with pictures as a draft
When the owner opens `/p/cafe/product` at 10:30 and presses "Publish the draft" without changing the field "Revision"
Then the field "Revision" held `20261204-1000` and the page announces "Published 20261204-1000."
And the region "Draft" is gone, and the list "Stages" reads "Detail · ended Dec 4, 2026" and "Building · now"
And `GET /api/draft?project=cafe` answers `{"draft": null}` and the newest record of `GET /api/changes?project=cafe` has revision `20261204-1000`

## E-986  Publishing too early is refused
Checks: S-514
Uses: G-65

Given `cafe` is in `shape` and its overseer saved the shop spec with pictures as a draft
When the owner opens `/p/cafe/product` and presses "Publish the draft"
Then the region "Draft" says "Move the project to Detail before publishing."
And `GET /api/draft?project=cafe` still answers the draft, and `GET /api/changes?project=cafe` holds no record

## E-987  A new draft appears without a reload
Checks: S-514
Uses: G-65

Given the owner has `/p/main/product` open, `main` has the shop spec with pictures published and no draft
When the overseer of `main` saves the refund draft
Then within 15 seconds the region "Draft" says "2 added, 1 changed, 0 removed." as part of its first line

## E-988  How the journeys reach the code
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published, `ann` verified `C-1.test` and `C-1.build`, and `oz` holds `C-2.test`
When the owner opens `/p/main/product` and presses "Show as text"
Then the table rows are, in order: `J-1`, `C-1`, `orders`, "Verified", "Verified"; `J-1`, `S-1`, `orders`, "Ready", "Blocked"; `J-2`, `C-2`, `orders`, "In progress", "Blocked"; `J-2`, `S-1`, `orders`, "Ready", "Blocked"
And no row names `J-3` or `C-3`
And after pressing "Show as picture" the box of `J-1` reads "2/4", the box of `C-1` "Verified", of `C-2` "In progress" and of `S-1` "Not started"

## E-989  Selecting a journey and then an item
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and `ann` verified `C-1.test` and `C-1.build`
When the owner opens `/p/main/product?select=J-1`
Then the panel shows `J-1`, "Shopper places an order", "2 of 4 targets verified", `C-1` and `S-1` under "orders", and a link "See its flow" to `/p/main/product/flows?journey=J-1`
And after pressing `C-1` in the panel the address holds `select=C-1` and the panel shows "Tests: Verified", "Build: Verified", "Serves" with `J-1`, and a link "Open the item" to `/p/main/item/C-1`

## E-990  The screens of the spec
Checks: S-516
Uses: G-65

Given `main` has the shop spec with pictures published
When the owner opens `/p/main/product/screens`
Then there is one entry, headed "Order page", with `S-1`, `Serves: J-1, J-2` and `Uses: C-1`
And pressing `J-2` there opens `/p/main/product/map?select=J-2`

## E-996  Moving and zooming the map
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and a browser window 1280 by 800 CSS pixels
When the owner opens `/p/main/product`
Then the bounding box of the map's diagram lies inside the bounding box of its canvas
And after pressing "Zoom in" the diagram's bounding box is wider than before, and after pressing "Zoom out" it is narrower than after "Zoom in"
And after pressing "Fit" the diagram's bounding box lies inside the canvas's again
And after focusing the canvas and pressing the right arrow key the diagram's bounding box has moved sideways
And after pressing "Full screen" the canvas is 1280 by 800 and the button reads "Close"; after pressing "Close" the canvas is smaller again and the button reads "Full screen"

## E-991  A journey's flow
Checks: S-516
Uses: G-65

Given `main` has the shop spec with pictures published
When the owner opens `/p/main/product/flows`
Then there is one journey button, `J-1 Shopper places an order`, with `aria-pressed="true"`, and the line `Journeys without a flow: J-2`
And under the heading `J-1 · Shopper places an order` the diagram has the lanes "shopper" and "shop" and boxes reading "Opens the draft order", `Presses "Place order"` and "Fixes the delivery fee"
And after pressing "Show as text" the table rows are `1`, "shopper", "Opens the draft order", `S-1`, `2`; then `2`, "shopper", `Presses "Place order"`, `C-1`, `3`; then `3`, "shop", "Fixes the delivery fee", `R-1`, `-`

## E-992  From a flow to its items and its spec text
Checks: S-516
Uses: G-65

Given `main` has the shop spec with pictures published
When the owner opens `/p/main/product/flows?journey=J-1` and opens the disclosure "The spec text this is drawn from"
Then it shows the line `## J-1  Shopper places an order` and the line `| 2 | shopper | Presses "Place order" | C-1 | 3 |`
And after pressing "Show as text", pressing `C-1` in the table opens `/p/main/item/C-1`

## E-993  A spec without flows
Checks: S-516
Uses: G-65

Given `main` has the shop spec published
When the owner opens `/p/main/product/flows`
Then the section says "No journey has a flow yet. The overseer writes one into each journey as it details it."

## E-994  A lifecycle drawn without its refusals
Checks: S-516
Uses: G-65

Given `main` has the shop spec published
When the owner opens `/p/main/product/lifecycles` and presses "Show as text"
Then under the heading `L-1 · Order lifecycle` the table rows are `draft`, `place`, `-`, `placed` and then `placed`, `cancel`, "within one hour of placing", `cancelled`
And the page shows neither `TOO_LATE` nor "From any state"

## E-995  The data and how it connects
Checks: S-517
Uses: G-65

Given `main` has the shop spec with pictures published
When the owner opens `/p/main/product/data` and presses "Show as text"
Then under the heading "What the product keeps" the table rows are "Order", "number, lines, speed, state", "Shopper"; then "Shopper", "name, member", "Order"
And after pressing "Shopper" in the table the address holds `entity=EN-2` and the panel shows `EN-2`, "Shopper", "name", "member" and "Connected to:" with a button "Order"
And after pressing "Order" there the address holds `entity=EN-1` and the panel shows "number"

## E-997  What each revision changed
Checks: S-517
Uses: G-65

Given `main` had the shop spec published as `r1` at 2026-12-04 10:00, then at 11:00 as `r2` with the body of `C-2` changed and `C-3` removed
When the owner opens `/p/main/product/changes`
Then the first entry shows "Revision r2", "Dec 4, 2026, 11:00 UTC", "0 added, 1 changed, 1 removed", `Changed: C-2` and `Removed: C-3`, and has no line "Added:"
And `C-2` links to `/p/main/item/C-2` while `C-3` is not a link
And the second entry shows "Revision r1" and "16 added, 0 changed, 0 removed"

## E-998  Decisions filtered by status
Checks: S-517
Uses: G-65

Given `main` has the shop spec with pictures published
When the owner opens `/p/main/product/decisions`
Then the buttons read "All (2)", "Assumed (1)" and "Confirmed (1)"
And after pressing "Assumed (1)" the address holds `status=assumed` and the only entry shows `D-1`, "Assumed", "Fees come from one table" and "Chosen: one delivery fee table for every order."

## E-999  Searching the glossary
Checks: S-517
Uses: G-65

Given `main` has the shop spec published
When the owner opens `/p/main/product/glossary` and types `BASKET` into "Search the glossary"
Then the one entry shown is "Order" with `G-1` and "A basket the shopper has asked the shop to deliver."
And after typing `zebra` in its place the section says "No term matches."

## E-1040  Every journey with its status and a button to move it
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and no draft
When the owner opens `/p/main/product`
Then the list "Journeys" holds `J-1` "Shopper places an order", `J-2` "Shopper cancels an order" and `J-3` "Shopper earns loyalty points", in that order
And `J-1` and `J-2` read "In scope" and `J-3` reads "Later"
And the buttons are named `Move to later: J-1 Shopper places an order`, `Move to later: J-2 Shopper cancels an order` and `Move to in: J-3 Shopper earns loyalty points`

## E-1041  Moving a journey to later makes a draft
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and no draft
When the owner opens `/p/main/product` and presses `Move to later: J-2 Shopper cancels an order`
Then the page announces "Added to the draft. Publish it under Draft." and the address holds `draft=1`
And the region "Draft" says "0 added, 1 changed, 0 removed." as part of its first line, and shows the note `Move J-2 to later`
And in the list "Journeys" `J-2` reads "Later" and "Changed in the draft", with the button `Move to in: J-2 Shopper cancels an order`
And `GET /api/spec?project=main` still gives `J-2` the status `in`

## E-1042  Moving a journey adds to the draft already there
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published, and its overseer saved the refund draft with the note `Refunds`
When the owner opens `/p/main/product` and presses `Move to later: J-2 Shopper cancels an order`
Then the region "Draft" says "2 added, 2 changed, 0 removed." as part of its first line
And it shows the note as two lines, `Refunds` and then `Move J-2 to later`

## E-1043  Moving a journey in a project with nothing published
Checks: S-515
Uses: G-65

Given `cafe` is in `detail` with no published spec, and its overseer saved the shop spec with pictures as a draft
When the owner opens `/p/cafe/product` and presses `Move to later: J-2 Shopper cancels an order`
Then the page announces "Added to the draft. Publish it under Draft."
And the region "Draft" says "19 added, 0 changed, 0 removed." as part of its first line and has no switch "Show the draft"
And in the list "Journeys" `J-2` reads "Later" and "New in the draft"

## E-1044  A move the spec cannot take is refused
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and no draft, so `C-3`, which serves only `J-3`, is checked by no example
When the owner opens `/p/main/product` and presses `Move to in: J-3 Shopper earns loyalty points`
Then the page shows the alert "The board refused that. Nothing was changed."
And there is no region "Draft", and `J-3` still reads "Later"

## E-1210  Each journey's test in words
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and no target verified
When the owner opens `/p/main/product`
Then in the list "Journeys" `J-1` shows "Journey test not written", and `J-2` and `J-3` show "No flow"

## E-1211  A written journey test that has not run
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published and `ann` verified `J-1.test`
When the owner opens `/p/main/product`
Then in the list "Journeys" `J-1` shows "Not run yet"

## E-1212  A journey that works end to end
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published, `ann` verified `J-1.test`, and the runner posted a run of `J-1` with result `pass` on 2026-12-04 at 09:55
When the owner opens `/p/main/product`
Then in the list "Journeys" `J-1` shows "Works end to end"

## E-1213  A journey that fails end to end
Checks: S-515
Uses: G-65

Given `main` has the shop spec with pictures published, `ann` verified `J-1.test`, and the runner posted a run of `J-1` with result `fail` on 2026-12-04 at 09:50
When the owner opens `/p/main/product`
Then in the list "Journeys" `J-1` shows "Fails end to end since Dec 4, 2026, 09:50 UTC"

## E-1214  A flow names its journey's test and links to its runs
Checks: S-516
Uses: G-65

Given `main` has the shop spec with pictures published and no target verified
When the owner opens `/p/main/product/flows`
Then under the heading `J-1 · Shopper places an order` stand the words "Journey test not written" and a link "See its runs" to `/p/main/item/J-1`

## E-1215  A flow whose journey works end to end
Checks: S-516
Uses: G-65

Given `main` has the shop spec with pictures published, `ann` verified `J-1.test`, and the runner posted a run of `J-1` with result `pass` on 2026-12-04 at 09:55
When the owner opens `/p/main/product/flows?journey=J-1`
Then under the heading `J-1 · Shopper places an order` stand the words "Works end to end"
