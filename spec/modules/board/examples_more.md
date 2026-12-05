# board: examples for the board's tokens, stopping sessions and the overview

## E-866  A new runner token replaces the one of the environment
Checks: C-242
Uses: G-41, G-50

Given a fresh board whose environment sets the runner token R0
When the owner posts `/api/tokens` with `{"role": "runner"}` at 10:00 and gets the token R1
Then the answer is 201 with `role` `runner` and a `token` of `fig_` followed by 40 lower-case letters and digits
And R1 reads `/api/judge/queue` with 200, and R0 is refused with 401 `UNAUTHORIZED`
And `/api/tokens` lists `runner` with `source` `board` and `made_at` `2026-12-03T10:00:00Z`, and does not contain R1
And `main`'s `/api/activity` starts with an entry of kind `token_made`, `target` null and text `New runner token.`

## E-867  A board without a launcher token gets one
Checks: C-242
Uses: G-41

Given a board started without `FIG_LAUNCHER_TOKEN`
When the owner reads `/api/tokens`, posts `/api/tokens` with `{"role": "launcher"}` and gets the token L1, and reads `/api/tokens` again
Then the first answer is `{"tokens": [{"role": "owner", "source": "environment", "made_at": null}, {"role": "runner", "source": "environment", "made_at": null}, {"role": "launcher", "source": "none", "made_at": null}]}`
And L1 reads `/api/launch` with 200
And the last answer lists `launcher` with `source` `board`

## E-868  The last token made is the only one, also after a restart
Checks: C-242
Uses: G-41

Given a board started with `fig board serve` on a `FIG_DB` file, whose environment sets the runner token R0, and the owner made the runner tokens R1 and then R2
When the board is stopped and started again with the same environment and `FIG_DB`
Then R2 reads `/api/judge/queue` with 200, and R1 and R0 are refused with 401 `UNAUTHORIZED`

## E-869  Token requests that are refused
Checks: C-242
Uses: G-41

Given a fresh board
When the owner posts `/api/tokens` with `{"role": "owner"}`, with `{"role": "worker"}` and with `{}`; `main`'s author token posts `/api/tokens` with `{"role": "runner"}`; and the runner reads `/api/tokens`
Then the answers are 400 `BAD_REQUEST` three times and 403 `FORBIDDEN` twice
And `/api/tokens` still lists `runner` with `source` `environment`

## E-870  Asking a session to stop
Checks: C-243
Uses: G-44, G-50

Given `cafe` has the shop spec published, and at 09:00 the launcher posted `/api/sessions` with `{"project": "cafe", "vendor": "anthropic"}` and got session 1, with worker `claude-1`
When the owner posts `/api/sessions/1/stop` at 10:00 and again at 10:05
Then both answers are 200 with a session with `stop_requested_at` `2026-12-03T10:00:00Z` and `ended_at` null
And `cafe`'s `/api/activity?kind=stop_requested` lists one entry, with `target` null and text `The owner asked claude-1 to stop.`

## E-871  Stops that are refused
Checks: C-243
Uses: G-44

Given the launcher posted `/api/sessions` twice with `{"project": "cafe", "vendor": "anthropic"}` and got sessions 1 and 2, then posted `/api/sessions/1/end` with `{"exit_code": 0, "tail": null}`
When the owner stops session 1; stops session 9; the launcher stops session 2; and `cafe`'s worker token stops session 2
Then the answers are 409 `SESSION_ENDED`, 404 `UNKNOWN_SESSION`, 403 `FORBIDDEN` and 403 `FORBIDDEN`
And session 2 has `stop_requested_at` null

## E-872  The launcher is told which sessions to stop
Checks: C-221
Uses: G-44

Given `cafe` has `launch` true and the shop spec published, the connection `claude` is set, and the launcher started sessions 1 and 2 of `cafe` for `anthropic`
When the owner stops session 2 and the launcher reads `/api/launch`, then the launcher ends session 2 and reads it again
Then the first answer has `stop` `[2]` and the second has `stop` `[]`

## E-873  A session to stop is listed even when its project is not
Checks: C-221
Uses: G-44

Given `cafe` has `launch` true and the shop spec published, the connection `claude` is set, and the launcher started session 1 of `cafe` for `anthropic`
When the owner stops session 1, pauses `cafe`, and the launcher reads `/api/launch`
Then the answer is `{"projects": [], "stop": [1]}`

## E-874  Ending a stopped session frees its work
Checks: C-222
Uses: G-44

Given `cafe` has the shop spec published, the launcher started session 1 of `cafe` for `anthropic`, and its token claimed as worker `claude-1` with vendor `anthropic` and got `C-1.test`
When the owner stops session 1 and the launcher ends it with `exit_code` null
Then `cafe`'s `C-1.test` is `ready` with `worker` null and `attempts` 0
And `cafe`'s `/api/status` has a `recent` entry of kind `expired` with `target` `C-1.test`

## E-875  A stop does not spend an attempt
Checks: C-222
Uses: G-44, G-43

