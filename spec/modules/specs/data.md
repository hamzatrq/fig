# specs: data

## EN-101  Spec files and items
Uses: G-1

A spec is a directory of Markdown files. Every file ending in `.md` under the
spec directory is read, at any depth, as UTF-8. Files are handled in ascending
order of their path relative to the spec directory, written with `/`.

An item starts at a heading line `## <ID>  <Title>`: two hashes, one or more
spaces, the ID, one or more spaces, a title that is not empty. It ends before
the next line starting with `## ` or at the end of the file. Lines before the
first item of a file belong to no item.

An ID is a prefix of capital letters, a hyphen, and a number without leading
zeros. The prefix gives the kind:

| Prefix | Kind | Buildable |
|---|---|---|
| J | journey | no |
| G | term | no |
| D | decision | no |
| EN | entity | no |
| L | lifecycle | no |
| R | rule | no |
| C | contract | yes |
| S | screen | yes |
| I | invariant | no |
| E | example | no |

Natural order of items means: by kind in the order of this table, then by number.

A parsed item has these fields:

| Field | Meaning |
|---|---|
| `id`, `kind`, `title` | from the heading; `kind` is the word in the table |
| `module` | `<name>` when the file path starts with `modules/<name>/`, otherwise `product` |
| `file`, `line` | relative path of the file and the 1-based line number of the heading |
| `meta` | the item's metadata keys and values |
| `body` | the lines after the metadata block, without leading and trailing blank lines |
| `words` | the number of whitespace-separated words in `body` |
| `text` | the item's lines from its heading to its last line, with trailing whitespace removed from every line and blank lines at the end dropped, joined with a newline character |
| `hash` | the item's hash |

Lines inside a fenced code block (between two lines that start with three
backticks) are plain body text: they are never headings, metadata, table rows or
example steps, and IDs inside them are not mentions.

## EN-102  Item metadata and links
Uses: EN-101, EN-104, EN-109

The metadata block is the run of lines directly after the heading in which every
line has the form `Key: value`, where `Key` is one capital letter followed by
lower-case letters. The block ends at the first line that does not have that
form; a blank line directly after the heading means there is no metadata.

| Key | Value | Allowed on |
|---|---|---|
| `Serves` | comma-separated journey IDs | contract, screen |
| `Uses` | comma-separated IDs of items that are not journeys or examples | every kind |
| `Checks` | one ID of a contract or screen | example |
| `Status` | `in`, `later` or `never` on a journey; `assumed` or `confirmed` on a decision | journey (required), decision (optional) |
| `Actor` | free text | journey |
| `States` | comma-separated state names | lifecycle (required) |
| `Initial` | one state name; when absent the first name in `States` | lifecycle |
| `Otherwise` | `refuse <CODE>` | lifecycle |

In `meta`, `Serves`, `Uses`, `Checks` and `States` are lists of strings and the
other keys are strings. Keys are stored in lower case. A key that is absent from
the item is absent from `meta`.

The links of an item are the IDs in its `Serves`, `Uses` and `Checks`, and, for
a journey, the IDs of known kinds in the column whose header is `Item` of each
of its flow tables (EN-109), whatever the form of the table. The column is
found by its header, not by its position. Those flow links are checked like any
other link. They are followed only when the packet of the journey itself is
built (EN-104), never for the packet of a contract or screen. On a journey,
`Uses` names what a test of the whole journey needs beyond its flow, such as
entities and rules.

A mention is an ID of a known kind appearing as a whole word in the body,
outside fenced code blocks and outside inline code written between backticks.
Every mention must also be a link, so that following links finds everything the
item talks about.

## EN-103  Item hash and packet hash
Uses: EN-101

The hash of an item is the SHA-256, as lower-case hex, of the item's `text`
encoded as UTF-8.

The hash of a packet is the SHA-256, as lower-case hex, of the lines
`<id>:<item hash>` for every item in the packet, sorted by ID as plain text and
joined with a newline character.

So a hash changes when the wording of an item changes and does not change when
only trailing spaces or the position of the item in its file change.

## EN-104  Packet
Uses: EN-101, EN-102, EN-103, G-4, G-16

The packet of a buildable item X is this set of items:

1. X itself.
2. The journeys in the `Serves` of X.
3. The examples whose `Checks` is X.
4. Every item reached from X, or from those examples, by following `Uses`
   links again and again, with one exception: when a reached item is another
   buildable item, it is included but its own `Uses` are not followed.

The packet of a journey J is this set of items:

