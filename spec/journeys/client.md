# Journeys: publishing, claiming and setting a project up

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

## J-8  Owner sets a project up so any vendor's session can work with the board
Status: in
Actor: owner

The owner runs one command in a project. From then on every agent session that
opens the project, from any vendor, finds instructions for working with the
board and a tool to do it, without installing anything. The board's address and
the session's token are asked for once per machine. A session that has lost
track of its job, for example after its conversation was compacted, is told
again who it is and what it is working on.

## J-40  Agents use the board through typed tools and wait without polling
Status: in
Actor: worker

An agent session can use the board through tools its vendor's agent knows how
to call, with inputs checked against a schema and answers as data, instead of
reading command output. For waiting, until work is free, a card opens or the owner answers, it runs one
command in the background that returns when the thing happened.
