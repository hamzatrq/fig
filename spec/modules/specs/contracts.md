# specs: contracts

## C-101  Command: check a spec
Serves: J-1, J-39
Uses: EN-101, EN-102, EN-106, EN-107, EN-108, EN-109, R-101, R-102, R-103, R-104, R-105, R-106, R-107, R-108, R-109

`fig spec lint [--spec DIR] [--config FILE] [--json]`

Reads the spec in `DIR` (default `spec`) and reports every finding.

With `--json` it prints one JSON object:

```
{"ok": true, "items": 42, "findings": []}
```

`items` is the number of parsed items, `findings` the ordered list of findings
and `ok` is true exactly when there are none.

Without `--json` it prints one line per finding,
`<file>:<line> <CODE> <item ID or -> <message>`, and then a last line:
`ok: <N> items` when there are no findings, otherwise `findings: <N>`.

| Situation | Exit code |
|---|---|
| No findings | 0 |
| One or more findings | 1 |
| `DIR` does not exist or holds no `.md` file, a `--config` file is missing, or the arguments are wrong | 2, with a message on standard error and nothing on standard output |

## C-102  Command: show the packet of an item
Serves: J-1
Uses: C-101, EN-104, EN-109

`fig spec packet <ID> [--spec DIR] [--config FILE] [--json]`

Prints the packet of the contract, screen or journey `<ID>`, as JSON with
`--json` and otherwise as text.

When the spec has findings the command prints and exits exactly as C-101 would
with the same options. A packet is only produced from a clean spec.

| Situation | Exit code |
|---|---|
| Packet printed | 0 |
| The spec has findings | 1 |
| No item has that ID: standard error says `error: UNKNOWN_ITEM` | 2 |
| The item is not a contract, screen or journey: standard error says `error: NOT_BUILDABLE` | 2 |
| Any usage error of C-101 | 2 |

## C-103  Command: list the targets of a spec
Serves: J-1
Uses: C-101, EN-105, EN-109

`fig spec targets [--spec DIR] [--config FILE] [--json]`

Lists what the spec asks to be built.

With `--json` it prints:

```
{"targets": [<target definition>, ...], "skipped": ["C-9"]}
```

`skipped` holds the IDs of buildable items that are not in scope, in natural order.

Without `--json` it prints one line per target,
`<target ID> <module> deps=<comma-separated deps or ->`.

When the spec has findings the command prints and exits exactly as C-101 would
with the same options. Exit codes are 0 for a listing, 1 for findings and 2 for
the usage errors of C-101.
