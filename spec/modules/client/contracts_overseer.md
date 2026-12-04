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
