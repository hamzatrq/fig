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

The owner opens the board in a browser, on a laptop or a phone, with a mouse, a
keyboard or a screen reader. They first see every project with its progress and
what waits for them, then go into one project. They see each journey, how much
of it is verified, every target with filters and pages, and the cards waiting
for them across all projects. They can open any item to read what it says,
which examples check it and what happened to its targets, and answer cards with
one press. Proposals to accept and drafts to publish wait in the same inbox. A
journey can be moved between in scope and later from the console, as a change
to the spec.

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
Status: in
Actor: owner

The owner connects their own Claude and Codex subscriptions and a GitHub token
once, in the console, and switches a project to start workers by itself. From
then on, whenever the project has work a vendor's session could claim, a
launcher starts such a session in a fresh sandbox: it clones the project, works
the claim loop with a worker token of its own that ends with the session, and
is shut down when it finishes or runs out of time. Nobody has to wake an agent.
The owner sees which sessions run in each project and can stop any of them; its
work goes back to be claimed. The board's own runner and launcher tokens can be
made new from the console.

## J-22  The board routes work to the vendor that succeeds most often per kind of work
Status: later
Actor: owner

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

## J-24  Tabular spec items are turned into code by generators instead of agents
Status: later
Actor: author

## J-25  Screens are designed from generated images before they are built
Status: later
Actor: owner

## J-26  One board serves several projects
Status: in
Actor: owner

The owner creates a project in the console by naming it and giving its
repository. The board makes the project's own tokens and shows them once. A
token made for a project sees and changes that project only; the owner sees
every project and switches between them in the console. One judge serves every
project. A board that held one project before keeps it as its first project.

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

## J-28  An overseer session watches a project and drafts answers for the owner
Status: in
Actor: owner

The owner keeps one long agent session as the project's overseer. It waits
until a card opens, looks into it, and attaches the answer it recommends with
its reasons, so the owner decides with one press. It may edit and publish the
spec. When the owner allows it for the project, it answers cards itself. The
owner sees a list of everything the overseer did for them. The owner can also
tell the overseer something at any time; the overseer wakes for it, acts on it
and marks it read.

## J-29  Every check runs in a fresh sandbox made from the project's own setup
Status: in
Actor: owner

The judge does not need the project's tools installed. Each handed-in commit is
checked in a new sandbox prepared by the setup commands the project lists, and
the sandbox is thrown away afterwards. The sandbox never holds the judge's
token or any other secret, so the code being checked cannot record a verdict.

## J-30  Owner sees how the work is going and what slows it down
Status: in
Actor: owner

For each project the owner sees how many targets were verified each day and by
which vendor, when the rest is likely to be done, how long a target takes from
ready to verified and how often work passes on the first try. They see where
the time goes, waiting for a worker, an agent working, the judge checking or
waiting for the owner, and the blockers ranked by how much work each one holds
back, with the longest chain of work that must run one after another. The
board's history can be filtered and read page by page.

## J-31  Owner steers the work
Status: in
Actor: owner

The owner can pause a project and resume it, move one target to the front so it
is taken next, and set how many sessions of each vendor the launcher may run at
once. Nothing else has to change for the board to follow.

## J-32  Agents say what got in their way and what would make the work better
Status: in
Actor: worker

At any moment an agent can tell the board what slowed it down or what it would
change, in the spec, in the project's setup, in its tools or in fig itself.
Every session ends with a short retrospective on the work it did. The owner
reads them per project, sees how many there are on each topic, and marks each
as noted, sent on or dismissed; complaints about fig itself from every project
are grouped into themes.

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

## J-34  What agents learn in every project improves fig itself
Status: in
Actor: owner

Complaints about fig from all projects are gathered in one place on the board
and grouped into themes by the overseer. The owner sends a theme to the project
that builds fig, where it arrives as a report like any other.

## J-35  Owner sees the product the spec describes as pictures
Status: in
Actor: owner

The owner sees the product drawn from its spec: how the journeys reach the
contracts and screens, each journey's flow step by step, the screens, the data
and how it connects, the lifecycles, the decisions and the glossary, and what
changed in each revision. Every picture can be moved and zoomed, also on a
phone, and has a text version.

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

## J-39  The spec always says what is true now
Status: in
Actor: author

The spec is changed where it says something, not by adding items that override
older ones, so an agent never reads two versions of one fact. The checker
refuses wording that points at what another item used to say. The board keeps
what each revision added, changed and removed, so the history is there without
being in the spec. When an item is removed, whoever publishes from the command
line is told which test files to delete with it, and the console names the
removed items when the owner publishes a draft.

## J-40  Agents use the board through typed tools and wait without polling
Status: in
Actor: worker

An agent session can use the board through tools its vendor's agent knows how
to call, with inputs checked against a schema and answers as data, instead of
reading command output. For waiting, until work is free, a card opens or the owner answers, it runs one
command in the background that returns when the thing happened.

## J-41  Owner hears about what needs them without watching the console
Status: in
Actor: owner

The owner connects a phone notification service or a chat channel once. The
board then tells them when a card needs them, when a journey or a whole project
is verified, when the judge has gone quiet with work waiting and when a review
has proposals. The owner chooses which of these they want.

