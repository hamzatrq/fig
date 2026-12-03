# Journeys

The journeys are the scope of fig v1. Everything else in the spec must serve one of them.

## J-1  Author checks a spec before anyone builds from it
Status: in
Actor: author

The author writes or edits spec files and runs one command. fig lists every
structural problem: broken links, items nobody needs, lifecycles with missing
cases, decision tables with gaps or overlaps, examples that check nothing, and
items too long to hand to an agent. The author can also ask what will be built
and exactly what an agent would be handed for one item.

## J-2  Author publishes the spec and the board works out what needs building
Status: in
Actor: author

The author publishes the spec to the board. The board refuses a spec that has
problems. For a clean spec it works out the list of targets. When the spec is
published again after an edit, only the targets whose inputs changed go back to
being unbuilt; everything else keeps its state.

## J-3  Worker claims a piece of work and receives everything needed to do it
Status: in
Actor: worker

A coding agent in any vendor's session asks the board for work. The board picks
one target the agent is allowed to take and hands back the packet for it, a
reminder of the agent's job, and feedback from earlier failed attempts. Asking
again returns the same work, so an agent that lost its place can recover.

## J-4  Worker hands work in and the judge decides whether it is done
Status: in
Actor: worker

The agent commits its work and tells the board which commit to look at. The
judge checks that commit out, runs the checks for the target, and reports pass
or fail. Only a pass marks the target verified and unblocks what depends on it.
Tests that passed are locked: a later build may not edit them.

## J-5  Work that keeps failing stops and comes to the owner
Status: in
Actor: owner

A target that fails as many times as the attempt budget allows stops being
handed out. So does a target whose worker says the locked tests are wrong. The
owner gets one card and chooses to try again or to have the tests rewritten.

## J-6  Worker asks the owner a question without stalling the project
Status: in
Actor: worker

An agent that hits a real choice asks through the board: a question, two to four
options, a recommended option and what would change the recommendation. The
number of questions is capped. Past the cap the board answers with the
recommended option and records an assumption the owner can see.

## J-7  Owner sees what is built and what needs them, from any device
Status: in
Actor: owner

The owner opens the board in a browser. They see each journey, how much of it is
verified, and the cards waiting for them. They can open any item to read what it
says and which examples check it, and answer cards with one click.

## J-8  Owner sets a project up so any vendor's session can work with the board
Status: in
Actor: owner

The owner runs one command in a project. From then on every agent session that
opens the project, from any vendor, finds instructions for working with the
board and a tool to do it, without installing anything. The board's address and
the session's token are asked for once per machine. A session that has lost
track of its job, for example after its conversation was compacted, is told
again who it is and what it is working on.

## J-20  Changes from several workers are merged through a queue
Status: later
Actor: worker

## J-21  The board starts vendor sessions by itself
Status: later
Actor: owner

## J-22  The board routes work to the vendor that succeeds most often per kind of work
Status: later
Actor: owner

## J-23  fig helps the owner discover what to build and drafts the spec with them
Status: later
Actor: owner

## J-24  Tabular spec items are turned into code by generators instead of agents
Status: later
Actor: author

## J-25  Screens are designed from generated images before they are built
Status: later
Actor: owner

## J-26  One board serves several projects
Status: later
Actor: owner

## J-27  The judge runs on a separate machine with more compute
Status: in
Actor: owner

The owner runs the judge as a service of its own, next to the board, on a
machine that has the project's test tools. It starts with an empty disk and
fetches the project's repository itself, with a read token when the repository
is private; the token is never stored with the repository or shown in any
output. It keeps working when the board
restarts. In the console the owner sees when the judge last checked in, and is
warned when handed-in work is waiting and the judge has gone quiet.
