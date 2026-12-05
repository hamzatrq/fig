# board: data for drafts, revisions and adoption

## EN-222  Draft
Uses: G-33

Each project has at most one draft: a set of spec files saved without being
published, with the limits sent with them. The board keeps the files and
limits; as JSON a draft is:

| Field | Meaning |
|---|---|
| `note` | what the draft is for, or `null` |
| `saved_at` | time it was saved |
| `by` | the role of the request that saved it: `owner`, `author` or `overseer` |
| `added` | IDs of the draft's items that the published spec does not have |
| `changed` | IDs of items both have, with different item hashes |
| `removed` | IDs of the published spec's items that the draft does not have |

The three lists are in natural order and are worked out each time the draft is
read, against the spec the project has published at that moment; with no
published spec every item of the draft is in `added`.

## EN-223  Revision record
Uses: G-15

The board keeps one record for every publish it accepted, in the project it
belongs to:

| Field | Meaning |
|---|---|
| `revision` | the revision label of that publish |
| `at` | time it was accepted |
| `by` | the role of the request: `owner`, `author` or `overseer` |
| `added` | IDs of items the spec has that the spec published before it did not |
| `changed` | IDs of items both have, with different item hashes |
| `removed` | IDs of items the spec published before had that this one does not |

The lists are in natural order. For a project's first publish every item is in
`added`. Records are never changed or removed.

## EN-225  Way in
Uses: G-31

One way into a project's existing code, as listed during adoption:

| Field | Meaning |
|---|---|
| `key` | what names it, 1 to 200 characters, unique in the project, such as `GET /api/orders` or `fig sync` |
| `kind` | `page`, `endpoint`, `command`, `job` or `message` |
| `area` | the name of the spec module that covers it: 1 to 64 characters of lower-case letters, digits, `_` and `-` |
| `item` | the ID of the item that specs it, or `null` while none does |
| `created_at` | time it was first listed |

## EN-228  Journey run
Uses: G-22

One run of a journey's locked test on a commit, as the judge reports it:

| Field | Meaning |
|---|---|
| `id` | a number, increasing in order of creation, counted across the whole board |
| `journey` | the journey's ID |
| `commit` | the commit it ran on: 40 lower-case hex characters |
| `result` | `pass` or `fail` |
| `report` | the last 4000 characters of the report |
| `at` | time it was recorded |

A journey's current runs are those recorded since its journey target last
became `verified`; the latest of them is its latest run. Runs are never
changed or removed.
