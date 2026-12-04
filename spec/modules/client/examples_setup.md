# client: examples for setting a project up

## G-57  The setup examples' setting
Uses: G-48, G-40

The examples use the shop spec and the cast of G-40. "A settings
file" is a file named by `FIG_CONFIG` in an empty directory. "The bundled
command" is `scripts/fig.pyz` of a skill bundle, run with Python in isolated
mode and without site packages, so no installed fig can be used. "No fig
variable set" means none of the four variables is set and `FIG_CONFIG` names a
file that does not exist. "The fig hook" is a hook whose command is exactly the
command `skill install` writes into the hook settings.

## E-370  Saving the settings once
Checks: C-307
Uses: G-57

Given a running board with the shop spec published and `FIG_CONFIG` naming a file that does not exist
When `fig init --url <board> --token <worker token> --worker ann --vendor anthropic` runs with no other fig variable set
Then it prints `saved <that path>` and exits 0, and only the file's owner can read or write the file
And `fig claim` with only `FIG_CONFIG` set then claims `C-1.test` for `ann`

## E-371  The environment wins over the file
Checks: C-307
Uses: G-57

Given a settings file saved for `ann`
When `fig claim` runs with `FIG_CONFIG` set and `FIG_WORKER` `oz`, `FIG_VENDOR` `openai`
Then the target is claimed by `oz`

## E-372  Nothing is saved when the board says no
Checks: C-307
Uses: G-57

Given a running board and `FIG_CONFIG` naming a file that does not exist
When `fig init` runs with the token `wrong`, and then with an address nothing listens on
Then the first exits 1 with standard error starting `error: UNAUTHORIZED:`, the second exits 2
And the file still does not exist

## E-373  The default settings file is in the home directory
Checks: C-307
Uses: G-57

Given a running board and `HOME` set to an empty directory, with `FIG_CONFIG` not set
When `fig init --url <board> --token <worker token>` runs
Then it prints `saved <that directory>/.fig.env` and the file exists

## E-380  A session holding a target is reminded of it
Checks: C-308
Uses: G-57

Given a session for `ann` who holds `C-1.test`
When `ann` runs `fig whoami`, and later `fig whoami --packet`
Then the first output starts with the lines `worker ann (anthropic) at <board>` and `# C-1.test (test) attempt 1 of 3, state claimed`, contains `C-1.test` again in the reminder, and has no line starting `# Packet`
And the second output also has the line `# Packet C-1 (<N> words)`

## E-381  A session holding nothing is not given work
Checks: C-308
Uses: G-57

Given a running board with the shop spec published and a session for `ann`
When `ann` runs `fig whoami`
Then it prints `worker ann (anthropic) at <board>` and `holding nothing: run fig claim` and exits 0
And no target is `claimed`

## E-382  A session waiting for the owner is told how to wait
Checks: C-308
Uses: G-57

Given `ann` asked a blocking question about `C-1.test`, which became card N
When `ann` runs `fig whoami`
Then the output has the line `# C-1.test (test) attempt 1 of 3, state waiting` and the line `waiting for the owner: fig ask --card N --wait 900`

## E-383  As a hook it never gets in the way
Checks: C-308
Uses: G-57

Given a running board with the shop spec published
When `fig whoami --hook` runs with no fig variable set; with all four set but the board stopped; and `fig whoami` runs with the other three variables set but not `FIG_WORKER`
Then the first prints nothing and exits 0; the second prints `fig: cannot reach the board at <board>` and exits 0
And the third exits 2 with `error: CONFIG: FIG_WORKER is not set`

## E-390  Setting a project up
Checks: C-309
Uses: G-57

Given an empty directory
When `fig skill install --dir <it>` runs
Then it prints `wrote` lines for `.agents/skills/fig/SKILL.md`, `.agents/skills/fig/scripts/fig.pyz`, `.claude/skills/fig/SKILL.md`, `.claude/skills/fig/scripts/fig.pyz`, `.claude/settings.json` and `.mcp.json`, and exits 0
And the two `SKILL.md` files are the same and start with front matter holding `name: fig` and a `description:`
And the skill text names `whoami`, `init`, `claim`, `submit`, `ask`, `--dispute`, `show` and `status`
And `.claude/settings.json` has one `SessionStart` entry with matcher `startup|resume|compact` holding the fig hook

## E-391  The bundled command needs nothing installed
Checks: C-309
Uses: G-57

Given a project set up with `fig skill install`, a copy of its `.agents/skills/fig` folder in another directory, and a running board with the shop spec published
When the bundled command of the copy runs `claim` for `ann` with only the four fig variables set, then `spec lint --spec <the shop spec>`, then `board serve`
Then the claim prints `# C-1.test (test) attempt 1 of 3, state claimed`; the lint prints `ok: 16 items`; `board serve` exits 2 and standard error contains `full installation`

## E-392  Existing settings are kept and a second run changes nothing
Checks: C-309
Uses: G-57

Given a directory whose `.claude/settings.json` holds a `permissions` entry and a `SessionStart` hook with matcher `startup` running `echo hi`
When `fig skill install --dir <it>` runs twice
Then the file keeps the `permissions` entry and the `echo hi` hook and has the fig hook exactly once
And the second run prints `unchanged` for all six paths, and no file's content changed between the runs

## E-393  A settings file that is not JSON stops the command
Checks: C-309
Uses: G-57

Given a directory whose `.claude/settings.json` is the text `{oops`
When `fig skill install --dir <it>` runs
Then it exits 2, standard error names `.claude/settings.json`, and the directory has no `.agents` folder

## E-394  The hook reminds a worker session
Checks: C-309
Uses: G-57

Given a project set up with `fig skill install` and `ann` holding `C-1.test`
When the command of the fig hook runs through the shell with `CLAUDE_PROJECT_DIR` set to the project, once in a session for `ann` and once with no fig variable set
Then the first output contains `C-1.test` and the line `worker ann (anthropic) at <board>`
And the second prints nothing and exits 0
