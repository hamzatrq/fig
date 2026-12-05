# console: examples for the Product tab's journeys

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
