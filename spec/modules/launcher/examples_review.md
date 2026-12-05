# launcher: examples for limits and review sessions

## G-61  The review examples' setting
Uses: G-47

The examples use the setting of G-47: `cafe` has `launch`
true, its `repo` is the `file://` address of a copy of the shop repository, the
shop spec is published in it, and stand-ins for `claude` and `codex` record
their arguments. "The launcher runs" means `fig launch --workdir W --once` with
the launcher token, `W` an empty directory. The owner sets a vendor's limit
with `PATCH /api/settings`; unless an example says otherwise it is 1 for both
vendors.

## E-614  No more sessions than there is work
Checks: C-601
Uses: G-61

Given the connection `claude` is set, the owner set the `anthropic` limit to 3, every target of `cafe` is `verified` except `S-1.test`, which is `ready`, and `S-1.build`, which is `blocked`, and the `claude` stand-in keeps running
When the launcher runs two rounds
Then it prints `started claude-1 for cafe` in the first and nothing in the second

## E-615  A limit of 0 starts nothing
Checks: C-601
Uses: G-61

Given the connection `claude` is set and the owner set the `anthropic` limit to 0
When the launcher runs
Then it prints nothing, exits 0, and the fake service made no sandbox

## E-616  The limit holds across projects
Checks: C-601
Uses: G-61

Given the connection `claude` is set, the `anthropic` limit is 1, and `main` also has `launch` true, a copy of the shop repository as its `repo` and the shop spec published, so `GET /api/launch` lists `main` before `cafe`
When the launcher runs
Then it prints `started claude-1 for main` and nothing else
And the board has one running session

## E-617  The limit is the owner's to change
Checks: C-601
Uses: G-61

Given the connection `claude` is set, the `anthropic` limit is 1 and the `claude` stand-in keeps running, and the launcher ran one round that printed `started claude-1 for cafe`
When the owner sets the `anthropic` limit to 2 and the launcher runs again
Then it prints `started claude-2 for cafe`

## E-618  A review gets a session of its own
Checks: C-603
Uses: G-61

Given the connection `claude` is set, all of `cafe`'s targets are `verified`, and the owner opened a step-back review in `cafe`
When the launcher runs
Then it prints `started claude-1 for cafe review <the review's ID>`
And session 1 has that `review`, and its `ends_at` is 1 hour after its `started_at`
And the `claude` stand-in's arguments were `-p`, the reviewer's prompt with `<ID>` replaced by the review's ID, and `--dangerously-skip-permissions`

## E-619  One session per review
Checks: C-603
Uses: G-61

Given the connection `claude` is set, all of `cafe`'s targets are `verified`, the owner opened a step-back review in `cafe`, and the `claude` stand-in keeps running without taking the review
When the launcher runs two rounds
Then it prints `started claude-1 for cafe review <the review's ID>` in the first and nothing in the second

## E-620  Codex reviews when Claude is not connected
Checks: C-603
Uses: G-61

Given the connection `codex` is set and `claude` is not, all of `cafe`'s targets are `verified`, and the owner opened a step-back review in `cafe`
When the launcher runs
Then it prints `started codex-1 for cafe review <the review's ID>`
And the `codex` stand-in was run with `exec`, `--dangerously-bypass-approvals-and-sandbox` and the reviewer's prompt

## E-621  A review without any connection waits
Checks: C-603
Uses: G-61

Given neither `claude` nor `codex` is set and the owner opened a step-back review in `cafe`
When the launcher runs
Then it prints nothing and the fake service made no sandbox

## E-622  A review is started even at the limit
Checks: C-603
Uses: G-61

Given the connection `claude` is set, the `anthropic` limit is 1, the `claude` stand-in keeps running, the launcher ran one round that printed `started claude-1 for cafe`, and the owner then opened a step-back review in `cafe`
When the launcher runs again
Then it prints `started claude-2 for cafe review <the review's ID>` and nothing else

## E-1164  A reviewer is asked to trace the journeys
Checks: C-603
Uses: G-61

Given the connection `claude` is set, all of `cafe`'s targets are `verified`, and the owner opened a step-back review in `cafe`
When the launcher runs
Then the `claude` stand-in's prompt contains `Trace each journey in scope through the code along its flow and propose a fix for every place where the flow breaks.`
