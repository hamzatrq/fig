# Journeys: insight, steering and feedback

## J-30  Owner sees how the work is going and what slows it down
Status: in
Actor: owner
Uses: EN-214, EN-207

For each project the owner sees how many targets were verified each day and by
which vendor, when the rest is likely to be done, how long a target takes from
ready to verified and how often work passes on the first try. They see where
the time goes, waiting for a worker, an agent working, the judge checking or
waiting for the owner, and the blockers ranked by how much work each one holds
back, with the longest chain of work that must run one after another. The
board's history can be filtered and read page by page.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Opens the project's Analytics | S-508 | 2 |
| 2 | board | Counts what was verified each day and by which vendor, the likely finish and the hours from ready to verified | C-224 | 3 |
| 3 | board | Counts first tries, attempts and questions | C-225 | 4 |
| 4 | owner | Opens Blockers | S-507 | 5 |
| 5 | board | Works out where the time went, the blockers ranked by what they hold and the longest chain | C-226 | 6 |
| 6 | owner | Opens Activity and filters it by kind or target, page by page | S-510 | 7 |
| 7 | board | Answers the activity a page at a time | C-227 | 8 |
| 8 | owner | Opens one item to read what happened to its targets | S-506 | 9 |
| 9 | board | Answers the history of each target | C-223 | - |

## J-31  Owner steers the work
Status: in
Actor: owner
Uses: EN-209, EN-215, EN-224

The owner can pause a project and resume it, move one target to the front so it
is taken next, and set how many sessions of each vendor the launcher may run at
once. Nothing else has to change for the board to follow.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Presses "Pause" on the project | S-503 | 2 |
| 2 | board | Marks the project paused | C-228 | 3 |
| 3 | worker | Asks for work and is given none | C-202 | 4 |
| 4 | owner | Presses "Resume" | S-503 | 5 |
| 5 | owner | On Work, moves a ready target to the front | S-505 | 6 |
| 6 | board | Puts the target first in the front of the queue | C-228 | 7 |
| 7 | worker | Asks for work and is given that target | C-202 | 8 |
| 8 | owner | In Settings, sets how many sessions of each vendor may run at once | S-504 | 9 |
| 9 | board | Keeps the limits | C-229 | 10 |
| 10 | launcher | Is told each vendor's limit with what to start | C-221 | - |

## J-32  Agents say what got in their way and what would make the work better
Status: in
Actor: worker
Uses: EN-216, EN-217

At any moment an agent can tell the board what slowed it down or what it would
change, in the spec, in the project's setup, in its tools or in fig itself.
Every session ends with a short retrospective on the work it did. The owner
reads them per project, sees how many there are on each topic, and marks each
as noted, sent on or dismissed; complaints about fig itself from every project
are grouped into themes.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | worker | Tells the board what slowed it down, about the spec, the setup, its tools, the work or fig | C-314 | 2 |
| 2 | board | Keeps the feedback as new | C-231 | 3 |
| 3 | worker | Ends its session with a retro | C-314 | 4 |
| 4 | board | Keeps the retro with the targets and journeys it worked on | C-231 | 5 |
| 5 | owner | Opens Agent feedback and sees the count on each topic | S-509 | 6 |
| 6 | owner | Marks each feedback as noted, sent on or dismissed | S-509 | 7 |
| 7 | board | Keeps the new state; feedback sent on becomes a report | C-231 | 8 |
| 8 | owner | Opens Improve fig and sees the complaints about fig from every project, grouped into themes | S-518 | - |

## J-34  What agents learn in every project improves fig itself
Status: in
Actor: owner
Uses: EN-216, EN-220, EN-224

Complaints about fig from all projects are gathered in one place on the board
and grouped into themes by the overseer. The owner sends a theme to the project
that builds fig, where it arrives as a report like any other.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | In Settings, names the project that builds fig | S-504 | 2 |
| 2 | board | Keeps it as fig's own project | C-229 | 3 |
| 3 | worker | Gives feedback about fig in any project | C-314 | 4 |
| 4 | overseer | Lists the feedback about fig from every project and groups it into themes | C-317 | 5 |
| 5 | board | Keeps the themes for the whole board | C-233 | 6 |
| 6 | owner | Opens Improve fig and presses "Send to fig" on a theme | S-518 | 7 |
| 7 | board | Makes a report of kind fig in fig's own project | C-233 | 8 |
| 8 | owner | Opens the Reports of fig's own project and finds the report | S-519 | - |
