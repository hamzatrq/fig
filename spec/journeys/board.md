# Journeys: questions, projects and notifications

## J-6  Worker asks the owner a question without stalling the project
Status: in
Actor: worker
Uses: EN-202, EN-204

An agent that hits a real choice asks through the board: a question, two to four
options, a recommended option and what would change the recommendation. The
number of questions is capped. Past the cap the board answers with the
recommended option and records an assumption the owner can see.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | worker | Asks a question with options, a recommended option and what would change it | C-304 | 2 |
| 2 | board | Takes the question for the target the worker holds | C-206 | 3 |
| 3 | board | Puts it to the owner while the cap allows, or else assumes the recommended option | R-202 | 4, 7 |
| 4 | owner | Sees the open question in the inbox | S-502 | 5 |
| 5 | owner | Answers it with one press | C-208 | 6 |
| 6 | worker | Reads the answer and goes on with the work | C-304 | - |
| 7 | owner | Sees the assumption the board made | S-502 | 8 |
| 8 | worker | Reads the assumed answer and goes on with the work | C-304 | - |

## J-26  One board serves several projects
Status: in
Actor: owner
Uses: EN-209, EN-210, R-203

The owner creates a project in the console by naming it and giving its
repository. The board makes the project's own tokens and shows them once. A
token made for a project sees and changes that project only; the owner sees
every project and switches between them in the console. One judge serves every
project. A board that held one project before keeps it as its first project.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Starts the board; one that held a project before keeps it as its first project | C-213 | 2 |
| 2 | owner | Opens the new project form, names the project and gives its repository | S-512 | 3 |
| 3 | board | Makes the project and its tokens, and shows the tokens once | C-215 | 4 |
| 4 | worker | Works with a project token, which sees and changes that project only | C-217 | 5 |
| 5 | judge | Takes handed-in work of every project from one queue | C-217 | 6 |
| 6 | owner | Sees every project and switches between them | S-501 | - |

## J-41  Owner hears about what needs them without watching the console
Status: in
Actor: owner
Uses: EN-224

The owner connects a phone notification service or a chat channel once. The
board then tells them when a card needs them, when a journey or a whole project
is verified, when the judge has gone quiet with work waiting and when a review
has proposals. The owner chooses which of these they want.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Gives the address of a phone notification topic or a chat channel in the settings | S-504 | 2 |
| 2 | board | Keeps the address and never shows it again | C-229 | 3 |
| 3 | owner | Chooses which events to hear about | S-504 | 4 |
| 4 | board | Keeps the chosen events | C-229 | 5 |
| 5 | board | When a chosen event happens, posts its text to every channel that is set | C-230 | 6 |
| 6 | owner | Reads the message on their phone or in the chat | - | - |
