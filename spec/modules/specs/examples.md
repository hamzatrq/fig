# specs: examples

## G-48  The shop spec

In these examples "the shop spec" is a small clean spec with journeys `J-1` and
`J-2` in scope and `J-3` later, contracts `C-1`, `C-2`, `C-3`, screen `S-1`,
entity `EN-1`, lifecycle `L-1`, rule `R-1`, invariant `I-1`, term `G-1` and
examples `E-1` to `E-4`. `C-2` uses `C-1` and `L-1`; `L-1` uses `EN-1`; `EN-1` uses `G-1`; `S-1` uses
`C-1`; `C-3` serves only `J-3`. `J-1` is "Shopper places an order", `J-2`
"Shopper cancels an order" and `J-3` "Shopper earns loyalty points". `C-1`
"Place an order" serves `J-1`; `C-2` "Cancel an order" serves `J-2`; `S-1`
"Order page" serves `J-1` and `J-2`; `C-3` is "Award loyalty points". `E-1` and
`E-2` check `C-1`, `E-3` checks `C-2` and `E-4` checks `S-1`; no example checks
`C-3`.

## E-101  A clean spec passes
Checks: C-101
Uses: G-48

Given the shop spec
When the author runs `fig spec lint --json`
Then the output has `ok` true, `items` 16 and an empty `findings` list
And the exit code is 0

## E-102  A link to a missing item is reported
Checks: C-101
Uses: G-48

Given the shop spec with `EN-9` added to the `Uses` of `C-1`
When the author runs `fig spec lint --json`
Then there is one finding with code `DANGLING_LINK` and item `C-1`
And its `file` and `line` are the file and heading line of `C-1`
And the exit code is 1

## E-103  The plain output has one line per finding and a count
Checks: C-101
Uses: G-48

Given the shop spec with `EN-9` added to the `Uses` of `C-1`
When the author runs `fig spec lint`
Then the first line starts with `modules/orders/contracts.md:` and contains ` DANGLING_LINK C-1 `
And the last line is `findings: 1`

## E-104  A missing spec directory is a usage error
Checks: C-101
Uses: G-48

Given no directory named `nowhere`
When the author runs `fig spec lint --spec nowhere`
Then the exit code is 2
And standard output is empty and standard error is not

## E-105  Structure problems
Checks: C-101
Uses: G-48

Given the shop spec with a file that has the headings `## Overview`, `## X-1  Thing` and a second `## EN-1  Order again`
When the author runs `fig spec lint --json`
Then there are findings `BAD_HEADING` with item null, `UNKNOWN_KIND` with item null and `DUPLICATE_ID` with item `EN-1`

## E-106  Metadata problems
Checks: C-101
Uses: G-48

Given the shop spec where journey `J-2` has no `Status` line and `C-1` has an extra line `Owner: me` in its metadata block
When the author runs `fig spec lint --json`
Then there is a `BAD_META` finding on `J-2` and a `BAD_META` finding on `C-1`

## E-107  A mention that is not a link is reported, unless it is in backticks
Checks: C-101
Uses: G-48

Given the shop spec where the body of `C-2` gains a sentence that names `I-1` as plain text and `G-1` inside backticks
When the author runs `fig spec lint --json`
Then there is one `UNLINKED_MENTION` finding on `C-2` and its message names `I-1`
And no finding names `G-1`

## E-108  Scope problems
Checks: C-101
Uses: G-48

Given the shop spec where `C-2` loses its `Serves` line, `C-1` also uses `C-3`, and no example checks `S-1`
When the author runs `fig spec lint --json`
Then the findings include `NO_JOURNEY` on `C-2`, `OUT_OF_SCOPE` on `C-1` and `UNCHECKED` on `S-1`

## E-109  A journey nothing serves and an entity nothing uses
Checks: C-101
Uses: G-48

Given the shop spec with a new journey `J-4` with status `in` and a new entity `EN-2` that no item uses
When the author runs `fig spec lint --json`
Then there are findings `EMPTY_JOURNEY` on `J-4` and `ORPHAN` on `EN-2`

## E-110  Contracts that depend on each other in a circle
Checks: C-101
Uses: G-48

Given the shop spec where `C-1` also uses `C-2`
When the author runs `fig spec lint --json`
Then there are `DEP_CYCLE` findings on `C-1` and on `C-2`

## E-111  A lifecycle with a missing case
Checks: C-101
Uses: G-48

Given the shop spec where lifecycle `L-1` loses its `Otherwise` line
When the author runs `fig spec lint --json`
Then there is one `LIFECYCLE_INCOMPLETE` finding on `L-1`

## E-112  Lifecycle states that do not add up
Checks: C-101
Uses: G-48

Given the shop spec where `L-1` gains the row from `placed` on event `ship` to `shipped`, gains a second row from `draft` on event `place` with no condition, and `States` gains `archived`
When the author runs `fig spec lint --json`
Then there are findings `LIFECYCLE_UNKNOWN_STATE` naming `shipped`, `LIFECYCLE_AMBIGUOUS` naming `draft` and `place`, and `LIFECYCLE_UNREACHABLE` naming `archived`, all on `L-1`

## E-113  A decision table with a gap and an overlap
Checks: C-101
Uses: G-48

