# client: examples for the MCP server

The examples use the shop spec and the cast of the board module. "An MCP
session for `ann`" is `fig mcp` started with `FIG_BOARD_URL` set to a running
board, `FIG_TOKEN` set to the worker token, `FIG_WORKER` `ann` and `FIG_VENDOR`
`anthropic`; "an MCP overseer session" has the overseer token of the first
project instead and no `FIG_WORKER` or `FIG_VENDOR`. "Sends" means writes one
line to the server's standard input; "the answer" is the next line on its
standard output. "Calls T with A" sends
`{"jsonrpc": "2.0", "id": <n>, "method": "tools/call", "params": {"name": "T", "arguments": A}}`.
"A simple question" is the one of the board's card examples.

## E-900  Starting a conversation
Checks: C-312

Given an MCP session for `ann`
When the test sends `{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}`
Then the answer has `jsonrpc` `"2.0"`, `id` 1 and a `result` with `protocolVersion` `2025-06-18`, `capabilities` `{"tools": {}}` and `serverInfo.name` `fig`
And after it sends `{"jsonrpc": "2.0", "method": "notifications/initialized"}` and then `{"jsonrpc": "2.0", "id": 2, "method": "ping"}`, the next line is `{"jsonrpc": "2.0", "id": 2, "result": {}}`
And when standard input is closed the server exits 0

## E-901  The list of tools
Checks: C-312

Given an MCP session for `ann`
When the test sends `{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}`
Then `result.tools` holds 18 tools named, in order, `fig_whoami`, `fig_claim`, `fig_item`, `fig_submit`, `fig_ask`, `fig_status`, `fig_feedback`, `fig_retro`, `fig_report`, `fig_publish`, `fig_draft`, `fig_inbox`, `fig_draft_answer`, `fig_answer`, `fig_review_take`, `fig_propose`, `fig_review_finish` and `fig_wait`
And each has a `description` and an `inputSchema` of `type` `object`
And the schema of `fig_item` requires `id`, and in that of `fig_wait` the property `timeout` has `type` `integer` and `maximum` 300

## E-902  Claiming through a tool
Checks: C-312

Given a running board with the shop spec published and an MCP session for `ann`
When the test calls `fig_claim` with `{}`
Then `result.isError` is false and the first line of `result.content[0].text` is `# C-1.test (test) attempt 1 of 3, state claimed`
And `result.structuredContent` has the keys `target`, `packet`, `reminder` and `feedback`, and `target.id` is `C-1.test`

## E-903  Nothing to claim is a result, not an error
Checks: C-312

Given a running fresh board and an MCP session for `ann`
When the test calls `fig_claim` with `{}`
Then `result.content[0].text` is `nothing to claim`, `result.isError` is false and `result.structuredContent` is `{"target": null, "in_progress": 0, "paused": false}`

## E-904  A refusal from the board
Checks: C-312

Given `ann` holds `C-1.test` and an MCP session for `oz` (vendor `openai`)
When the test calls `fig_submit` with `{"target": "C-1.test", "commit": "<40 hex characters>"}`
Then `result.isError` is true, `result.content[0].text` starts with `error: NOT_YOUR_CLAIM:` and `result.structuredContent.error` is `NOT_YOUR_CLAIM`
And a `ping` sent afterwards is answered

## E-905  Missing configuration shows up per call
Checks: C-312

Given `fig mcp` started with no fig variable set and `FIG_CONFIG` naming a file that does not exist
When the test sends `initialize` and then calls `fig_status` with `{}`
Then `initialize` is answered as usual
And the call's `result.isError` is true, `result.content[0].text` is `error: CONFIG: FIG_BOARD_URL is not set` and `result` has no `structuredContent`

## E-906  Messages the server cannot take
Checks: C-312

Given an MCP session for `ann`
When the test sends, one after the other, the line `{oops`; `{"jsonrpc": "2.0", "id": 2, "method": "resources/list"}`; a call of `fig_nope` with `{}` as `id` 3; a call of `fig_item` with `{}` as `id` 4; and a call of `fig_wait` with `{"for": "work", "timeout": 301}` as `id` 5
Then the answers have `error.code` -32700 with `id` null, -32601 with `id` 2, and -32602 with `id` 3, 4 and 5
And a `ping` sent afterwards is answered

## E-907  Waiting for an answer through a tool
Checks: C-312

Given `ann` asked a blocking simple question about `C-1.test`, which became card 1, and an MCP session for `ann`
When the test calls `fig_wait` with `{"for": "answer:1"}` and the owner answers `b` two seconds later
Then the call is answered with `result.content[0].text` `answer: b (No fee)` and `result.isError` false

## E-908  A wait through a tool runs out
Checks: C-312

Given a running fresh board and an MCP session for `ann`
When the test calls `fig_wait` with `{"for": "work", "timeout": 2}`
Then after about two seconds `result.content[0].text` is `timed out` and `result.isError` is false

## E-909  Asking and drafting through tools
Checks: C-312

Given `ann` holds `C-1.test`, an MCP session for `ann` and an MCP overseer session
When `ann`'s server is called with `fig_ask` and `{"question": "Which fee applies to gift orders?", "options": [{"key": "a", "label": "Standard fee"}, {"key": "b", "label": "No fee"}], "recommended": "a"}`
And the overseer's server is called with `fig_draft_answer` and `{"card": 1, "option": "b", "reasoning": "Gifts were free before."}`
Then the first text is `card 1 open` and the second `drafted card 1: No fee`
And a call of `fig_ask` with `{"card": 1, "question": "Again?"}` is answered with `error.code` -32602
