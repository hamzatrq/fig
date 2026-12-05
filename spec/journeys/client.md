# Journeys: publishing, claiming and setting a project up

## J-2  Author publishes the spec and the board works out what needs building
Status: in
Actor: author
Uses: EN-105

The author publishes the spec to the board. The board refuses a spec that has
problems. For a clean spec it works out the list of targets. When the spec is
published again after an edit, only the targets whose inputs changed go back to
being unbuilt; everything else keeps its state.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | author | Publishes the spec with `fig sync` | C-301 | 2 |
| 2 | board | Checks the spec | C-201 | 3, 4 |
| 3 | author | Reads the findings of the refused spec and fixes it | C-301 | 1 |
| 4 | board | Works out the targets of the clean spec | C-201 | 5 |
| 5 | author | Edits the spec and publishes it again | C-301 | 6 |
| 6 | board | Sends back to unbuilt only the targets whose inputs changed | L-201 | - |

## J-3  Worker claims a piece of work and receives everything needed to do it
Status: in
Actor: worker
Uses: R-201, EN-104

A coding agent in any vendor's session asks the board for work. The board picks
one target the agent is allowed to take and hands back the packet for it, a
reminder of the agent's job, and feedback from earlier failed attempts. Asking
again returns the same work, so an agent that lost its place can recover.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | worker | Asks for work with `fig claim` | C-302 | 2 |
| 2 | board | Picks one target the worker may take | C-202 | 3 |
| 3 | worker | Reads the packet, the reminder and the feedback of earlier attempts | C-302 | 4 |
| 4 | worker | Having lost its place, runs `fig whoami` | C-308 | 5 |
| 5 | worker | Claims again and gets the same target | C-302 | - |

## J-8  Owner sets a project up so any vendor's session can work with the board
Status: in
Actor: owner
Uses: EN-302

The owner runs one command in a project. From then on every agent session that
opens the project, from any vendor, finds instructions for working with the
board and a tool to do it, without installing anything. The board's address and
the session's token are asked for once per machine. A session that has lost
track of its job, for example after its conversation was compacted, is told
again who it is and what it is working on.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Runs `fig skill install` in the project | C-309 | 2 |
| 2 | agent session | Opens the project and finds the skill and its bundled command | EN-303 | 3 |
| 3 | agent session | Runs `fig whoami`, which reports the missing settings | C-308 | 4 |
| 4 | agent session | Asks the person once for the board address and token and saves them with `fig init` | C-307 | 5 |
| 5 | agent session | After its conversation is compacted, is told by the start hook who it is and what it holds | C-308 | - |

## J-40  Agents use the board through typed tools and wait without polling
Status: in
Actor: worker
Uses: EN-304

An agent session can use the board through tools its vendor's agent knows how
to call, with inputs checked against a schema and answers as data, instead of
reading command output. For waiting, until work is free, a card opens or the owner answers, it runs one
command in the background that returns when the thing happened.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Sets the project up, which registers fig's MCP server | C-309 | 2 |
| 2 | agent session | Starts `fig mcp` and lists its tools | C-312 | 3 |
| 3 | agent session | Calls a tool with checked arguments and reads the answer as data | C-312 | 4 |
| 4 | agent session | Runs `fig wait` in the background until work is free, a card opens or the owner answers | C-313 | 5 |
| 5 | agent session | When the wait ends, carries on with a tool call | C-312 | - |
