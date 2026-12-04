# client: contracts for the overseer

## C-310  Command: what needs the overseer
Serves: J-28
Uses: C-207, EN-202, EN-301

`fig inbox [--wait SECONDS] [--interval SECONDS] [--json]`

Reads the project's open cards and lists those without a draft, lowest card ID
first, one line each:
`card <ID> <kind> <target ID or ->: <question>`. It exits 0.

When every open card has a draft, or none is open, it prints
`nothing needs you` and exits 3. With `--wait` it instead reads the cards again
every `--interval` seconds (default 5) until one without a draft is open or
`SECONDS` have passed. With `--json` it prints the last answer of the board
unchanged instead of the lines.

## C-311  Commands: draft or give an answer
Serves: J-28
Uses: C-218, C-208, EN-301

`fig draft --card ID --option KEY --reasoning TEXT [--json]`

Drafts an answer to the card. On success it prints
`drafted card <ID>: <label of the option>` and exits 0.

`fig answer --card ID --option KEY --note TEXT [--json]`

Answers the card. On success it prints
`answered card <ID>: <label of the option>` and exits 0.

Refusals, such as `NOT_DELEGATED` when the overseer may not answer for the
owner, are reported as EN-301 says.

## C-320  Commands: the owner's notes to the overseer
Serves: J-28
Uses: C-244, EN-301

`fig notes [--all] [--json]`

Lists the project's unread notes, or every note with `--all`, in the board's
order (newest first), one line each: `note <ID> <state>: <first line>`, where
the first line is the note's text up to its first line break. With none it
prints `nothing`. It exits 0 either way. The board allows it to the owner and
the overseer.

`fig note read ID [--json]`

Marks the note read and prints `note <ID> read`, also when it was read already,
and exits 0.