Given `cafe` has the shop spec published, and the launcher started session 1 of `cafe` for `anthropic`, whose worker `claude-1` claimed `C-1.test`, handed it in with a good commit ID, got a fail from the runner and claimed `C-1.test` again
When the owner stops session 1 and the launcher ends it
Then `cafe`'s `C-1.test` is `ready` with `attempts` 1

## E-876  Ending a session nobody stopped keeps its claim
Checks: C-222
Uses: G-44

Given `cafe` has the shop spec published, and the launcher started session 1 of `cafe` for `anthropic`, whose worker `claude-1` claimed `C-1.test`
When the launcher ends session 1 with `exit_code` 0
Then `cafe`'s `C-1.test` is still `claimed` with `worker` `claude-1`

## E-877  A stopped session's question still waits for the owner
Checks: C-222
Uses: G-44, G-42

Given `cafe` has the shop spec published, and the launcher started session 1 of `cafe` for `anthropic`, whose worker `claude-1` claimed `C-1.test` and asked a blocking simple question about it
When the owner stops session 1 and the launcher ends it
Then `cafe`'s `C-1.test` is still `waiting`

## E-878  The overview counts running sessions
Checks: C-241
Uses: G-44

Given the board has the project `cafe` with the shop spec published; the launcher started session 1 of `cafe` for `anthropic` and session 2 of `cafe` for `openai` and ended session 2; and the owner opened a step-back review R in `cafe` and the launcher started session 3 of `cafe` for `anthropic` with `review` R
When the owner reads `/api/overview`
Then `cafe` has `sessions_running` 2 and `main` has `sessions_running` 0

## E-879  The overview counts proposals to decide
Checks: C-241
Uses: G-41

Given the shop spec is published in `main`, the owner opened a step-back review R in `main`, and the overseer took R and added two proposals of kind `spec` to it
When the owner accepts the first proposal and reads `/api/overview`
Then `main` has `proposals_open` 1, and `cafe` has `proposals_open` 0

## E-880  The overview shows a draft waiting
Checks: C-241
Uses: G-41

Given the board has the project `cafe`, and `cafe`'s author saved the shop spec as a draft with `POST /api/drafts`
When the owner reads `/api/overview`
Then `cafe` has `draft` true and `main` has `draft` false

## E-1100  The first unfinished journey's targets come first
Checks: C-202
Uses: G-41, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2`, published in `main`
When `ann`, `amy`, `oz` and `gem` each claim without naming a target, in that order
Then `ann` gets `J-1.test`, `amy` gets `C-1.test`, `oz` gets `S-1.test` and `gem` gets `J-2.test`

## E-1101  Builds of the first unfinished journey before other builds
Checks: C-202
Uses: G-41, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2` is published; `ann` verified `J-1.test`, `J-2.test`, `C-1.test`, `C-2.test` and `S-1.test`; and `oz` verified `C-1.build`
When `oz` claims without naming a target
Then `oz` gets `S-1.build`, although `C-2.build` is also `ready`

## E-1102  A journey whose test passes is unfinished until its items are verified
Checks: C-202
Uses: G-41, G-49, G-43

Given the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2` is published; `ann` verified `J-1.test`; and the runner posted `/api/journey-runs` with `{"journey": "J-1", "commit": <a good commit ID>, "result": "pass", "report": "ok"}`
When `amy` claims without naming a target
Then `amy` gets `C-1.test`, although `J-2.test` is `ready`

## E-1105  A journey that is done is passed over
Checks: C-202
Uses: G-41, G-49, G-43

Given the shop spec where `J-1` holds a flow of one step whose `Item` is `C-2` and `J-2` holds the shop flow is published; `ann` verified `J-1.test`, `C-1.test` and `C-2.test`; `oz` verified `C-1.build` and `C-2.build`; and the runner posted a `pass` run of `J-1` with a good commit ID
When `amy` claims without naming a target
Then `amy` gets `J-2.test`, although `S-1.test` is `ready`

## E-1103  The front of the queue still comes first
Checks: C-202
Uses: G-41, G-49

Given the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2` is published, and the owner moved `C-2.test` to the front
When `ann` claims without naming a target
Then `ann` gets `C-2.test`

## E-1104  Journeys done in the overview
Checks: C-241
Uses: G-41, G-49, G-43

Given the board has the project `cafe` with nothing published; in `main` the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2` is published; `ann` verified `J-2.test`, `C-1.test` and `C-2.test`; `oz` verified `C-1.build` and `C-2.build`; and the runner posted a `pass` run of `J-2` with a good commit ID
When the owner reads `/api/overview`
Then `main` has `journeys_total` 2 and `journeys_done` 1
And `cafe` has `journeys_total` 0 and `journeys_done` 0

## E-1106  A new branch forgets the base
Checks: C-216
Uses: G-41

Given the project `cafe` has the shop spec published and `ann` verified `C-1.test` in it, so `cafe`'s `base` is the commit `ann` handed in
When the owner changes `cafe` with `name` `Cafe`, and then with `branch` `dev`
Then the first answer's project still has that `base`, and the second's has `base` null
