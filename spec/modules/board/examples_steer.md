# board: examples for steering, settings and notifications

## G-51  Receivers in steering examples
Uses: G-40, G-41, G-50

The cast of G-40 and G-41 is used, with the
clock of G-50. "The launcher" is a request made with the
board's launcher token. "A receiver" is an HTTP server the test runs on the
board's machine at an address such as `http://127.0.0.1:8765/n`; it records
every request it gets and answers 200 unless the example says otherwise. "Ntfy
is set to a receiver" means the owner set the channel `ntfy` to that address.
`main`'s name is `main`.

## E-825  Pausing and resuming a project
Checks: C-228
Uses: G-51

Given a fresh board
When the owner pauses `main`, pauses it again, and then resumes it
Then the first two answers are 200 with a project with `paused` true, and the third has `paused` false
And `/api/activity` lists two entries: `continued` and then `paused`

## E-826  Work already held goes on while paused
Checks: C-228
Uses: G-51

Given the shop spec is published, `ann` posted `/api/claims` with `{"worker": "ann", "vendor": "anthropic", "target": "C-1.test"}` using the worker token, and the owner then paused `main`
When `ann` posts the same claim again, and then posts `/api/submissions` with `{"worker": "ann", "target": "C-1.test", "commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}` using the worker token
Then the claim answers 200 with a `target` whose `id` is `C-1.test` and `state` `claimed`
And the hand-in answers 200 with a `target` whose `state` is `submitted`
And after the owner resumes `main`, `oz` posting `/api/claims` with `{"worker": "oz", "vendor": "openai"}` using the worker token gets a `target` whose `id` is `C-2.test`

## E-827  Moving targets to the front
Checks: C-228
Uses: G-51

Given the shop spec is published
When the owner moves `S-1.test` to the front and then `C-2.test`
Then the second answer is `{"targets": ["C-2.test", "S-1.test"]}`
And a worker token reading `/api/front` gets the same list
And `/api/activity?kind=fronted` lists two entries, the first with `target` `C-2.test`
And after `ann` posts `/api/claims` with `{"worker": "ann", "vendor": "anthropic"}` using the worker token and gets a `target` whose `id` is `C-2.test`, `/api/front` answers `{"targets": ["S-1.test"]}`

## E-828  Moves that are refused
Checks: C-228
Uses: G-51

Given the shop spec is published and `ann` posted `/api/claims` with `{"worker": "ann", "vendor": "anthropic", "target": "C-1.test"}` using the worker token
When the owner moves `C-1.test` to the front; moves `C-9.test`; a worker token moves `C-2.test`; the owner pauses `tea`; and the author pauses `main`
Then the answers are 409 `NOT_READY`, 404 `UNKNOWN_TARGET`, 403 `FORBIDDEN`, 404 `UNKNOWN_PROJECT` and 403 `FORBIDDEN`
And `/api/front` answers `{"targets": []}`

## E-829  A paused project hands out no new work
Checks: C-202
Uses: G-51

Given the shop spec is published and the owner paused `main`
When `ann` claims without naming a target, and then claims `C-1.test` by name
Then both answers are 200 `{"target": null, "in_progress": 0, "paused": true}`
And after the owner resumes `main`, `ann`'s claim returns `C-1.test`
And on a fresh board the nothing-to-claim answer has `paused` false

## E-830  Targets at the front are taken first
Checks: C-202
Uses: G-51

Given `ann` verified `C-1.test`, and the owner moved `S-1.test` and then `C-1.build` to the front
When `amy` claims without naming a target, and then `oz` claims without naming a target
Then `amy` gets `S-1.test`, as the claim rule refuses her `C-1.build`
And `oz` gets `C-1.build`
And `/api/front` answers `{"targets": []}`

## E-831  A target at the front waits there until it is ready
Checks: C-202
Uses: G-51

Given the shop spec is published and the owner moved `S-1.build` to the front while it was `blocked`
When `ann` verifies `C-1.test`, `C-2.test` and `S-1.test`, `oz` verifies `C-1.build`, and `gem` claims without naming a target
Then `gem` gets `S-1.build`, although `C-2.build` is also `ready`

## E-832  The launcher skips a paused project
Checks: C-221
Uses: G-51

