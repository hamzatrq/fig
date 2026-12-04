# specs: rules for flows and wording

## R-107  Flow findings
Uses: EN-102, EN-106, EN-107, EN-109

The checker reads the flow tables of every journey.

| Problem | => Code |
|---|---|
| A journey has two or more flow tables, a flow table's columns are not exactly those of the flow table in their order, two rows have the same `Step`, a `Step`, `Actor` or `Does` cell has no value, or an `Item` cell is neither an ID nor `-` | FLOW_FORM |
| A label in a `Next` cell is the `Step` of no row of the table | FLOW_NEXT |
| An `Item` cell names an existing contract or screen whose `Serves` does not hold the journey | FLOW_NOT_SERVING |

An `Item` that names no item is reported as `DANGLING_LINK`, like any other
link. `FLOW_FORM` is reported once per journey, and when it is reported the
other flow checks are skipped for that journey. `FLOW_NEXT` gives one finding
per unknown label and `FLOW_NOT_SERVING` one per item. Each finding is on the
journey, with the line of its heading.

## R-108  Wording findings
Uses: EN-101, EN-102, EN-107

The spec says what is true now: an item never points at what another item used
to say. The checker splits every item's body into sentences, leaving out fenced
code blocks and text between backticks. A sentence ends at `.`, `!` or `?`
followed by a space or the end of a line, at a blank line, and at the end of
the body; each table row is a sentence of its own. Words are matched whole and
regardless of upper and lower case.

| Problem | => Code |
|---|---|
| A sentence holds one of the words `replaces`, `supersedes`, `overrides` or `amends`, or the phrase `instead of what`, and also an ID of a known kind other than the item's own | NOT_IN_PLACE |

One finding is reported per such sentence, on the item, and its message names
the word and the ID.
