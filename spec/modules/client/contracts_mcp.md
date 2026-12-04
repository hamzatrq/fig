# client: the MCP server

## C-312  Command: MCP server
Serves: J-40
Uses: EN-304, EN-301, D-14

`fig mcp`

Runs a Model Context Protocol server, protocol version `2025-06-18`, over
standard input and output. Every message is one JSON-RPC 2.0 object on one
line in UTF-8, ended by a newline; the server writes nothing else to standard
output. It handles one message at a time, in the order they come. A
notification is an object with `jsonrpc` `"2.0"`, a string `method` and no
`id`; it is read and never answered. Every other message gets one line: a
request (such an object with an `id`) gets the same `id`. When standard input
ends the server exits 0. It needs no fig variable to start; each tool checks
its command's variables.

| Method | `result` |
|---|---|
| `initialize` | `{"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fig", "version": "<fig's version, a string>"}}`, whatever version the request names |
| `ping` | `{}` |
| `tools/list` | `{"tools": [...]}`: the MCP tools in their table's order, each `{"name", "description", "inputSchema"}`, and no `nextCursor` |
| `tools/call` | `params` is `{"name": "<tool>", "arguments": {...}}`; the result is below |

Other requests need not come after `initialize`.

A tool call runs the tool's command and answers
`{"content": [{"type": "text", "text": "<output>"}], "structuredContent": <answer>, "isError": <boolean>}`:

- `text` is what the command prints on standard output, followed, when it
  exits 1 or 2, by what it prints on standard error, with the last newline
  removed.
- `structuredContent` is the body of the last answer the board gave, a
  refusal's included; it is left out when the board gave none.
- `isError` is true when the command exits 1 or 2 (a refusal, a missing
  variable, an unreachable board), false when it exits 0 or 3.

A message the server cannot take is answered with
`{"jsonrpc": "2.0", "id": <id or null>, "error": {"code": <code>, "message": "<text>"}}`,
and the server goes on reading:

| Problem | `code` |
|---|---|
| The line is not JSON; `id` is null | -32700 |
| Any other message that is neither a request nor a notification; `id` is null when it has none | -32600 |
| A request with an unknown method | -32601 |
| A call of an unknown tool, or `arguments` its input schema or the further rules of the MCP tools do not allow | -32602 |

## EN-304  MCP tools
Uses: C-301, C-302, C-303, C-304, C-305, C-306, C-308, C-310, C-311, C-314, C-315, C-316, C-318

Each tool runs one client command. An argument `a_b` becomes the option
`--a-b`; a boolean that is true becomes the option without a value; an absent
argument gives no option. The tools never pass `--wait` or `--json`; waiting is
done only with the `wait` command, outside MCP. Arguments are strings unless
the table says otherwise; `*` marks the required ones.

| Tool | Runs | Arguments |
|---|---|---|
| `fig_whoami` | `whoami` | `packet` (boolean) |
| `fig_claim` | `claim` | `target` |
| `fig_item` | `show <id>` | `id`* |
| `fig_submit` | `submit` | `target`, `commit`, `note`, `dispute` |
| `fig_ask` | `ask` | `question`, `options` (array), `recommended`, `flip`, `target`, `blocking` (boolean), `card` (integer) |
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

`inputSchema` is `{"type": "object", "properties": {...}, "required": [<the * arguments>], "additionalProperties": false}`.
Each property has its `type` (`string`, `integer` or `boolean`), an `enum` of
the values the table lists, and, for an integer, `"minimum": 1`. The property
`options` is:

```
{"type": "array", "minItems": 2, "maxItems": 4,
 "items": {"type": "object", "properties": {"key": {"type": "string"}, "label": {"type": "string"}},
           "required": ["key", "label"], "additionalProperties": false}}
```

Each entry is passed as `--option <key>=<label>`.

A further rule the schema does not hold: `fig_ask` takes either `card` alone,
to read that card, or `question`, `options` and `recommended` without `card`.
Arguments that break it are refused like those the schema refuses.

Relative paths in `spec` are taken from the server's current directory.