Given `cafe` has `launch` true and the shop spec published, and the connection `claude` is set
When the owner pauses `cafe` and the launcher reads `/api/launch`, then the owner resumes `cafe` and the launcher reads it again
Then the first answer is `{"projects": []}` and the second lists `cafe`

## E-833  Each vendor's limit is shared by all projects
Checks: C-221
Uses: G-51

Given `main` and `cafe` have `launch` true, a repository and the shop spec published; the connections `claude` and `codex` are set; the owner set `limits` to `{"anthropic": 2, "openai": 1}`; and the launcher started a session of `main` for `anthropic`
When the launcher reads `/api/launch`
Then `main` lists `anthropic` with `running` 1 and `limit` 2, and `openai` with `running` 0 and `limit` 1
And `cafe` lists `anthropic` with `running` 0 and `limit` 1, and `openai` with `limit` 1
And each project has `reviews` `[]`

## E-834  Open step-back reviews are listed for the launcher
Checks: C-221
Uses: G-51

Given `cafe` has `launch` true and the shop spec published, and the connection `claude` is set
When the owner opens a step-back review R in `cafe` and the launcher reads `/api/launch`, then `cafe`'s overseer takes R and the launcher reads it again
Then the first answer gives `cafe` `reviews` `[R]` and the second gives `reviews` `[]`
And after the launcher starts a session of `cafe` for `anthropic` with `review` R, `cafe`'s `anthropic` still has `running` 0 and `limit` 1

## E-835  A session started for a review
Checks: C-222
Uses: G-51

Given the owner opened a step-back review R in `cafe`
When the launcher starts a session of `cafe` for `anthropic` with `review` R, then one without `review`, then one with `review` 999
Then the first answer is 201 with a session whose `review` is R, the second has `review` null, and the third is 404 `UNKNOWN_REVIEW`

## E-836  A verdict carries its code and timing
Checks: C-205
Uses: G-51

Given `ann` handed in `C-1.test` at 10:00
When the runner records a fail at 10:09 with `code` `TESTS_FAILED` and `timing` `{"setup_seconds": 40, "checks_seconds": 12, "tests_seconds": 95}`
Then the answer's `submission` has `status` `failed`, that `code` and `timing`, and `judged_at` `2026-12-03T10:09:00Z`
And when `ann` claims `C-1.test` and hands it in again and the runner records a pass without `code` and `timing`, the answer's `submission` has both null

## E-837  Codes and timing in the wrong form
Checks: C-205
Uses: G-51

Given `ann` handed in `C-1.test`
When the runner records a fail with `code` `tests failed`; with `timing` missing `tests_seconds`; and with `setup_seconds` -1
Then each answer is 400 `BAD_REQUEST` and `C-1.test` is still `submitted`

## E-838  The default owner settings
Checks: C-229
Uses: G-51

Given a fresh board
When the owner reads `/api/settings`
Then the answer is 200 `{"settings": {"limits": {"anthropic": 1, "openai": 1}, "channels": {"ntfy": {"set": false, "updated_at": null}, "slack": {"set": false, "updated_at": null}}, "events": ["card", "journey", "project", "judge_quiet", "proposals"], "fig_project": null, "review_slowdown": 30}}`

## E-839  Changing owner settings
Checks: C-229
Uses: G-51

Given a board with the project `cafe`
When the owner changes the settings with `limits` `{"anthropic": 3}`, `events` `["project", "card"]` and `review_slowdown` 50, and then with `fig_project` `cafe`
Then the last answer has `limits` `{"anthropic": 3, "openai": 1}`, `events` `["card", "project"]`, `review_slowdown` 50 and `fig_project` `cafe`

## E-840  Settings that are refused
Checks: C-229
Uses: G-51

Given a fresh board
When the owner changes the settings with `limits` `{"anthropic": 11}`; `limits` `{"google": 1}`; `events` `["card", "card"]`; `events` `["email"]`; `review_slowdown` 9; `channels` `{}`; and `fig_project` `tea`; and `main`'s overseer token reads `/api/settings`
Then the answers are 400 `BAD_REQUEST` six times, 404 `UNKNOWN_PROJECT` and 403 `FORBIDDEN`
And the owner's settings are still the defaults

## E-841  A channel's address is kept and never shown
Checks: C-229
Uses: G-51