Given the shop spec where rule `R-1` loses its row for `express` with `no`, and gains a row `standard`, `any` with outcome `9`
When the author runs `fig spec lint --json`
Then there is one `RULE_GAP` finding and one `RULE_OVERLAP` finding on `R-1`

## E-114  Tables in the wrong form
Checks: C-101
Uses: G-48

Given the shop spec where the table of `R-1` has no column starting with `=>` and the table of `L-1` has no `Event` column
When the author runs `fig spec lint --json`
Then there are `TABLE_FORM` findings on `R-1` and on `L-1`
And there is no other lifecycle or rule finding on them

## E-115  Examples in the wrong form
Checks: C-101
Uses: G-48

Given the shop spec where `E-1` has no `Then ` line, `E-2` checks `EN-1`, and `E-3` has no `Checks` line
When the author runs `fig spec lint --json`
Then there are findings `EXAMPLE_FORM` on `E-1`, `EXAMPLE_TARGET` on `E-2` and `EXAMPLE_TARGET` on `E-3`

## E-116  Size limits come from the settings file
Checks: C-101
Uses: G-48

Given the shop spec and a `fig.toml` in the current directory with `item_words = 5`, `file_lines = 3` and `packet_words = 10` under `[limits]`
When the author runs `fig spec lint --json`
Then there are findings with the codes `ITEM_TOO_LONG`, `FILE_TOO_LONG` and `PACKET_TOO_LARGE`
And every `FILE_TOO_LONG` finding has item null and line 1

## E-117  Text inside a code fence is not structure
Checks: C-101
Uses: G-48

Given the shop spec where the body of `EN-1` gains a fenced code block containing the lines `## Not a heading` and `See EN-77`
When the author runs `fig spec lint --json`
Then `ok` is true

## E-120  The packet of a contract
Checks: C-102
Uses: G-48

Given the shop spec
When the author runs `fig spec packet C-2 --json`
Then `item` is `C-2` and the IDs in `items` are, in order, `C-2`, `J-2`, `G-1`, `EN-1`, `L-1`, `C-1`, `E-3`
And `words` is the sum of the `words` of those items
And the exit code is 0

## E-121  A packet does not follow the links of another buildable item
Checks: C-102
Uses: G-48

Given the shop spec, in which `C-1` uses `EN-1` and `S-1` uses `C-1` but not `EN-1`
When the author runs `fig spec packet S-1 --json`
Then the IDs in `items` are, in order, `S-1`, `J-1`, `J-2`, `C-1`, `E-4`
And they do not include `EN-1`

## E-122  The packet as text
Checks: C-102
Uses: G-48

Given the shop spec
When the author runs `fig spec packet C-2`
Then the first line is `# Packet C-2 (<N> words)` where `<N>` is the `words` value of the JSON packet
And the output contains the heading lines of `C-2`, `J-2`, `G-1`, `EN-1`, `L-1`, `C-1` and `E-3` in that order

## E-123  Hashes follow wording, not whitespace or position
Checks: C-102
Uses: G-48

Given the shop spec, and a copy where spaces are added to the end of a body line of `C-2` and a new term `G-2` is inserted above `C-1` in the file that holds `C-2`
When the author runs `fig spec packet C-2 --json` on both
Then both packets have the same `hash`
And after one word of the body of `L-1` is changed in the copy, the `hash` of the copy differs

## E-124  Asking for a packet that cannot exist
Checks: C-102
Uses: G-48

Given the shop spec
When the author runs `fig spec packet C-99` and then `fig spec packet EN-1`
Then both exit with code 2, the first with `error: UNKNOWN_ITEM` and the second with `error: NOT_BUILDABLE` on standard error

## E-125  No packet from a spec with findings
Checks: C-102
Uses: G-48

Given the shop spec with `EN-9` added to the `Uses` of `C-1`
When the author runs `fig spec packet C-2 --json`
Then the output is the same JSON that `fig spec lint --json` prints, with `ok` false
And the exit code is 1

## E-130  The targets of the shop spec
Checks: C-103
Uses: G-48

Given the shop spec
When the author runs `fig spec targets --json`
Then the target IDs are, in order, `C-1.test`, `C-1.build`, `C-2.test`, `C-2.build`, `S-1.test`, `S-1.build`
And `C-1.build` has deps `C-1.test`; `C-2.build` has deps `C-2.test`, `C-1.build`; `S-1.build` has deps `S-1.test`, `C-1.build`
And every test target has no deps and every target has module `orders`
And `skipped` is `C-3`

## E-131  Both targets of an item carry the item's packet hash
Checks: C-103
Uses: G-48

Given the shop spec
When the author runs `fig spec targets --json` and `fig spec packet C-2 --json`
Then the `input_hash` of `C-2.test` and of `C-2.build` both equal the packet's `hash`

## E-132  The plain target listing
Checks: C-103
Uses: G-48

Given the shop spec
When the author runs `fig spec targets`
Then the output has six lines and the line for `C-2.build` is `C-2.build orders deps=C-2.test,C-1.build`
And the line for `C-1.test` is `C-1.test orders deps=-`

## E-133  No targets from a spec with findings
Checks: C-103
Uses: G-48

Given the shop spec where `C-2` loses its `Serves` line
When the author runs `fig spec targets --json`
Then the output has `ok` false and a `NO_JOURNEY` finding
And the exit code is 1
