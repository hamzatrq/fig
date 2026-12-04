# launcher: examples

## G-47  The launcher examples' setting
Uses: G-48, G-40, G-41, G-46

The examples use the shop spec, the cast of G-40, the projects of
G-41 and the fake sandbox service of G-46. In them `cafe` has `launch` true, its `repo` is the `file://`
address of a copy of the shop repository, and the shop spec is published in it.

The fake sandbox service gives every sandbox a directory of its own as its home
directory. Stand-ins for `claude` and `codex` are on the `PATH` the fake
service's shell uses. Each records its arguments, its variables and the directory it ran in,
then exits 0 after printing `done`, unless the example says otherwise. "The
launcher runs" means `fig launch --workdir W --once` with the launcher token,
`W` an empty directory; "a round" is one such run.

## E-601  Starting a session where there is work
Checks: C-601
Uses: G-47

Given the connections `claude` (`tok-c`) and `github` (`gh-e601`) are set, and `codex` is not
When the launcher runs
Then it prints `started claude-1 for cafe` and exits 0
And the board has session 1 of `cafe` for `anthropic` with the ID of the fake service's sandbox as its `sandbox`

## E-602  Nothing to start
Checks: C-601
Uses: G-47

Given the connection `claude` is set and `cafe`'s targets are all `verified`
When the launcher runs
Then it prints nothing, exits 0, and the fake service made no sandbox

## E-603  No more than the allowed sessions
Checks: C-601
Uses: G-47

Given the connection `claude` is set, the owner set the `anthropic` limit to 2 in the owner settings, and the `claude` stand-in keeps running
When the launcher runs three rounds
Then it prints `started claude-1 for cafe` in the first, `started claude-2 for cafe` in the second, and nothing in the third

## E-604  What the session is given
Checks: C-602
Uses: G-47

Given the connections `claude` (`tok-c`) and `github` (`gh-e604`) are set
When the launcher runs
Then the `claude` stand-in ran in `repo` in the sandbox's home directory, a clone of the shop repository at `main`
And its arguments were `-p`, the prompt of a worker's session, which ends with `Before you stop, run fig retro.`, and `--dangerously-skip-permissions`
And its variables held `FIG_TOKEN` set to the session token, `FIG_WORKER` `claude-1`, `FIG_VENDOR` `anthropic`, `CLAUDE_CODE_OAUTH_TOKEN` `tok-c` and `FIG_GIT_TOKEN` `gh-e604`, and no variable held the launcher token

## E-605  The tools of the project's setup
Checks: C-602
Uses: G-47

Given the connection `claude` is set and the shop repository's `fig.toml` has `setup` `["echo tools > tools.txt"]` at the head of `main`
When the launcher runs
Then the fake service made the session's sandbox with the template commands `echo tools > tools.txt`

## E-606  A finished session is ended
Checks: C-602
Uses: G-47

Given the connection `claude` is set and the launcher started `claude-1` in an earlier round
When the `claude` stand-in has exited with code 0 after printing `done`, and the launcher runs
Then it prints `ended claude-1: exit 0`
And session 1 has `exit_code` 0, an `ended_at` and a `tail` ending with `done`, and the fake service destroyed its sandbox

## E-607  A session whose time is up is stopped
Checks: C-602
Uses: G-47

Given the launcher started `claude-1` with a `claude` stand-in that keeps running, and then the board's clock passed the session's `ends_at`
When the launcher runs
Then the stand-in's command was stopped, it prints `ended claude-1: exit <code>`, session 1 has an `ended_at`, and the sandbox was destroyed

## E-608  A refreshed Codex login is kept
Checks: C-602
Uses: G-47

Given the connections `codex` (`{"tokens": 1}`) and `github` are set, and the `codex` stand-in writes `{"tokens": 2}` to `~/.codex/auth.json` before it exits
When the launcher runs two rounds
Then the stand-in found `{"tokens": 1}` in `~/.codex/auth.json` and was run with `exec`, `--dangerously-bypass-approvals-and-sandbox` and the prompt of a worker's session
And after the second round the `codex` connection is `{"tokens": 2}` and session 1 has ended

## E-609  A sandbox that cannot be made
Checks: C-602
Uses: G-47

Given the connection `claude` is set and the shop repository's `fig.toml` has `setup` `["exit 7"]`, so the fake service reports the sandbox `FAILED`
When the launcher runs
Then session 1 has ended with `exit_code` null and a `tail` starting with `sandbox could not be made:`
And with `cafe`'s `repo` changed to `file:///nowhere/cafe`, the next round's session 2 also ends at once with `exit_code` null, and the fake service made no sandbox for it

## E-610  A launcher started again looks after running sessions
Checks: C-601
Uses: G-47

Given one launcher started `claude-1` in a round and the `claude` stand-in has since exited with code 0
When a launcher with another empty directory as `--workdir` runs
Then it prints `ended claude-1: exit 0` and the sandbox was destroyed

## E-611  Missing configuration
Checks: C-601
Uses: G-47

Given `RAILWAY_TOKEN` is not set
When `fig launch --workdir W --once` runs
Then it exits 2 with `error: CONFIG: RAILWAY_TOKEN is not set`

## E-612  Secrets are taken out of the tail
Checks: C-602
Uses: G-47

Given the connections `claude` (`tok-e612`) and `github` (`gh-e612`) are set, and the `claude` stand-in prints its variables before it exits
When the launcher runs two rounds
Then session 1's `tail` contains `[hidden]` and contains neither `tok-e612`, `gh-e612` nor the session token

## E-613  A session whose time ran out while no launcher ran
Checks: C-601
Uses: G-47

Given one launcher started `claude-1` with a `claude` stand-in that keeps running, then stopped, and the board's clock passed the session's `ends_at`
When a launcher with another empty directory as `--workdir` runs
Then the stand-in's command was stopped, it prints `ended claude-1: exit <code>`, and the sandbox was destroyed

