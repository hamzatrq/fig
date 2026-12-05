# board: data for insight and steering

## EN-214  Target history entry
Uses: EN-201

The board records one history entry for every event of the target lifecycle
that changes a target's state, whether a request named the event or the board
raised it itself. An event that leaves the target in the state it was in, or
that is refused, records nothing. As JSON:

```
{"target": "C-1.test", "event": "claim", "from": "ready", "to": "claimed",
 "at": "2026-12-03T10:00:00Z", "worker": "ann", "vendor": "anthropic"}
```

| Field | Meaning |
|---|---|
| `target` | the target ID |
| `event` | the event's name as the target lifecycle writes it, such as `dependencies verified`, `claim`, `verdict pass` or `spec changed` |
| `from`, `to` | the states before and after the event |
| `at` | the board's time of the event |
| `worker`, `vendor` | the target's `worker` and `vendor` after the event; when the event cleared them, the values they had just before it; `null` when there were none |

A target is created in `blocked` and its first entry is the one that makes it
`ready`; a target that has no deps gets that entry the moment it is created.

Each project has its own history. Entries are kept in the order they were
recorded; entries with the same `at` keep that order. Entries outlive their
target: when a target is removed its entries stay.

## EN-215  Front of the queue
Uses: EN-201, EN-209

Each project has a list of target IDs the owner moved to the front, the most
recently moved first. A target is in the list at most once: moving it again puts
it first. A target leaves the list when it is claimed and when it is removed.
Nothing else changes the list; a target in it whose state changes for another
reason, such as a spec change, stays in it.

## EN-224  Owner settings
Uses: EN-212, D-19

Settings the owner changes in the console. They belong to the whole board and
survive a restart. As JSON:

```
{"limits": {"anthropic": 1, "openai": 1},
 "channels": {"ntfy": {"set": false, "updated_at": null},
              "slack": {"set": false, "updated_at": null}},
 "events": ["card", "journey", "project", "judge_quiet", "proposals"],
 "fig_project": null, "review_slowdown": 30}
```

| Field | Meaning | Default |
|---|---|---|
| `limits` | for each of `anthropic` and `openai`, how many launched worker sessions of that vendor may run at once over all projects: a whole number from 0 to 10; sessions started for a step-back review are not counted and are not limited | 1 each |
| `channels` | for `ntfy` and `slack`, whether an address is set and when it was last set or removed | not set |
| `events` | the notification events the owner wants, a list without repeats of `card`, `journey`, `project`, `judge_quiet` and `proposals`, always in that order | all five |
| `fig_project` | the ID of fig's own project on this board, or `null` | `null` |
| `review_slowdown` | the slowdown, as a percentage, that opens a step-back review by itself: a whole number from 10 to 500 | 30 |

A channel's address is a secret kept like a connection: no answer and no
activity entry ever contains it. An address is 1 to 2000 characters and starts
with `https://`, or with `http://localhost` or `http://127.0.0.1` followed by
`:` or `/`, for a receiver on the board's own machine.

## EN-227  Activity texts

These activity kinds, about targets and cards, are recorded as follows.
`target` is the target the event happened to, for cards the card's target, and
otherwise null.

| `kind` | Recorded when | `text` |
|---|---|---|
| `synced` | a publish is accepted, after the entries of its targets | `The spec was published as <revision>.` |
| `removed` | a publish removes a target | `<target> was removed from the spec.` |
| `reset` | "spec changed" happens to a target | `<target> was reset because its spec changed.` |
| `claimed` | "claim" happens | `<worker> claimed <target>.` |
| `submitted` | "submit" happens | `<worker> handed in <target>.` |
| `passed` | "verdict pass" happens | `<target> passed.` |
| `failed` | "verdict fail" happens | `<target> failed attempt <attempts>.` |
| `expired` | "lease expired" happens | `The claim of <target> by <worker> expired.` |
| `escalated` | an escalation card is opened | `<target> was escalated to the owner.` |
| `resumed` | "owner resumes" happens | `The owner let <target> try again.` |
| `reopened` | "owner reopens tests" happens | `The owner reopened the tests of <item ID>.` |
| `asked` | a question card is made; an assumption card | `<worker> asked the owner a question.`; `<worker> asked a question; the board assumed <key>.` |
| `answered` | the owner or the overseer answers a card | `The owner answered card <ID>.` or `The overseer answered card <ID>.` |
| `stale` | the runner gives a hand-in back as stale | `<target> was not on top of <short base>; hand it in again.`, where `<short base>` is the first 7 characters of the project's `base` |

A baseline check makes the same events happen as any work, with the worker
`baseline`, and records the same entries; a failed one records `disagreed`
instead of `escalated`.

## EN-229  Activity texts for journeys and the owner's actions
Uses: EN-228

These activity kinds are recorded as follows, with `target` null.

| `kind` | Recorded when | `text` |
|---|---|---|
| `journey_passed` | a journey's run passes, as below | `<journey ID> passed end to end.` |
| `journey_failed` | a journey's run fails, as below | `<journey ID> failed end to end.` |
| `stop_requested` | the owner stops a session, in its project | `The owner asked <worker> to stop.` |
| `token_made` | the board makes a token, in the first project | `New <role> token.` |
| `note` | the owner sends the overseer a note | `The owner sent note <id>.` |
| `note_read` | the overseer marks a note read | `The overseer read note <id>.` |
| `journey_moved` | the owner moves a journey in the project's draft | `<journey ID> moved to <status> in the draft.` |
| `reviews_opened_all` | the owner steps back in every project; in each project where a review opened | `The owner opened step-back review <review ID> in every project.` |

For `journey_passed` and `journey_failed`, an entry is recorded for the first
current run, and for a current run whose result differs from the current run
before it.
