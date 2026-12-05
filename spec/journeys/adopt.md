# Journeys: discovery, reviews, adoption and reports

## J-23  fig helps the owner discover what to build and drafts the spec with them
Status: in
Actor: owner
Uses: EN-209, EN-222, L-205

A project that starts from an idea goes through three stages with the overseer
before anything is built. In Discover they agree what the product is for and
its journeys; in Shape its words, decisions and modules; in Detail the
contracts, screens and examples. The board shows which stage the project is in
and when each stage ended. The overseer saves its work as a draft, which the
owner sees drawn in the console, marked as not yet published, and publishes with
one press when it is right.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Makes a project that starts from an idea; it is in Discover | C-215 | 2 |
| 2 | overseer | Saves what the product is for and its journeys as a draft | C-318 | 3 |
| 3 | overseer | Moves the project to Shape | C-318 | 4 |
| 4 | overseer | Saves the words, decisions and modules in the draft | C-318 | 5 |
| 5 | overseer | Moves the project to Detail | C-238 | 6 |
| 6 | overseer | Saves the contracts, screens and examples in the draft | C-236 | 7 |
| 7 | owner | Sees the draft drawn, marked as not yet published, and when each stage ended | S-514 | 8 |
| 8 | owner | Publishes the draft with one press; the project starts building | S-514 | - |

## J-33  A step-back review looks for faster ways to get the work done
Status: in
Actor: owner
Uses: EN-218, EN-219

When the owner asks, or when work starts taking clearly longer than it did, a
fresh session with no target of its own (started by the launcher in a project it
runs, or else taken by the overseer) looks at how the project is going: the
numbers, the blockers, the agents' complaints, the setup and the spec. It may
propose anything that would get the work done faster, however far out of the
current way of working: a change to the spec, the checks, the setup, the
process, a tool, or fig itself. The owner accepts or declines each proposal; an
accepted one becomes a report the overseer turns into a change. The owner can
ask every project for a step-back review at once.
A review also traces each journey through the code along its flow and lists
where it breaks.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Sees how the project is going | S-503 | 2, 3, 4 |
| 2 | owner | Asks for a step-back review of the project | S-503 | 5, 6 |
| 3 | owner | Asks every project for a step-back review at once | S-501 | 5, 6 |
| 4 | board | Opens a review by itself when work takes clearly longer than it did | C-232 | 5, 6 |
| 5 | launcher | Starts a session with no target of its own for the review | C-603 | 7 |
| 6 | overseer | Takes the review in a project the launcher does not run | C-316 | 8 |
| 7 | reviewer | Takes the review and reads its brief: numbers, blockers, complaints, setup and spec | C-316 | 8 |
| 8 | reviewer | Traces each journey through the code along its flow and proposes a change for every break and every faster way | C-316 | 9 |
| 9 | reviewer | Finishes the review | C-316 | 10 |
| 10 | owner | Accepts or declines each proposal | S-502 | 11 |
| 11 | board | Makes each accepted proposal a report for the overseer | L-204 | - |

## J-36  Owner starts a project from an idea or from code that already exists
Status: in
Actor: owner
Uses: EN-209

Making a project starts by asking whether it is new or already has code. A new
project starts in Discover with the overseer. A project with code starts in
adoption. Either way the owner gets the project's tokens and the one command
that sets the repository up for agent sessions.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Opens "New project" and says whether the project is new or already has code | S-512 | 2, 3 |
| 2 | board | Starts a new project in Discover, with the overseer | L-205 | 4 |
| 3 | board | Starts a project with code in adoption | L-205 | 4 |
| 4 | owner | Gets the project's tokens, shown once, and the one command that sets the repository up | S-512 | - |

## J-37  Code that already exists is fully specced before anything changes
Status: in
Actor: owner
Uses: EN-225, R-205

Before fig changes a codebase it did not build, agents write the spec of what
the code does now, all of it. They list every way into the code, write tests
that record its present behaviour, and spec each area until its tests pass on
the existing code. Where the code and what the owner wants disagree, the owner
says which is right. Until every way in is specced, most of each area is
verified and no disagreement is open, no worker may change the product's code.
Only then does the project move on to new work.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | agent | Lists every way into the code, with the area that covers it | C-319 | 2 |
| 2 | author | Publishes the spec of each area as the code is now | C-201 | 3 |
| 3 | worker | Writes tests that record what the code does; no worker gets a build target | R-201 | 4 |
| 4 | judge | Checks each build target against the existing code | C-409 | 5 |
| 5 | board | Opens a disagreement where the code fails its tests | C-240 | 6 |
| 6 | owner | Says whether the code or the spec is right | S-513 | 7 |
| 7 | owner | Sees every way in specced, each area mostly verified and no disagreement open | S-513 | 8 |
| 8 | owner | Ends adoption; the project moves on to new work | S-513 | - |

## J-38  Anything reported becomes a change to the spec
Status: in
Actor: owner
Uses: EN-221, L-203

The owner, an agent or a review reports something: a bug, a missing feature, a
problem between parts, a debt in the code, a problem with the setup, or a
problem with fig. The overseer turns it into a change to the spec of the kind
the report calls for and publishes it, and the report shows which revision took
it in. A report about fig goes to the project that builds fig.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Reports a bug, a missing feature, a problem between parts, a debt, a setup problem or a problem with fig | S-519 | 2, 6 |
| 2 | overseer | Takes the report | C-315 | 3 |
| 3 | overseer | Changes the spec as the report's kind calls for, and publishes it | R-204 | 4 |
| 4 | overseer | Marks the report done with the revision that took it in | C-315 | 5 |
| 5 | owner | Sees the report specced, with that revision | S-519 | - |
| 6 | board | Puts a report about fig in the project that builds fig, whose overseer takes it | C-234 | 2 |
