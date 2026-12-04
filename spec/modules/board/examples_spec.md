# board: examples for reading the spec, drafts, changes and stages

## G-53  The changed shop spec
Uses: G-40, G-41

The cast of G-40 and G-41 is used. The
board's clock is a fake clock; a time without a date is on 2026-12-03, in UTC.
"The idea project `cafe`" is the project `cafe` made by the owner with `origin`
`idea`. "The changed shop spec" is the shop spec with one word changed in the
body of `C-2`, without `S-1` and `E-4`, and with a contract `C-4` that serves
`J-1` and an example `E-5` that checks it.

## E-770  A project still being discovered refuses a publish
Checks: C-201
Uses: G-53

Given the idea project `cafe`
When `cafe`'s author publishes the shop spec as `r1`
Then the answer is 409 `NOT_READY_TO_BUILD`
And `cafe`'s status has `revision` null and `/api/changes?project=cafe` has `total` 0

## E-771  The first publish in Detail starts the building
Checks: C-201
Uses: G-53

Given the idea project `cafe`, moved to `shape` at 10:00 and to `detail` at 11:00
When `cafe`'s author publishes the shop spec as `r1` at 12:00
Then the answer is 200 with six targets in `created`
And `cafe` has `stage` `building`, and the last two entries of its `stages` are `detail` with `ended_at` `2026-12-03T12:00:00Z` and `building` with `started_at` `2026-12-03T12:00:00Z` and `ended_at` null
And `cafe`'s status's `recent` holds an entry of kind `staged`

## E-772  Every accepted publish is recorded
Checks: C-237
Uses: G-53

Given a fresh board where the author published the shop spec as `r1` at 10:00
When the author publishes the changed shop spec as `r2` at 11:00, then a spec with a dangling link as `r3`, and a worker token reads `/api/changes`
Then the answer lists two records, the last accepted first
And the first is `{"revision": "r2", "at": "2026-12-03T11:00:00Z", "by": "author", "added": ["C-4", "E-5"], "changed": ["C-2"], "removed": ["S-1", "E-4"]}`
And the second has `revision` `r1`, `changed` and `removed` empty, and all 16 items of the shop spec in `added`, in natural order

## E-773  Reading the records page by page
Checks: C-237
Uses: G-53

Given the shop spec was published as `r1`, `r2` and `r3`, in that order
When the owner reads `/api/changes?size=2&page=2`, then `/api/changes?page=0`
Then the first answer holds only the record of `r1`, with `page` 2, `pages` 2 and `total` 3
And the second answer is 400 `BAD_REQUEST`

## E-775  The published spec as items
Checks: C-235
Uses: G-53

Given a board with the shop spec published as `r1`
When a worker token reads `/api/spec`
Then the answer has `revision` `r1` and 16 items in natural order, the first `J-1`
And the item `C-2` has `kind` `contract`, `module` `orders`, `links` holding `J-2`, `C-1` and `L-1`, and no `change`
And the `table` of `L-1` is a list of objects with the keys `From`, `Event`, `Condition`, `To` and `Effect`, whose last row has `To` `refuse TOO_LATE`
And `L-1` has `initial` `draft`, and the `table`, `flow` and `initial` of `G-1` are null

## E-776  A journey's flow
Checks: C-235
Uses: G-53

Given the shop spec where `J-1` holds a flow table with the rows `a | owner | places an order | C-1 | b` and `b | owner | sees the order | S-1 | -`, published as `r1`
When the owner reads `/api/spec`
Then the `flow` of `J-1` is `[{"step": "a", "actor": "owner", "does": "places an order", "item": "C-1", "next": ["b"]}, {"step": "b", "actor": "owner", "does": "sees the order", "item": "S-1", "next": []}]`
And the `flow` of `J-2` is null

## E-777  Nothing to read
Checks: C-235
Uses: G-53

Given the project `cafe` with no spec and no draft
When the owner reads `/api/spec?project=cafe`, `/api/spec?project=cafe&draft=true` and `/api/spec?draft=yes`
Then the answers are 404 `NO_SPEC`, 404 `NO_DRAFT` and 400 `BAD_REQUEST`

