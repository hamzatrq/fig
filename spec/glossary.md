# Glossary

## G-1  Item
One entry in the spec with an ID, a title and a body. Journeys, terms,
decisions, entities, lifecycles, rules, contracts, screens, invariants and
examples are all items.

## G-2  Buildable item
A contract or a screen. These are the only items that turn into work.

## G-3  Target
One piece of work for one buildable item. Each buildable item in scope has two:
a test target (write its tests) and a build target (make those tests pass).

## G-4  Packet
Everything an agent is handed for one buildable item: the item, the journeys it
serves, the examples that check it and every item those link to.

## G-5  Worker
A coding agent session that claims targets and hands work in. It has a name it
chooses and a vendor.

## G-6  Vendor
The company whose model a worker runs on, as a short word such as `anthropic`,
`openai` or `google`.

## G-7  Judge
The program that checks out a submitted commit, runs the checks for the target
and reports a verdict. It is the only thing that can mark a target verified.

## G-8  Verdict
The judge's decision on one submission: pass or fail, with a report.

## G-9  Lock
The recorded content fingerprint of a test file at the moment its test target
was verified. A build that changes a locked file fails.

## G-10  Card
One thing in the owner's inbox: a question from a worker, an assumption the
board made, or a target that is stuck.

## G-11  Lease
The time a worker may hold a claimed target before the board takes it back.

## G-12  Attempt
One submission of a target to the judge.

## G-13  Owner
The person the software is being built for. Answers cards and decides scope.

## G-14  Author
Whoever edits the spec and publishes it to the board. Often the owner working
with an agent.

## G-15  Revision
A label for one published version of the spec, normally the git commit ID.

## G-16  In scope
A journey is in scope when its status is `in`. A buildable item is in scope when
it serves at least one journey that is in scope.

## G-17  Project
One product being built: its repository, its published spec and everything the
board holds about that spec. One board can hold several projects.

## G-18  Overseer
A long-running agent session that watches one project for the owner: it looks
into cards, drafts answers and maintains the spec.

## G-19  Sandbox
A fresh Linux machine made on demand, used for one job and then destroyed.

## G-20  Session
A worker the launcher started in a sandbox, from its start until it ends.

## G-21  Connection
A secret that lets fig use one of the owner's accounts: their Claude or Codex
subscription, or GitHub.

## G-22  Flow
The steps of one journey in order, written as a table inside the journey: who
acts at each step, what they do, the item that does it and the step that comes
next.

## G-23  Feedback
A short note from an agent about what slowed it down or what it would change,
about the spec, the project's setup, its tools, the work or fig itself.

## G-24  Retro
The feedback a session gives about its own work when it stops: what went well,
what slowed it down, what was unclear and what fig should change.

## G-25  Step-back review
A look at how a whole project is going, by a session that holds no target, to
find faster ways of getting the work done.

## G-26  Proposal
One idea from a step-back review: the problem it sees, what it would change, the
time it expects to save and the effort it takes.

## G-27  Theme
Feedback about fig from one or more projects that the overseer grouped because
it is about the same problem.

## G-28  Report
Something the owner, an agent or a review wants changed: a bug, a missing
feature, a problem between parts, a debt in the code, a setup problem or a
problem with fig. Every report ends as a change to a spec or is declined.

## G-29  Stage
Where a project is on its way: `discover`, `shape`, `detail` or `adopting`
before work is built, then `building`.

## G-30  Adoption
The stage of a project that already had code when fig met it, in which the code
is specced as it is and no worker may change it.

## G-31  Way in
One way a codebase can be used from outside: a page, an HTTP endpoint, a
command, a scheduled job or a message it listens for. Each names the item that
specs it.

## G-32  Disagreement
A card raised during adoption when existing code fails the tests of the spec
written for it, so the owner says whether the code or the spec is right.

## G-33  Draft
A spec saved to the board without being published. It makes no targets; the
console shows how it differs from the published spec.

## G-34  Notification channel
A phone notification service or chat channel the board posts to when something
needs the owner.

## G-35  fig's own project
The project on the board whose repository is fig itself. Reports about fig from
any project go there.
