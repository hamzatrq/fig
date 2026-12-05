# client: contracts for setting a project up

## C-307  Command: save the board settings
Serves: J-8
Uses: EN-301, EN-302, C-209

`fig init --url URL --token TOKEN [--worker NAME] [--vendor VENDOR]`

Checks the address and token by reading the board's status, then writes the
settings file with the given values, one `NAME=value` line each, readable and
writable by the file's owner only. It replaces the whole file. It prints
`saved <path of the settings file>` and exits 0.

When the board refuses the token, or cannot be reached, nothing is written and
the command exits as EN-301 says for those cases.

## C-308  Command: who am I
Serves: J-3, J-8
Uses: C-202, C-207, C-210, EN-301, EN-302, EN-104

`fig whoami [--packet] [--hook]`

Tells a worker session who it is and what it holds. It needs the four variables
of EN-301. It never claims a target it does not already hold.

It prints, and exits 0:

1. `worker <name> (<vendor>) at <board address>`
2. when the worker holds no target in `claimed` or `waiting`: `holding nothing: run fig claim`
3. when it holds one: the same first line and reminder `fig claim` prints for
   that target (getting them renews the lease of a `claimed` target), and with
   `--packet` also the packet as text
4. when the held target is `waiting`: also `waiting for the owner: fig ask --card <ID> --wait 900`,
   with the ID of the open blocking question card of that target

With `--hook` the command is safe to run when any session starts: when a
variable is missing it prints nothing; when the board cannot be reached it
prints `fig: cannot reach the board at <address>`; when the board refuses it
prints `fig: the board refused: <CODE>`. With `--hook` it always exits 0.

## C-309  Command: set a project up for agent sessions
Serves: J-8, J-40
Uses: EN-303, EN-305, EN-306, R-204, C-308, C-312

`fig skill install [--dir DIR]`

Writes the skill bundle into the project at `DIR` (default: the current
directory) twice, as `.agents/skills/fig/` and as `.claude/skills/fig/`, adds a
session start hook to `.claude/settings.json`, and registers the MCP server
`fig mcp` for Claude Code in `.mcp.json`.

The hook is one entry in the file's `hooks.SessionStart` list, with the
`matcher` `startup|resume|compact` and one hook of `type` `command` whose
`command` is
`python3 "$CLAUDE_PROJECT_DIR/.claude/skills/fig/scripts/fig.pyz" whoami --hook`.
Everything else already in the file is kept. When an entry with that command
is already there, the file is left as it is.

In `.mcp.json` the command sets `mcpServers.fig` to
`{"command": "python3", "args": [".claude/skills/fig/scripts/fig.pyz", "mcp"]}`
and keeps everything else already in the file.

For each of the six files it prints `wrote <path>` or, when the file already
had exactly that content, `unchanged <path>`, with paths relative to `DIR`.
Then it prints the two lines that register the server with the other vendors'
agents, where `<pyz>` is the absolute path of
`.agents/skills/fig/scripts/fig.pyz` under `DIR`, and exits 0:

```
Codex: codex mcp add fig -- python3 <pyz> mcp
Antigravity: add to mcpServers in its MCP config: "fig": {"command": "python3", "args": ["<pyz>", "mcp"]}
```

When `.claude/settings.json` or `.mcp.json` exists but is not a JSON object,
the command writes nothing, names the file on standard error and exits 2.
