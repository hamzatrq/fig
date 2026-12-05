# specs: rules

Each table lists the problems the checker reports and the code it reports them under.

## R-101  Structure findings
Uses: EN-101, EN-102, EN-107

| Problem | => Code |
|---|---|
| A line starts with `## ` outside a fenced code block but is not `## <ID>  <Title>` | BAD_HEADING |
| A heading has the right form but its prefix is not a known kind | UNKNOWN_KIND |
| Two items have the same ID | DUPLICATE_ID |
| The metadata block breaks the table of keys | BAD_META |

After `BAD_HEADING` or `UNKNOWN_KIND` the lines up to the next heading belong to
no item. `DUPLICATE_ID` is reported on the later item, which is otherwise
ignored.

`BAD_META` covers: a key that is not in the table of keys; the same key twice; a
key on a kind it is not allowed on; a required key missing; a `Status` value
that is not allowed for the kind; an `Otherwise` value that is not `refuse`
followed by a code of capital letters, digits and underscores; a `Serves` ID
that exists but is not a journey; a `Uses` ID that exists but is a journey or an
example. One finding is reported per offending key.

## R-102  Link and scope findings
Uses: EN-102, EN-104, EN-105, EN-107, G-16

| Problem | => Code |
|---|---|
| A link names an ID that no item has | DANGLING_LINK |
| The body mentions an ID that is neither the item's own ID nor one of its links | UNLINKED_MENTION |
| A contract or screen has no `Serves` | NO_JOURNEY |
| The packet of a buildable item in scope contains a buildable item that is not in scope | OUT_OF_SCOPE |
| A journey with status `in` is served by no contract or screen | EMPTY_JOURNEY |
| A buildable item in scope is checked by no example | UNCHECKED |
| An entity, lifecycle, rule or invariant is in the packet of no buildable item and of no journey | ORPHAN |
| The build targets of buildable items in scope depend on each other in a circle | DEP_CYCLE |

`DANGLING_LINK` and `UNLINKED_MENTION` give one finding per offending ID.
`OUT_OF_SCOPE` is reported on the item whose packet it is. `DEP_CYCLE` is
reported on every buildable item on the circle.

## R-103  Lifecycle findings
Uses: EN-102, EN-106, EN-107

A lifecycle item must contain exactly one table, with the columns `From`,
`Event`, `Condition`, `To` and `Effect`. `From` is a state name or `any`, which
stands for every state. `To` is a state name or `refuse <CODE>`. The events of
the lifecycle are the distinct values in the `Event` column.

| Problem | => Code |
|---|---|
| No table, more than one table, or a required column is missing | TABLE_FORM |
| `From`, `To` or `Initial` names a state that is not in `States` | LIFECYCLE_UNKNOWN_STATE |
| The item has no `Otherwise` and some state has no row for some event | LIFECYCLE_INCOMPLETE |
| A state has two rows for one event and one of them has no condition, or both have the same condition | LIFECYCLE_AMBIGUOUS |
| A state other than the initial state is the `To` of no row | LIFECYCLE_UNREACHABLE |

`LIFECYCLE_UNKNOWN_STATE` gives one finding per unknown name,
`LIFECYCLE_AMBIGUOUS` one per pair of state and event, `LIFECYCLE_UNREACHABLE`
one per state, and `LIFECYCLE_INCOMPLETE` one per item. When `TABLE_FORM` is
reported the other lifecycle checks are skipped for that item.

## R-104  Rule findings
Uses: EN-106, EN-107

A rule item must contain exactly one table. Columns whose name starts with `=>`
are outcomes; the others are conditions. The values of a condition are the
distinct values in its column other than `any`; a column holding only `any` has
the single value `any`. A case is one value for every condition. A row matches a
case when each of its condition cells equals the case's value or is `any`.

| Problem | => Code |
|---|---|
| No table, more than one table, no outcome column or no condition column | TABLE_FORM |
| Some case is matched by two rows | RULE_OVERLAP |
| Some case is matched by no row | RULE_GAP |

Each code is reported at most once per item. When `TABLE_FORM` is reported the
other rule checks are skipped for that item.

## R-105  Example findings
Uses: EN-102, EN-107

An example's steps are its body lines that start with `Given `, `When ` or
`Then `. Lines starting with `And ` continue the step before them.

| Problem | => Code |
|---|---|
| `Checks` is absent, or holds more than one ID, or its item exists but is not a contract or screen | EXAMPLE_TARGET |
| There is no `Given ` line, no `When ` line or no `Then ` line, or the first of each do not come in that order | EXAMPLE_FORM |

## R-106  Size findings
Uses: EN-104, EN-107, EN-108

| Problem | => Code |
|---|---|
| An item body has more words than `item_words` | ITEM_TOO_LONG |
| A spec file has more lines than `file_lines` | FILE_TOO_LONG |
| The packet of a buildable item in scope, or of a journey that gives a target, has more words than `packet_words` | PACKET_TOO_LARGE |

`FILE_TOO_LONG` has no item. `PACKET_TOO_LARGE` is reported on the item whose
packet it is.
