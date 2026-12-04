# launcher: contracts

## C-601  Command: run the launcher
Serves: J-21
Uses: EN-601, C-221, C-222, C-220

`fig launch --workdir DIR [--once] [--interval SECONDS]`

The launcher works in rounds. In each round it first looks after the sessions
it already started, then reads what to start: for each listed project
and vendor, in the order listed, when `claimable` is above 0 and `running` is
below `FIG_MAX_SESSIONS`, it starts one session and prints
`started <worker> for <project>`.

With `--once` it does one round and exits 0; sessions it started keep running in
their sandboxes. Without it, it waits `SECONDS` (default 30) after each round
and starts the next, for ever. A launcher started again finds the sessions the
board lists as running, with a sandbox, and looks after them as its own.

When the board cannot be reached, or the sandbox service cannot be reached or
refuses, a launcher without `--once` writes `board unreachable, retrying` or
`sandbox unavailable, retrying` on standard error and tries again in the next
round.

## C-602  One session from start to end
Serves: J-21
Uses: C-601, C-222, C-220, EN-402, EN-403, EN-602, EN-401

To start a session the launcher:

1. asks the board for a session of the project and vendor, with
   `FIG_SESSION_HOURS` as its hours;
2. brings its own clone of the project in `DIR/<project>` up to the head of the
   project's branch, cloning it first when needed, and reads `setup` from the
   `fig.toml` there, so that workers get the same tools the judge checks with;
3. makes a sandbox with those template commands and the session's variables,
   and tells the board the sandbox's ID;
4. clones the repository and starts the vendor's command without waiting for it.

Each round, for every session it looks after, the launcher checks the command.
When the command has exited, or the board no longer lists the session as
running because its time is up (then the command is stopped first), the launcher reads its exit code and the last 4000
characters of its output; for `openai` it reads `~/.codex/auth.json` back and,
when it differs from the connection, saves it as the new `codex` connection;
then it ends the session on the board, destroys the sandbox and prints
`ended <worker>: exit <code>`.

When the sandbox could not be made, the session is ended at once with
`exit_code` `null` and the tail `sandbox could not be made: <reason>`.
