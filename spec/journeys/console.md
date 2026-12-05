# Journeys: what the owner sees and answers

## J-5  Work that keeps failing stops and comes to the owner
Status: in
Actor: owner
Uses: EN-202, EN-204

A target that fails as many times as the attempt budget allows stops being
handed out. So does a target whose worker says the locked tests are wrong. The
owner gets one card and chooses to try again or to have the tests rewritten.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | worker | Works on a claimed target | - | 2, 4 |
| 2 | worker | Hands the work in with `fig submit` | C-303 | 3 |
| 3 | judge | Records a fail verdict; the fail that spends the attempt budget escalates the target | C-205 | 5 |
| 4 | worker | Says the locked tests are wrong with `fig submit --dispute` | C-303 | 5 |
| 5 | board | Stops handing the target out and opens one card | L-201 | 6 |
| 6 | owner | Opens the inbox and reads the stuck card | S-502 | 7 |
| 7 | owner | Presses "Try again" or "Rewrite the tests" | C-208 | - |

## J-7  Owner sees what is built and what needs them, from any device
Status: in
Actor: owner
Uses: I-501, I-502

The owner opens the board in a browser, on a laptop or a phone, with a mouse, a
keyboard or a screen reader. They first see every project with its progress and
what waits for them, then go into one project. They see each journey, how much
of it is verified, every target with filters and pages, and the cards waiting
for them across all projects. They can open any item to read what it says,
which examples check it and what happened to its targets, and answer cards with
one press. Proposals to accept and drafts to publish wait in the same inbox. A
journey can be moved between in scope and later from the console, as a change
to the spec.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Opens the board in a browser and connects with the owner token | S-501 | 2 |
| 2 | owner | Sees every project with its progress and what waits for them | S-501 | 3 |
| 3 | owner | Goes into one project and sees each journey and how much of it is verified | S-503 | 4 |
| 4 | owner | Lists the project's targets with filters and pages | S-505 | 5 |
| 5 | owner | Opens an item: what it says, its examples, what happened to its targets | S-506 | 6 |
| 6 | owner | Opens the inbox with the cards of every project | S-502 | 7 |
| 7 | owner | Answers a card with one press | S-502 | 8 |
| 8 | owner | Accepts a proposal and opens a draft to publish | S-502 | 9 |
| 9 | owner | Moves a journey to later, as a change to the draft | S-515 | - |

## J-28  An overseer session watches a project and drafts answers for the owner
Status: in
Actor: owner
Uses: EN-202, EN-211

The owner keeps one long agent session as the project's overseer. It waits
until a card opens, looks into it, and attaches the answer it recommends with
its reasons, so the owner decides with one press. It may edit and publish the
spec. When the owner allows it for the project, it answers cards itself. The
owner sees a list of everything the overseer did for them. The owner can also
tell the overseer something at any time; the overseer wakes for it, acts on it
and marks it read.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | overseer | Waits until a card without a draft opens | C-310 | 2 |
| 2 | overseer | Looks into the card and drafts the answer it recommends, with its reasons | C-311 | 3 |
| 3 | owner | Sees "Overseer suggests" on the card in the inbox and answers with one press | S-502 | 4 |
| 4 | owner | Allows the overseer to answer for them in the project's settings | S-511 | 5 |
| 5 | overseer | Answers the next card itself, saying why | C-311 | 6 |
| 6 | owner | Reads under "Done for you" what the overseer did | S-502 | 7 |
| 7 | owner | Tells the overseer something from the project header | S-511 | 8 |
| 8 | overseer | Wakes for the note, acts on it and marks it read | C-320 | - |
