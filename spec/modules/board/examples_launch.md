# board: examples for connections and launched sessions

## G-44  The launcher token in board examples
Uses: G-41

The cast of G-41 is used. "The launcher" is a request made
with the board's launcher token; every board in these examples has one.

## E-719  A connection is never shown to the owner
Checks: C-220
Uses: G-44

Given a fresh board
When the owner saves the connection `claude` with value `sk-ant-oat01-abc`
Then the owner's list of connections holds `claude` with `set` true and an `updated_at`, then `codex` and `github` with `set` false and `updated_at` null, and none has a `value`
And no answer to the owner's token contains `sk-ant-oat01-abc`
And the launcher's list holds `claude` with `value` `sk-ant-oat01-abc` and `codex` with `value` null

## E-720  Removing a connection and refusals
Checks: C-220
Uses: G-44

Given the connection `claude` is set
When the owner removes `claude`; the launcher removes `codex`; the owner saves `gitlab`; the owner saves `github` with an empty value; and `main`'s worker token lists connections
Then the first answer is 200 with `claude` `set` false; then 403 `FORBIDDEN`, 404 `UNKNOWN_CONNECTION`, 400 `BAD_REQUEST` and 403 `FORBIDDEN`

## E-721  The launcher saves a refreshed login
Checks: C-220
Uses: G-44

Given the connection `codex` is set to `{"tokens": 1}`
When 10 minutes pass and the launcher saves `codex` as `{"tokens": 2}`
Then the launcher's list holds `codex` with that value, and the owner's list shows `codex` with an `updated_at` 10 minutes later than before

## E-722  What there is to start
Checks: C-221
Uses: G-44

Given `main` has `launch` false and the shop spec published; `cafe` has `launch` true and the shop spec published; and only the connection `claude` is set
When the launcher reads `/api/launch`
Then it lists only `cafe`, with `repo` `https://github.com/acme/cafe`, `branch` `main`, and one vendor: `anthropic` with `claimable` 3, `running` 0 and `limit` 1, and `reviews` `[]`

## E-723  What a vendor could claim follows the claim rule
Checks: C-221
Uses: G-44

Given `cafe` has `launch` true, the shop spec published and `C-1.test` verified by `ann`, and the connections `claude` and `codex` are set
When the launcher reads `/api/launch`
Then `cafe` lists `anthropic` with `claimable` 2 and `openai` with `claimable` 3
And after the launcher starts a session of `cafe` for `anthropic`, `anthropic` has `running` 1

## E-724  A project without a repository is not listed
Checks: C-221
Uses: G-44

Given `cafe` has `launch` true and `repo` null, and the connection `claude` is set
When the launcher reads `/api/launch`
Then the answer is `{"projects": []}`

## E-725  A session has a worker of its own
Checks: C-222
Uses: G-44

Given `cafe` has the shop spec published
When the launcher starts a session of `cafe` for `anthropic`
Then the answer is 201 with session `id` 1, `worker` `claude-1`, `ended_at` null and `ends_at` 3 hours after `started_at`, and a token
And the token claims as worker `claude-1` with vendor `anthropic` and gets `C-1.test` of `cafe`
And `cafe`'s status's `recent` starts with an entry of kind `started`

## E-726  A session token acts only as its worker
Checks: C-222
Uses: G-44

Given the launcher started session 1 of `cafe` for `anthropic`
When its token claims as worker `ann` with vendor `anthropic`, and as worker `claude-1` with vendor `openai`
Then both answers are 403 `FORBIDDEN`

## E-727  Ending a session
Checks: C-222
Uses: G-44

Given the launcher started session 1 of `cafe` for `openai` and set its `sandbox` to `sb-1`
When the launcher ends it with `exit_code` 0 and a `tail` of 5000 characters
Then the session has `sandbox` `sb-1`, `exit_code` 0, an `ended_at`, and a `tail` of the last 4000 of those characters
And its token is refused with 401 `UNAUTHORIZED`, and ending it again is 409 `INVALID_STATE`
And `cafe`'s status's `recent` starts with an entry of kind `ended`

## E-728  A session's time runs out
Checks: C-222
Uses: G-44

Given the launcher started a session of `cafe` for `anthropic` with `hours` 1
When 61 minutes pass
Then its token is refused with 401 `UNAUTHORIZED` and `/api/sessions?running=true` lists no session, while `/api/sessions` lists it with `ended_at` null

## E-729  Sessions that are refused
Checks: C-222
Uses: G-44

Given a board with the project `cafe`
When the launcher starts a session of `cafe` for `google`; of `cafe` for `anthropic` with `hours` 13; of `tea` for `anthropic`; the owner starts a session; and the launcher changes session 9
Then the answers are 400 `BAD_REQUEST`, 400 `BAD_REQUEST`, 404 `UNKNOWN_PROJECT`, 403 `FORBIDDEN` and 404 `UNKNOWN_SESSION`
