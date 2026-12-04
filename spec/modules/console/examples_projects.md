# console: examples for projects, the overseer and connections

The examples use the cast of the console examples and the projects of the
board's project examples.

## E-515  Choosing a project
Checks: S-501

Given the shop spec is published in `main` and nothing is published in `cafe`
When the owner opens the console
Then a list labelled "Project" names "main" and "cafe" with "main" chosen, and the page shows "0 of 3 items verified"
And after choosing "cafe" the page shows "No spec has been published yet.", and after a reload "cafe" is still chosen

## E-516  One project needs no choosing
Checks: S-501

Given a board with only its first project and the shop spec published
When the owner opens the console
Then there is no list labelled "Project", and the links "Coverage", "Inbox", "Projects" and "Connections" are shown

## E-517  A card the overseer drafted
Checks: S-502

Given card 1 is an open simple question that the overseer drafted with option `b` and reasoning `Gift orders were free in the old shop.`
When the owner opens the console and goes to "Inbox"
Then card 1 shows "Overseer suggests: No fee" and `Gift orders were free in the old shop.`
And its button "Standard fee" still carries the word "Recommended"

## E-518  What the overseer did for the owner
Checks: S-502

Given `main` has `delegate` true and the overseer answered card 1, an open simple question, with option `a` and note `Matches the fee table.`
When the owner opens the console and goes to "Inbox"
Then the page says "Nothing needs you right now." and has no section "Answered"
And a section "Done for you" shows `Answered card 1 with "Standard fee": Matches the fee table.`

## E-519  Making a project in the console
Checks: S-503

Given a fresh board
When the owner opens the console, goes to "Projects", fills "Project ID" with `cafe`, "Name" with `Cafe`, "Repository" with `https://github.com/acme/cafe`, and presses "Create"
Then the view shows "Author token", "Worker token" and "Overseer token", each with a token starting `fig_`, and "Shown once. Copy it now."
And after pressing "Done" no token is shown and the list shows "Cafe" with `cafe`
And the board has the project `cafe` with that repository

## E-520  A project the board refuses
Checks: S-503

Given a board with the project `cafe`
When the owner creates a project with "Project ID" `cafe`, and then one with "Project ID" `x`
Then the view says "That project ID is taken.", and then "Check the fields."

## E-521  Changing a project in the console
Checks: S-503

Given a board with the project `cafe`
When the owner, in "Projects", presses "Overseer may answer for me" and "Start workers automatically" for `cafe`, types `https://github.com/acme/cafe2` in its "Repository" and presses "Save"
Then the board's project `cafe` has `delegate` true, `launch` true and that `repo`

## E-522  A new token in the console
Checks: S-503

Given a board with the project `cafe` whose worker token is T1
When the owner presses "New worker token" for `cafe`
Then the view shows "Worker token" with a new token and "Shown once. Copy it now."
And T1 is refused by the board

## E-523  Workers that are running
Checks: S-503

Given the launcher started session 1 of `cafe` for `anthropic`
When the owner opens the console and goes to "Projects"
Then `cafe` shows "Workers running: claude-1"

## E-524  Connecting Claude
Checks: S-504

Given a fresh board
When the owner goes to "Connections", types `sk-ant-oat01-e524` in the row "Claude" and presses "Save"
Then the row "Claude" says "Connected, updated" followed by a date, and the rows "Codex" and "GitHub" say "Not connected"
And the page's text and its fields hold `sk-ant-oat01-e524` nowhere, also after a reload
And after pressing "Remove" in the row "Claude" it says "Not connected" and the board's `claude` connection is not set

## E-525  Help for each connection
Checks: S-504

Given a fresh board
When the owner goes to "Connections"
Then the row "Claude" shows `claude setup-token`, the row "Codex" shows `codex login --device-auth` and `~/.codex/auth.json`, and the row "GitHub" shows "read and push"
