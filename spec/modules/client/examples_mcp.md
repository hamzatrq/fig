# client: examples for the MCP server

## G-58  An MCP session
Uses: G-48, G-40, G-42

The examples use the shop spec and the cast of G-40. "An MCP
session for `ann`" is `fig mcp` started with `FIG_BOARD_URL` set to a running
board, `FIG_TOKEN` set to the worker token, `FIG_WORKER` `ann` and `FIG_VENDOR`
`anthropic`; "an MCP overseer session" has the overseer token of the first
project instead and no `FIG_WORKER` or `FIG_VENDOR`. "Sends" means writes one
line to the server's standard input; "the answer" is the next line on its
standard output. "Calls T with A" sends
`{"jsonrpc": "2.0", "id": <n>, "method": "tools/call", "params": {"name": "T", "arguments": A}}`.
"A simple question" is G-42.

## E-900  Starting a conversation
Checks: C-312
Uses: G-58

Given an MCP session for `ann`
When the test sends `{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}`
Then the answer has `jsonrpc` `"2.0"`, `id` 1 and a `result` with `protocolVersion` `2025-06-18`, `capabilities` `{"tools": {}}` and `serverInfo.name` `fig`
And after it sends `{"jsonrpc": "2.0", "method": "notifications/initialized"}` and then `{"jsonrpc": "2.0", "id": 2, "method": "ping"}`, the next line is `{"jsonrpc": "2.0", "id": 2, "result": {}}`
And when standard input is closed the server exits 0

## E-901  The list of tools
Checks: C-312
Uses: G-58

Given an MCP session for `ann`
When the test sends `{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}`
Then `result.tools` holds 17 tools named, in order, `fig_whoami`, `fig_claim`, `fig_item`, `fig_submit`, `fig_ask`, `fig_status`, `fig_feedback`, `fig_retro`, `fig_report`, `fig_publish`, `fig_draft`, `fig_inbox`, `fig_draft_answer`, `fig_answer`, `fig_review_take`, `fig_propose` and `fig_review_finish`
And each has a `description` and an `inputSchema` of `type` `object` with `additionalProperties` false
And the schema of `fig_item` requires `id`; in that of `fig_review_take` the property `review` has `type` `integer` and `minimum` 1; in that of `fig_ask` the property `options` has `type` `array`, `minItems` 2 and `maxItems` 4, and its `items` require `key` and `label`

## E-902  Claiming through a tool
Checks: C-312
Uses: G-58

Given a running board with the shop spec published and an MCP session for `ann`
When the test calls `fig_claim` with `{}`
Then `result.isError` is false and the first line of `result.content[0].text` is `# C-1.test (test) attempt 1 of 3, state claimed`
And `result.structuredContent` has the keys `target`, `packet`, `reminder` and `feedback`, and `target.id` is `C-1.test`

## E-903  Nothing to claim is a result, not an error
Checks: C-312
Uses: G-58

Given a running fresh board and an MCP session for `ann`
When the test calls `fig_claim` with `{}`
Then `result.content[0].text` is `nothing to claim`, `result.isError` is false and `result.structuredContent` is `{"target": null, "in_progress": 0, "paused": false}`

## E-904  A refusal from the board
Checks: C-312
Uses: G-58

Given `ann` holds `C-1.test` and an MCP session for `oz` (vendor `openai`)
When the test calls `fig_submit` with `{"target": "C-1.test", "commit": "<40 hex characters>"}`
Then `result.isError` is true, `result.content[0].text` starts with `error: NOT_YOUR_CLAIM:` and `result.structuredContent.error` is `NOT_YOUR_CLAIM`
And a `ping` sent afterwards is answered

## E-905  Missing configuration shows up per call
Checks: C-312
Uses: G-58

Given `fig mcp` started with no fig variable set and `FIG_CONFIG` naming a file that does not exist
When the test sends `initialize` and then calls `fig_status` with `{}`
Then `initialize` is answered as usual
And the call's `result.isError` is true, `result.content[0].text` is `error: CONFIG: FIG_BOARD_URL is not set` and `result` has no `structuredContent`

## E-906  Messages the server cannot take
Checks: C-312
Uses: G-58

Given an MCP session for `ann`
When the test sends, one after the other, the line `{oops`; the line `{"jsonrpc": "2.0"}`; `{"jsonrpc": "2.0", "id": 2, "method": "resources/list"}`; a call of `fig_nope` with `{}` as `id` 3; a call of `fig_item` with `{}` as `id` 4; and a call of `fig_review_take` with `{"review": 0}` as `id` 5
Then the answers have `error.code` -32700 with `id` null, -32600 with `id` null, -32601 with `id` 2, and -32602 with `id` 3, 4 and 5
And a `ping` sent afterwards is answered

## E-907  A spec with findings through a tool
Checks: C-312
Uses: G-58

Given a running fresh board and an MCP overseer session started in a directory whose `spec` holds the shop spec with `EN-9` added to the `Uses` of `C-1`
When the test calls `fig_publish` with `{"revision": "r1"}`
Then `result.isError` is true and `result.structuredContent.error` is `SPEC_INVALID`
And `result.content[0].text` has a line containing ` DANGLING_LINK C-1 ` and ends with the line `findings: 1`

## E-908  Feedback through a tool
Checks: C-312
Uses: G-58

Given a running board with the shop spec published and an MCP session for `ann`
When the test calls `fig_feedback` with `{"about": "setup", "text": "pytest is missing in the sandbox"}`
Then `result.content[0].text` is `saved feedback 1`, `result.isError` is false, and `result.structuredContent.feedback` has `about` `setup` and `worker` `ann`

## E-909  Asking and drafting through tools
Checks: C-312
Uses: G-58

Given `ann` holds `C-1.test`, an MCP session for `ann` and an MCP overseer session
When `ann`'s server is called with `fig_ask` and `{"question": "Which fee applies to gift orders?", "options": [{"key": "a", "label": "Standard fee"}, {"key": "b", "label": "No fee"}], "recommended": "a"}`
And the overseer's server is called with `fig_draft_answer` and `{"card": 1, "option": "b", "reasoning": "Gifts were free before."}`
Then the first text is `card 1 open` and the second `drafted card 1: No fee`
And a call of `fig_ask` with `{"card": 1, "question": "Again?"}` is answered with `error.code` -32602
