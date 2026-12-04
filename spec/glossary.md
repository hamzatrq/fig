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
