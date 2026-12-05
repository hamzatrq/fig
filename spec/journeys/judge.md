# Journeys: judging, merging and starting sessions

## J-4  Worker hands work in and the judge decides whether it is done
Status: in
Actor: worker

The agent commits its work and tells the board which commit to look at. The
judge checks that commit out, runs the checks for the target, and reports pass
or fail. Only a pass marks the target verified and unblocks what depends on it.
Tests that passed are locked: a later build may not edit them.

## J-20  Work is judged on top of the latest verified work
Status: in
Actor: worker

Workers in several modules hand work in at the same time. The judge takes
hand-ins one at a time, and only judges one that already contains every piece of
work verified before it. Any other comes back to its worker to bring up to date
and hand in again, at no cost to its attempts. So no two pieces of work each pass
alone and then break together.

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

## J-29  Every check runs in a fresh sandbox made from the project's own setup
Status: in
Actor: owner

The judge does not need the project's tools installed. Each handed-in commit is
checked in a new sandbox prepared by the setup commands the project lists, and
the sandbox is thrown away afterwards. The sandbox never holds the judge's
token or any other secret, so the code being checked cannot record a verdict.

## J-42  A journey is done only when it works end to end
Status: in
Actor: owner

Every journey in scope has a flow: the steps a person or an agent takes, each
with the item that does it. Before its items are built, a journey test is written
from that flow and locked. It goes through the steps the way the actor would, by
the command line, the board's interface or the browser, and fails until the
items exist. The judge runs every journey test on the latest code. A journey
counts as done only when its test passes. When every item of a journey is built
and its test still fails, the gap between the items becomes a report. Workers
are given the items of the first unfinished journey before others, so one
journey works end to end early, then the next.
