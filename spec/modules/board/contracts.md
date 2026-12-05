# board: contracts

## C-201  Publish a spec
Serves: J-2, J-23, J-37, J-39
Uses: C-101, C-103, C-215, C-237, C-238, EN-108, EN-201, EN-205, EN-207, EN-223, L-201, L-205, G-15

`POST /api/spec` — roles: `author`, `owner`.

Request:

```
{"revision": "<label>", "files": {"<relative path>": "<file text>", ...}, "limits": {"item_words": 400}}
```

`revision` and `files` are required and not empty. `limits` is optional and
holds the settings of EN-108 for this spec; absent settings keep their defaults.

First the project's stage decides, as "publish" in the project stage lifecycle
says: a project in `discover` or `shape` is refused with 409
`NOT_READY_TO_BUILD` and nothing changes. Then the board checks the files
exactly as C-101 checks a directory holding them. With findings it changes
nothing and answers 422:

```
{"error": "SPEC_INVALID", "message": "...", "findings": [<finding>, ...]}
```

Without findings the published spec takes the place of the previous one as a
whole; the board keeps its files and limits exactly as they were sent. The
board then compares the target definitions C-103 would list with the
targets it has:

| Target | What happens |
|---|---|
| Defined now, not on the board | created |
| On the board with the same `input_hash` | untouched; its `deps` are updated |
| On the board with another `input_hash` | "spec changed" happens to it |
| On the board, no longer defined | removed |

Answer 200:

```
{"revision": "<label>", "items": 16, "created": ["C-1.test"], "changed": [], "removed": [], "unchanged": 0}
```

`created`, `changed` and `removed` list target IDs in natural order; `unchanged`
is a count. Targets of every kind, `journey` included, are handled alike.

Every accepted publish adds a revision record to the project. A project in
`detail` moves to `building`, and an activity entry of kind `staged` is
recorded.

## C-202  Claim a target
Serves: J-3, J-31, J-42
Uses: C-201, C-209, C-228, C-247, EN-104, EN-109, EN-201, EN-204, EN-205, EN-209, EN-215, L-201, R-201, I-201, G-5

`POST /api/claims` — role: `worker`.

Request: `{"worker": "<name>", "vendor": "<vendor>", "target": "<target ID>"}`.
`target` is optional.

In order:

1. If the worker already holds a target in `claimed` or `waiting`: when
   `target` is absent or names that target, the board answers with it again,
   and if it is `claimed` its lease starts afresh. When `target` names another
   target the board refuses with 409 `ALREADY_HOLDING`.
2. If the project's `paused` is true, nothing can be claimed, whether or not
   `target` is given.
3. If `target` is given: an unknown ID is refused with 404 `UNKNOWN_TARGET`; a
   target that is not `ready` with 409 `NOT_READY`; a target the claim rule
   refuses with 409 and the rule's code. Otherwise it is claimed.
4. If `target` is absent the board claims the first `ready` target the claim
   rule allows, looking at the targets in this order:
   1. those at the front of the queue, the most recently moved first;
   2. those of the first unfinished journey: its journey target, then the
      build targets and then the test targets of the items in its flow, each
      in natural order of their items. The first unfinished journey is the
      lowest-numbered journey in scope whose `done` in the status is false and
      that has a `ready` target in this group the claim rule lets this worker
      take;
   3. all others: build targets, then test targets, then journey targets, each
      in natural order of their items.

Answer 200 when a target is claimed or held:

```
{"target": <target>, "packet": <packet as JSON>, "reminder": "<text>", "feedback": ["<text>", ...]}
```

`packet` is the packet of the target's item from the published spec. `reminder`
is a short text that names the target ID and tells the worker what its job is
and is not for this kind of target; it differs between test, build and
journey targets. `feedback` is the target's feedback.

Answer 200 with `{"target": null, "in_progress": <number>, "paused": <true or false>}`
when nothing can be claimed, including when no spec has been published.
`paused` is the project's `paused`. `in_progress` is the number of targets in
`claimed` or `submitted`: work under way that may soon make a target
claimable. A target whose lease has ended counts as `ready`, not `claimed`; a
target in `waiting` is not counted. When `in_progress` is 0, nothing the worker
could claim will appear until the author, the owner or another worker acts.

## C-203  Hand work in
Serves: J-4, J-5
Uses: C-202, EN-201, EN-202, EN-203, EN-205, L-201, I-204

`POST /api/submissions` — role: `worker`.

Request: `{"worker": "<name>", "target": "<target ID>", "commit": "<commit ID>", "note": "<text>", "dispute": "<text>"}`.
`note` and `dispute` are optional.

Refusals: unknown target, 404 `UNKNOWN_TARGET`; the refusals of the target
lifecycle for "submit" and "dispute", 409 with the lifecycle's code.