Given a fresh board
When the owner sets `ntfy` to `https://ntfy.sh/fig-7f3k` at 10:00; sets `email` to the same; sets `slack` to `ftp://hooks.example.com/x`; sets `slack` to `http://hooks.example.com/x`; and removes `ntfy` at 10:05
Then the first answer has `ntfy` `{"set": true, "updated_at": "2026-12-03T10:00:00Z"}` and does not contain `fig-7f3k`
And the next three are 404 `UNKNOWN_CHANNEL`, 400 `BAD_REQUEST` and 400 `BAD_REQUEST`
And the last has `ntfy` `{"set": false, "updated_at": "2026-12-03T10:05:00Z"}`

## E-842  A question is sent to the owner's phone
Checks: C-230
Uses: G-51

Given the shop spec is published, ntfy is set to a receiver and `ann` holds `C-1.test`
When `ann` asks a blocking simple question about `C-1.test`, which is card 1
Then within 10 seconds the receiver gets one `POST` with body `Card 1 needs you: Which fee applies to gift orders?` and header `Title: fig · main`
And `/api/activity?kind=notified` lists one entry with text `Notified ntfy of card.` and `target` `C-1.test`

## E-843  An escalation is sent to Slack
Checks: C-230
Uses: G-51

Given the shop spec is published, slack is set to a receiver and `ann` holds `C-1.test`
When `ann` disputes `C-1.test` with a dispute text, which opens card 1
Then within 10 seconds the receiver gets one `POST` whose JSON body is `{"text": "fig · main: Card 1 needs you: ann says C-1.test cannot be completed as specified."}`

## E-844  Only the chosen events are sent
Checks: C-230
Uses: G-51

Given the shop spec is published, ntfy is set to a receiver, the owner set `events` to `["journey"]` and `ann` holds `C-1.test`
When `ann` asks a blocking simple question about `C-1.test` and 15 seconds pass
Then the receiver got nothing and `/api/activity?kind=notified` has no entries

## E-845  A journey done and the whole project verified
Checks: C-230
Uses: G-51, G-49, G-43

Given the shop spec where `J-1` holds the shop flow and `J-2` holds a flow of one step whose `Item` is `C-2` is published, and ntfy is set to a receiver; `ann` verified `J-1.test`, `J-2.test`, `C-1.test`, `C-2.test` and `S-1.test`; and `oz` verified `C-1.build` and `S-1.build`, after which the receiver had got nothing
When the runner posts `/api/journey-runs` with `{"journey": "J-1", "commit": <a good commit ID>, "result": "pass", "report": "ok"}`
Then within 10 seconds the receiver gets one post, with the body `J-1 is done: it works end to end.`
And after `oz` verifies `C-2.build`, it gets one more post, with the body `Every target is verified.`
And after the runner posts a `pass` run of `J-2` with a good commit ID, it gets one more post, with the body `J-2 is done: it works end to end.`

## E-846  The judge goes quiet once per spell
Checks: C-230
Uses: G-51

Given ntfy is set to a receiver and `ann` handed in `C-1.test` at 10:00, and the runner has never checked in
When the owner reads `/api/status` at 10:05, at 10:11 and at 10:12; the runner reads the queue at 10:13 without recording a verdict; and the owner reads `/api/status` at 10:30
Then the receiver gets the body `Handed-in work is waiting and the judge is not running.` after the read at 10:11 and again after the read at 10:30, and no other post

## E-847  A post that fails is not tried again
Checks: C-230
Uses: G-51

Given ntfy is set to a receiver that answers 500, and `ann` holds `C-1.test`
When `ann` asks a simple question about `C-1.test` and 30 seconds pass
Then the receiver got exactly one request
And `/api/activity?kind=notify_failed` lists one entry with text `Could not notify ntfy of card.`

## E-848  A review with proposals is sent
Checks: C-230
Uses: G-51

Given ntfy is set to a receiver, and the owner opened a step-back review R in `main` and `main`'s overseer took it
When the overseer adds one proposal to R and finishes R, and the owner then opens a review Q that the overseer takes and finishes without proposals
Then the receiver gets one post, with body `Step-back review R is done: 1 proposal to decide.`

## E-849  The console's addresses need no token
Checks: C-212
Uses: G-51

Given a fresh board
When `/p/main/work`, `/inbox` and `/` are read without a token
Then each answer is 200 with content type `text/html` and the same body
And `/healthz` still answers `{"ok": true}`