1. J itself.
2. Every item named in the `Item` column of J's flow tables.
3. Every item reached from J, or from those items, by following `Uses` links
   again and again. The `Uses` of the flow's items are always followed; a
   buildable item reached only through `Uses` is included but its own `Uses`
   are not followed.

Only a journey's own packet holds its flow tables. In the packet of a contract
or screen a journey appears without them: its `body`, `text` and `words` are
those of the journey with the lines of every flow table removed, and its line in
the packet hash uses the hash of that shorter `text`.

The items of a packet are ordered: X or J first, then the rest in natural
order.

As JSON a packet is:

```
{"item": "<ID of X>", "items": [<parsed item>, ...], "words": <sum of the items' words>, "hash": "<packet hash>"}
```

As text a packet is the line `# Packet <ID> (<words> words)` followed, for every
item in order, by a blank line and then the item's `text`.

## EN-105  Target definition
Uses: EN-104, EN-109, G-3, G-16

Every buildable item X that is in scope gives two target definitions:

| Target ID | `kind` | `deps` |
|---|---|---|
| `<X>.test` | `test` | none |
| `<X>.build` | `build` | `<X>.test`, then `<Y>.build` for every other buildable item Y in the packet of X, in natural order |

As JSON a target definition is:

```
{"id": "C-7.build", "item": "C-7", "kind": "build", "module": "<module of X>", "deps": ["C-7.test", "C-2.build"], "input_hash": "<packet hash of X>"}
```

Every journey with status `in` that has a flow table (EN-109) gives one target
definition, `<J>.test`, with `kind` `journey`, no `deps`, the journey's module
as `module` and the hash of its packet as `input_hash`.

Targets are ordered by natural order of their items, with the test target before
the build target of the same item. Buildable items that are not in scope give no
targets.

## EN-106  Tables
Uses: EN-101

A table is a run of consecutive lines that each start with `|`. The first line
is the header and the second line is a separator of dashes; the remaining lines
are rows. A cell is the text between two `|`, with surrounding spaces removed
and, when the whole cell is wrapped in one pair of backticks, without them. A
cell that is empty or is `-` has no value. Column names and cell values are
compared exactly, including upper and lower case.

## EN-107  Finding
Uses: EN-101

A finding is one problem found in a spec:

```
{"code": "DANGLING_LINK", "item": "C-3", "file": "modules/shop/contracts.md", "line": 12, "message": "Uses names EN-9, which does not exist"}
```

`item` is the ID of the item the finding is about, or `null`. `line` is the line
of that item's heading; for `BAD_HEADING` and `UNKNOWN_KIND` it is the line of
the offending heading; for `FILE_TOO_LONG` it is 1. `message` is one sentence a
person can act on and names the other IDs involved.

Findings are ordered by `file`, then `line`, then `code`.

## EN-108  Project settings file
Uses: EN-101

A project may have a settings file named `fig.toml`. The spec commands read the
table `[limits]` from it:

| Setting | Default | Meaning |
|---|---|---|
| `item_words` | 400 | most words in one item body |
| `file_lines` | 300 | most lines in one spec file |
| `packet_words` | 6000 | most words in one packet |
| `flows_required` | `false` | when `true`, every journey with status `in` must have a flow table |

A setting that is absent has its default. The commands look for `fig.toml` in
the current directory unless `--config FILE` names another file. A missing
`fig.toml` in the current directory means all defaults; a missing file named
with `--config` is a usage error.

## EN-109  Flow table
Uses: EN-101, EN-106, G-22

A journey may write its flow as a table in its body. In a journey, a table
whose first column is named `Step` is a flow table; tables in other items are
never flow tables. A journey has at most one flow table, with exactly these
columns, in this order:

| Column | Holds |
|---|---|
| `Step` | a label for the step, unique in the table, such as `1` or `3a` |
| `Actor` | who acts, in words |
| `Does` | what they do, in words |
| `Item` | the ID, of a known kind, of the item that does it; `-` or empty when no item does |
| `Next` | the labels of the steps that may follow, separated by commas; `-` or empty when the flow ends there |

`Step`, `Actor` and `Does` always have a value. Each label in `Next` is taken
without the spaces around it and is never empty. The journey starts at the
first row. For example:

```
| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | shopper | Presses "Place order" | C-1 | 2 |
| 2 | shop | Fixes the delivery fee | R-1 | - |
```

As JSON a journey's flow is its rows in table order, each
`{"step": "1", "actor": "shopper", "does": "Presses \"Place order\"", "item": "C-1", "next": ["2"]}`,
with `item` `null` and `next` empty when the cell has no value. A journey with
no flow table, or whose flow table breaks this form, has the flow `null`.