Without `dispute`: `commit` must be 40 lower-case hex characters, otherwise 400
`BAD_COMMIT`. "submit" happens to the target. Answer 200:
`{"target": <target>, "submission": <submission>}`.

With `dispute`, a text of 1 to 2000 characters that says which locked test or
which part of the packet is wrong and gives a concrete case: `commit` is not
needed, "dispute" happens to the target and an escalation card is created.
Answer 200: `{"target": <target>, "card": <card>}`.

An escalation card has `kind` `escalation`, the target and worker, `blocking`
true and `recommended` `resume`. Its options are `resume` with label
"Try again" and, only when the target is a build target, `reopen_tests` with
label "Rewrite the tests". For a dispute, `question` is
"<worker> says <target ID> cannot be completed as specified." and `detail` is
the dispute text. For a spent attempt budget, `question` is
"<target ID> did not pass after <attempts> attempts." and `detail` is the last
report.

## C-204  The judge's queue
Serves: J-4, J-20
Uses: C-203, EN-205, EN-206, EN-209

`GET /api/judge/queue` — role: `runner`.

Answer 200: `{"queue": [<queue entry>, ...]}` with one entry for every pending
submission, in order of submission ID. An empty queue is `{"queue": []}`. Each
entry's `base` is its project's `base`: the commit the judge expects the
hand-in to contain.

## C-205  Record a verdict
Serves: J-4, J-5, J-20, J-30
Uses: C-204, C-203, EN-201, EN-202, EN-203, EN-205, EN-209, EN-227, L-201, I-202, I-203, I-204

`POST /api/verdicts` — role: `runner`.

Request:

```
{"submission": 12, "result": "pass", "report": "<text>", "base": "<commit or null>", "locks": {"<path>": "<fingerprint>"},
 "code": "TESTS_FAILED", "timing": {"setup_seconds": 40, "checks_seconds": 12, "tests_seconds": 95}}
```

`result` is `pass`, `fail` or `stale`. `report` is required; only its last
20000 characters are kept. `base` is optional: the project's `base` the judge
judged against, a commit ID or `null`. `locks` is required and not empty for a pass on a
test or journey target and ignored otherwise. `code` and `timing` are optional and may be
`null`: `code` is 1 to 40 capital letters, digits and `_`; `timing` holds the
three fields shown, each a whole number of at least 0. Any other form is
refused with 400 `BAD_REQUEST`. A verdict that is recorded stores both on the
submission, `null` when absent, and sets its `judged_at` to now.

| Situation | Answer |
|---|---|
| No submission has that ID | 404 `UNKNOWN_SUBMISSION` |
| The submission is not `pending` | 409 `INVALID_STATE` |
| `base` is given and is not the project's `base` | 409 `BASE_MOVED` |
| `stale` while the project's `base` is `null` | 409 `NO_BASE` |
| Pass on a test or journey target without `locks` | 400 `LOCKS_REQUIRED` |

Otherwise "verdict pass", "verdict fail" or "stale" happens to the submission's
target and the report becomes its `last_report`. A pass also makes the
submission's commit the project's `base`. A `stale` result means the hand-in
did not contain the project's `base`: the target goes back to `ready` with
`worker` and `vendor` cleared and `commit` kept, so the next claimer can rebase
it; the hand-in costs no attempt, no card is opened, and an activity entry of
kind `stale` is recorded. A refused verdict records nothing, and the submission
stays `pending`. When the fail spends the attempt
budget, an escalation card is created as C-203 describes.

Answer 200:

```
{"target": <target>, "submission": <submission>, "unblocked": ["<target ID>", ...], "card": <card or null>}
```

`submission` is the submission after the verdict. `unblocked` lists, in
natural order, the targets that became `ready` because of this verdict.

## C-206  Ask the owner a question
Serves: J-6
Uses: C-202, EN-201, EN-202, EN-204, EN-205, L-201, L-202, R-202, I-205

`POST /api/questions` — role: `worker`.

Request:

```
{"worker": "<name>", "target": "<target ID>", "question": "<text>",
 "options": [{"key": "a", "label": "<text>"}, {"key": "b", "label": "<text>"}],
 "recommended": "a", "flip": "<text>", "blocking": true}
```

`target` and `flip` are optional; `blocking` defaults to false.

A question is refused with 400 `BAD_QUESTION` when: `question` is empty or
longer than 500 characters; there are fewer than 2 or more than 4 options; a
key is not 1 to 20 characters of lower-case letters, digits and `_`, or is
used twice; a label is empty or longer than 120 characters; `recommended` is
not one of the keys; or `blocking` is true and there is no `target`.

When `target` is given it must exist (404 `UNKNOWN_TARGET`) and be held in
`claimed` by this worker (409 `NOT_YOUR_CLAIM`).

The question rule then decides the card's kind and status and what happens to
the target. Answer 201:

```
{"card": <card>, "questions_used": 3, "question_budget": 20}
```

`questions_used` counts the cards of kind `question` created so far, this one
included.
