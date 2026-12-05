# Journeys: discovery, reviews, adoption and reports

## J-23  fig helps the owner discover what to build and drafts the spec with them
Status: in
Actor: owner

A project that starts from an idea goes through three stages with the overseer
before anything is built. In Discover they agree what the product is for and
its journeys; in Shape its words, decisions and modules; in Detail the
contracts, screens and examples. The board shows which stage the project is in
and when each stage ended. The overseer saves its work as a draft, which the
owner sees drawn in the console, marked as not yet published, and publishes with
one press when it is right.

## J-33  A step-back review looks for faster ways to get the work done
Status: in
Actor: owner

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

## J-36  Owner starts a project from an idea or from code that already exists
Status: in
Actor: owner

Making a project starts by asking whether it is new or already has code. A new
project starts in Discover with the overseer. A project with code starts in
adoption. Either way the owner gets the project's tokens and the one command
that sets the repository up for agent sessions.

## J-37  Code that already exists is fully specced before anything changes
Status: in
Actor: owner

Before fig changes a codebase it did not build, agents write the spec of what
the code does now, all of it. They list every way into the code, write tests
that record its present behaviour, and spec each area until its tests pass on
the existing code. Where the code and what the owner wants disagree, the owner
says which is right. Until every way in is specced, most of each area is
verified and no disagreement is open, no worker may change the product's code.
Only then does the project move on to new work.

## J-38  Anything reported becomes a change to the spec
Status: in
Actor: owner

The owner, an agent or a review reports something: a bug, a missing feature, a
problem between parts, a debt in the code, a problem with the setup, or a
problem with fig. The overseer turns it into a change to the spec of the kind
the report calls for and publishes it, and the report shows which revision took
it in. A report about fig goes to the project that builds fig.
