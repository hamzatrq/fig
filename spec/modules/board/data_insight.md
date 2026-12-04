# board: data for insight and steering

## EN-214  Target history entry
Uses: EN-201, L-201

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
