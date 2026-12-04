# client: the MCP server

## C-312  Command: MCP server
Serves: J-40
Uses: EN-304, EN-301, D-14

`fig mcp`

Runs a Model Context Protocol server, protocol version `2025-06-18`, over
standard input and output. Every message is one JSON-RPC 2.0 object written on
one line in UTF-8 and ended by a newline. The server writes nothing else to
standard output. It handles one message at a time, in the order they come,
answers every request (a message with an `id`) with one line holding the same
`id`, and never answers a notification (a message without `id`). When standard
input ends it exits 0. It starts with no fig variable set; each tool checks
the variables of its command when it is called.

| Method | `result` |
|---|---|
| `initialize` | `{"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fig", "version": "<fig's version>"}}`, whatever version the request names |
| `ping` | `{}` |
| `tools/list` | `{"tools": [...]}`: every tool of the table of MCP tools, in its order, each `{"name", "description", "inputSchema"}`, and no `nextCursor` |
| `tools/call` | the tool's result; `params` is `{"name": "<tool>", "arguments": {...}}` |

Requests are answered whether or not `initialize` came first.
`notifications/initialized` and every other notification are read and ignored.

A tool call runs the tool's command with the arguments given and answers:

```
{"content": [{"type": "text", "text": "<output>"}], "structuredContent": <answer>, "isError": false}
```

- `text` is what the command prints on standard output, without the last
  newline; when the command exits 1 or 2 it is the line it prints on standard
  error instead.
- `structuredContent` is the body of the last answer the board gave, a
  refusal's included; it is left out when the board gave none.
- `isError` is true when the command exits 1 or 2 (a refusal, a missing
  variable, an unreachable board) and false when it exits 0 or 3. So
  `nothing to claim` and `timed out` are results, not errors.

A message the server cannot take is answered with
`{"jsonrpc": "2.0", "id": <id or null>, "error": {"code": <code>, "message": "<text>"}}`:

| Problem | `code` |
|---|---|
| The line is not JSON; `id` is null | -32700 |
| Not an object with `jsonrpc` `"2.0"` and a string `method`; `id` is null when it has none | -32600 |
| An unknown method | -32601 |
| An unknown tool, or `arguments` the tool's input schema does not allow | -32602 |

After any of these the server goes on reading.

## EN-304  MCP tools
Uses: C-301, C-302, C-303, C-304, C-305, C-306, C-308, C-310, C-311, C-313, C-314, C-315, C-316, C-317, C-318

Each tool runs one client command. An argument `a_b` becomes the option
`--a-b`; a boolean that is true becomes the option without a value; an argument
that is absent gives no option. Arguments are strings unless the table says
otherwise; `*` marks the required ones.

| Tool | Runs | Arguments |
|---|---|---|
| `fig_whoami` | `whoami` | `packet` (boolean) |
| `fig_claim` | `claim` | `target` |
| `fig_item` | `show <id>` | `id`* |
| `fig_submit` | `submit` | `target`, `commit`, `note`, `dispute` |
| `fig_ask` | `ask` | `question`, `options`, `recommended`, `flip`, `target`, `blocking` (boolean), `card` (integer) |
| `fig_status` | `status` | none |
| `fig_feedback` | `feedback <text>` | `about`* (`spec`, `setup`, `tools`, `work`, `fig`), `text`*, `target` |
| `fig_retro` | `retro` | `went_well`, `slowed_me`, `unclear`, `fig_should` |
| `fig_report` | `report <text>` | `kind`* (`bug`, `feature`, `integration`, `debt`, `setup`, `fig`, `improvement`, `correction`), `title`*, `text`* |
| `fig_publish` | `sync` | `spec`, `revision` |
| `fig_draft` | `draft` | `spec`, `note` |
| `fig_inbox` | `inbox` | none |
| `fig_draft_answer` | `draft` | `card`* (integer), `option`*, `reasoning`* |
| `fig_answer` | `answer` | `card`* (integer), `option`*, `note`* |
| `fig_review_take` | `review take <review>` | `review`* (integer) |
| `fig_propose` | `review propose <review>` | `review`* (integer), `title`*, `problem`*, `change`*, `gain`*, `effort`* (`small`, `medium`, `large`), `kind`* (`spec`, `checks`, `setup`, `process`, `tool`, `fig`) |
| `fig_review_finish` | `review finish <review>` | `review`* (integer), `summary`* |
| `fig_wait` | `wait` | `for`*, `timeout` (integer, 1 to 300, default 300) |

`inputSchema` is a JSON Schema object `{"type": "object", "properties": {...}, "required": [...], "additionalProperties": false}`
in which each argument has its `type` (`string`, `integer` or `boolean`), its
`enum` where the table lists values, and the bounds the table gives.

`options` of `fig_ask` is an array of `{"key", "label"}` objects, each given as
`--option <key>=<label>`. `fig_ask` takes either `card` alone, to read that
card, or `question` with `options` and `recommended`; anything else is not
allowed. `for` of `fig_wait` matches `^(work|card|review|answer:[0-9]+)$`, and
`--timeout` is always given, 300 when absent.

The tools pass neither `--wait` nor `--json`. Relative paths in `spec` are taken
from the server's current directory.
