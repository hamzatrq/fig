# specs: examples for flows and wording

## G-49  The shop flow
Uses: G-48

These examples use the shop spec. "The shop flow" is this flow table:

```
| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | shopper | Opens the draft order | S-1 | 2 |
| 2 | shopper | Presses "Place order" | C-1 | 3 |
| 3 | shop | Fixes the delivery fee | R-1 | - |
```

"Row 2" and so on are its rows in that order.

## E-134  A journey with a flow passes
Checks: C-101
Uses: G-49

Given the shop spec where the body of `J-1` gains the shop flow, with the `Item` of row 1 written `-` and the `Next` of row 3 left empty
When the author runs `fig spec lint --json`
Then the output has `ok` true and `items` 16

## E-135  A flow step naming an item that does not exist
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Item` of row 3 changed to `R-9`
When the author runs `fig spec lint --json`
Then there is one finding, `DANGLING_LINK` on `J-1`, and its message names `R-9`

## E-136  Only the Item column makes links
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Does` of row 3 changed to `Fixes the fee of EN-1`
When the author runs `fig spec lint --json`
Then there is one finding, `UNLINKED_MENTION` on `J-1`, and its message names `EN-1`

## E-137  A flow table with the wrong columns
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the column `Actor` renamed `Who` and the `Next` of row 3 changed to `9`
When the author runs `fig spec lint --json`
Then there is one `FLOW_FORM` finding on `J-1`
And there is no `FLOW_NEXT` finding

## E-138  Two flow tables in one journey
Checks: C-101
Uses: G-49

Given the shop spec where the body of `J-1` gains the shop flow twice, with a paragraph between them
When the author runs `fig spec lint --json`
Then there is one finding, `FLOW_FORM` on `J-1`

## E-139  Two steps with the same label
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Step` of row 3 changed to `2`
When the author runs `fig spec lint --json`
Then there is one finding, `FLOW_FORM` on `J-1`

## E-140  An Item that is not an ID of a known kind
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Item` of row 3 changed to `Q-1`
When the author runs `fig spec lint --json`
Then there is one finding, `FLOW_FORM` on `J-1`
And there is no `DANGLING_LINK` finding

## E-141  A next step that does not exist
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Next` of row 2 changed to `3, 4`
When the author runs `fig spec lint --json`
Then there is one finding, `FLOW_NEXT` on `J-1`, and its message names `4`

## E-142  A contract in the flow that does not serve the journey
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Item` of row 2 changed to `C-2`, which serves only `J-2`
When the author runs `fig spec lint --json`
Then there is one finding, `FLOW_NOT_SERVING` on `J-1`, its message names `C-2`, and its `line` is the heading line of `J-1`

## E-143  One finding per unknown step and per item that does not serve
Checks: C-101
Uses: G-49

Given the shop spec where `J-1` holds the shop flow with the `Next` of row 1 changed to `7` and of row 2 to `8`, and the `Item` of row 1 changed to `C-2` and of row 2 to `C-3`
When the author runs `fig spec lint --json`
Then there are two `FLOW_NEXT` findings on `J-1`, naming `7` and `8`
And there are two `FLOW_NOT_SERVING` findings on `J-1`, naming `C-2` and `C-3`

## E-144  A table starting with Step outside a journey is not a flow
Checks: C-101
Uses: G-49

Given the shop spec where the body of `C-1` gains a table with the columns `Step` and `Then` and one row `1`, `the fee is fixed`
When the author runs `fig spec lint --json`
Then the output has `ok` true

## E-145  Wording that points at another item is refused
Checks: C-101
Uses: G-49

Given the shop spec where the body of `C-2` gains the sentence `This replaces what C-1 and L-1 say about fees.`
When the author runs `fig spec lint --json`
Then there is one finding, `NOT_IN_PLACE` on `C-2`, and its message names `replaces` and `C-1`
And the exit code is 1

## E-146  Code is not wording
Checks: C-101
Uses: G-49

Given the shop spec where the body of `C-2` gains a fenced code block holding the line `This replaces C-1.`, and the sentence `This amends C-1.` written with `C-1` between backticks
When the author runs `fig spec lint --json`
Then the output has `ok` true

## E-147  The word and the ID must share a sentence that is not about the item itself
Checks: C-101
Uses: G-49

Given the shop spec where the body of `C-2` gains the sentences `A refund replaces the payment. Payments follow C-1.` and `C-2 overrides nothing.`, and then a list of two items, `- A refund amends the order` and `- C-1 fixes the fee`, with no full stops
When the author runs `fig spec lint --json`
Then the output has `ok` true

## E-148  The phrase and the words in any case
Checks: C-101
Uses: G-49

Given the shop spec where the body of `C-2` gains the sentences `Instead of what C-1 says, refunds take a day.`, with a line break between `of` and `what`, and `Supersedes C-1 for refunds.`
When the author runs `fig spec lint --json`
Then there are two `NOT_IN_PLACE` findings on `C-2`

## E-149  A packet does not follow the items of a flow
Checks: C-102
Uses: G-49

Given the shop spec where `J-1` holds the shop flow
When the author runs `fig spec packet C-1 --json`
Then the IDs in `items` are, in order, `C-1`, `J-1`, `G-1`, `EN-1`, `L-1`, `R-1`, `I-1`, `E-1`, `E-2`
And they do not include `S-1`
