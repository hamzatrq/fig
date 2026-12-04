# launcher: examples for sessions the owner stops

## E-623  A stopped session is ended
Checks: C-602
Uses: G-47

Given the connection `claude` is set, the launcher started `claude-1` in an earlier round with a `claude` stand-in that prints `working` and keeps running, and the owner then asked to stop session 1
When the launcher runs
Then it prints `stopped claude-1` and exits 0
And the stand-in's command was stopped and the fake service destroyed its sandbox
And session 1 has an `ended_at`, `exit_code` null and a `tail` containing `working`

## E-624  The stopped worker's target goes back to ready
Checks: C-602
Uses: G-47

Given the connection `claude` is set, the launcher started `claude-1` in an earlier round with a `claude` stand-in that keeps running, `claude-1` claimed `C-1.test` with its session token, and the owner then asked to stop session 1
When the launcher runs
Then it prints `stopped claude-1`
And `C-1.test` is `ready` with `attempts` 0

## E-625  A sandbox that is already gone
Checks: C-602
Uses: G-47

Given the connection `claude` is set, the launcher started `claude-1` in an earlier round with a `claude` stand-in that keeps running, the fake service has since destroyed that sandbox on its own, and the owner then asked to stop session 1
When the launcher runs
Then it prints `stopped claude-1` and exits 0
And session 1 has an `ended_at` and `exit_code` null

## E-626  Stopping comes before starting
Checks: C-601
Uses: G-61

Given the connection `claude` is set, the `anthropic` limit is 1, the launcher started `claude-1` for `cafe` in an earlier round with a `claude` stand-in that keeps running, and the owner then asked to stop session 1
When the launcher runs
Then it prints `stopped claude-1` and then `started claude-2 for cafe`

## E-627  A stop asked while no launcher ran
Checks: C-602
Uses: G-47

Given one launcher started `claude-1` with a `claude` stand-in that keeps running, then stopped, and the owner then asked to stop session 1
When a launcher with another empty directory as `--workdir` runs
Then it prints `stopped claude-1`, the stand-in's command was stopped and the sandbox was destroyed

## E-628  A session that never had a sandbox
Checks: C-602
Uses: G-47

Given the launcher token made session 1 of `cafe` for `anthropic` with `POST /api/sessions` and never reported a sandbox, and the owner then asked to stop it
When the launcher runs
Then it prints `stopped claude-1`
And session 1 has an `ended_at`, `exit_code` null and `tail` null, and the fake service destroyed no sandbox

## E-629  A refreshed Codex login is kept when the session is stopped
Checks: C-602
Uses: G-47

Given the connections `codex` (`{"tokens": 1}`) and `github` are set, the launcher started `codex-1` in an earlier round with a `codex` stand-in that writes `{"tokens": 2}` to `~/.codex/auth.json` and keeps running, and the owner then asked to stop session 1
When the launcher runs
Then it prints `stopped codex-1`
And the `codex` connection is `{"tokens": 2}`