## E-778  A draft read against the published spec
Checks: C-235
Uses: G-53

Given a board with the shop spec published as `r1`, and the changed shop spec saved as the draft
When the owner reads `/api/spec?draft=true`
Then the answer has `revision` `r1` and 18 items in natural order
And `C-2` has `change` `changed`; `C-4` and `E-5` have `added`; `S-1` and `E-4` have `removed`; `C-1` has `same`

## E-780  Saving a draft publishes nothing
Checks: C-236
Uses: G-53

Given a board with the shop spec published as `r1`
When the author saves the shop spec with one word changed in the body of `C-2` as a draft with `note` `Gift fee`
Then the answer is 201 with `note` `Gift fee`, `by` `author`, `added` and `removed` empty and `changed` `["C-2"]`
And `/api/draft` answers the same draft, the status's `revision` is still `r1` and `C-2.test` is still `ready`
And the status's `recent` starts with an entry of kind `draft_saved`

## E-781  A draft with findings is refused
Checks: C-236
Uses: G-53

Given a board with the shop spec published as `r1`
When the author saves as a draft the shop spec with `EN-9` added to the `Uses` of `C-1`, and a worker token saves the shop spec as a draft
Then the first answer is 422 `SPEC_INVALID` with a `DANGLING_LINK` finding and the second 403 `FORBIDDEN`
And `/api/draft` answers `{"draft": null}`

## E-782  The owner publishes the draft
Checks: C-236
Uses: G-53

Given a board with the shop spec published as `r1` and the changed shop spec saved as the draft by the overseer
When the owner publishes the draft as `r2`, and then again as `r3`
Then the first answer is the answer of a publish, with `revision` `r2` and `removed` `S-1.test`, `S-1.build`
And `/api/draft` answers `{"draft": null}` and the first record of `/api/changes` has `revision` `r2` and `by` `owner`
And the second answer is 404 `NO_DRAFT`

## E-783  A draft can be saved before building, but not published
Checks: C-236
Uses: G-53

Given the idea project `cafe`
When `cafe`'s overseer saves the shop spec as a draft, and the owner publishes `cafe`'s draft as `r1`
Then the first answer is 201 with every item of the shop spec in `added`
And the second is 409 `NOT_READY_TO_BUILD`, and `cafe` still has the draft

## E-784  Throwing a draft away
Checks: C-236
Uses: G-53

Given a board with the shop spec published as `r1` and a draft saved
When a worker token deletes the draft, the overseer deletes it, and the overseer deletes it again
Then the answers are 403 `FORBIDDEN`, 200 `{"draft": null}` and 200 `{"draft": null}`
And `/api/draft` answers `{"draft": null}`

## E-785  A publish request leaves the draft alone
Checks: C-236
Uses: G-53

Given a board with the shop spec published as `r1` and the changed shop spec saved as the draft
When the author publishes the shop spec as `r2`
Then `/api/draft` still answers the draft, with `changed` `["C-2"]`

## E-787  Moving a project through its stages
Checks: C-238
Uses: G-53

Given the idea project `cafe`, made at 09:00
When `cafe`'s overseer moves it to `shape` at 10:00, and the owner moves it to `detail` at 11:00 and to `building` at 12:00
Then each answer is 200 and `cafe` ends with `stage` `building`
And its `stages` are `discover` from 09:00 to 10:00, `shape` from 10:00 to 11:00, `detail` from 11:00 to 12:00, and `building` from 12:00 with `ended_at` null
And `cafe`'s status's `recent` starts with an entry of kind `staged`

## E-788  Moves that are refused
Checks: C-238
Uses: G-53

Given the idea project `cafe`, in `discover`, and `main` in `building`
When the owner moves `cafe` to `detail`; to `discover`; moves `main` to `shape`; moves `tea` to `shape`; `main`'s overseer moves `cafe` to `shape`; and `cafe`'s worker token moves `cafe` to `shape`
Then the answers are 409 `BAD_STAGE`, 400 `BAD_REQUEST`, 409 `BAD_STAGE`, 404 `UNKNOWN_PROJECT`, 403 `FORBIDDEN` and 403 `FORBIDDEN`
And `cafe` is still in `discover`
