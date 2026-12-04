# launcher: contracts

## C-601  Command: run the launcher
Serves: J-21
Uses: EN-601, C-221, C-222, C-220, C-229, C-602, C-243

`fig launch --workdir DIR [--once] [--interval SECONDS]`

The launcher works in rounds. Each round it reads `GET /api/launch` and first
stops every session in its `stop` list, then looks after the sessions it
already started, then reads `GET /api/launch` again for what to start: for each
listed project
and vendor, in the order listed, when `running` is below both `claimable` and
`limit`, it starts one session and prints `started <worker> for <project>`.
Worker sessions of a vendor it started earlier in the same round, for other projects,
are taken off that vendor's `limit`. The owner sets each vendor's limit in the
owner settings; the launcher has no limit of its own.

With `--once` it does one round and exits 0; sessions it started keep running in
their sandboxes. Without it, it waits `SECONDS` (default 30) after each round
and starts the next, for ever.

The sessions a launcher looks after are all the sessions the board lists with
`ended_at` `null` and a `sandbox`, whichever launcher process started them, so a
launcher started again carries on where the last one stopped.

When the board cannot be reached, or the sandbox service cannot be reached or
refuses, a launcher without `--once` writes `board unreachable, retrying` or
`sandbox unavailable, retrying` on standard error and tries again in the next
round.

## C-602  One session from start to end
Serves: J-21
Uses: EN-601, C-221, C-222, C-220, C-243, EN-402, EN-403, EN-602, EN-401

To start a session the launcher:

1. asks the board for a session of the project and vendor, with
   `FIG_SESSION_HOURS` as its hours;
2. brings its own clone of the project in `DIR/<project>` up to the head of the
   project's branch, cloning it first when needed and authenticating as the
   sandbox's git does with the `github` connection, and reads `setup` from the
   `fig.toml` there, so that workers get the same tools the judge checks with;
3. makes a sandbox with those template commands and the session's variables,
   and tells the board the sandbox's ID;
4. clones the repository and starts the vendor's command without waiting for it.

Each round, for every session it looks after, the launcher checks the command.
When the command has exited, or the board no longer lists the session as
running because its time is up (then the command is stopped first), the launcher reads its exit code and the last 4000
characters of its output; for `openai` it reads `~/.codex/auth.json` back and,
when it is a JSON object that differs from the connection, saves it as the new
`codex` connection;
then it ends the session on the board, destroys the sandbox and prints
`ended <worker>: exit <code>`.

To stop a session the owner asked to stop, the launcher stops its command,
reads the last 4000 characters of its output and, for `openai`,
`~/.codex/auth.json`, as for a command that exited. Then it destroys the sandbox,
ends the session on the board with `exit_code` `null` and that tail, and prints
`stopped <worker>`. What cannot be read, because the sandbox is already gone or
the session never had one, is left out, and the tail is `null` when nothing
could be read; the session is ended all the same. A stopped session is not
looked after again.

When anything fails before the command has started, the session is ended at
once with `exit_code` `null` and a tail saying what failed, for example
`sandbox could not be made: <reason>`, and a sandbox already made is destroyed.
A session with no `sandbox` and `ended_at` `null` that the board no longer lists
as running is ended with the tail `the session never started`.
