# specs: rules for flows and wording

## R-107  Flow findings
Uses: EN-102, EN-106, EN-107, EN-109

The checker reads the flow tables of every journey.

| Problem | => Code |
|---|---|
| A journey has two or more flow tables, a flow table's columns are not exactly those of the flow table in their order, two rows have the same `Step`, a `Step`, `Actor` or `Does` cell has no value, an `Item` cell with a value is not an ID of a known kind (such as `the shop` or `Q-1`), or a `Next` cell holds an empty label (such as `3,`) | FLOW_FORM |
| A label in a `Next` cell is the `Step` of no row of the table | FLOW_NEXT |
| An `Item` cell names an existing contract or screen whose `Serves` does not hold the journey | FLOW_NOT_SERVING |

An `Item` cell that is empty or `-` names no item and is never a finding. An
empty `Next` cell, like `-`, ends the flow. An `Item` ID that no item has is
reported as `DANGLING_LINK`, like any other link, whatever the form of the
table. `FLOW_FORM` is reported once per journey, and when it is reported
`FLOW_NEXT` and `FLOW_NOT_SERVING` are skipped for that journey. `FLOW_NEXT`
gives one finding per unknown label and `FLOW_NOT_SERVING` one per item. Each
finding is on the journey, with the line of its heading.

## R-108  Wording findings
Uses: EN-101, EN-102, EN-107

The spec says what is true now: an item never points at what another item used
to say. The checker first drops fenced code blocks and text between backticks
from every item's body, then splits what is left into sentences. A sentence
ends at `.`, `!` or `?` followed by a space or the end of a line, at a blank
line, at the end of a list item and at the end of the body. Each table row is a
sentence of its own, and so is each list item: a line starting with `- `, `* `
or digits and `. `, with the lines after it up to the next list item, blank
line or table row. Within a sentence any run of spaces and line breaks counts
as one space, so `instead of what` also matches across a line break. Words are
matched whole and regardless of upper and lower case.

| Problem | => Code |
|---|---|
| A sentence holds one of the words `replaces`, `supersedes`, `overrides` or `amends`, or the phrase `instead of what`, and also an ID of a known kind other than the item's own | NOT_IN_PLACE |

One finding is reported per such sentence, on the item. Its message names the
first such word or phrase and the first such ID of the sentence, in reading
order.

## R-109  Missing flows
Uses: EN-107, EN-108, EN-109

Applies only when the setting `flows_required` is `true`.

| Problem | => Code |
|---|---|
| A journey with status `in` has no flow table | FLOW_MISSING |

One finding is reported per such journey, on the journey, with the line of its
heading. A journey whose flow table breaks its form has a flow table: it gets
`FLOW_FORM`, not `FLOW_MISSING`.
