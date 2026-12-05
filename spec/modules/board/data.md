# board: data

## EN-201  Target on the board
Uses: EN-105, G-3, G-11, G-12

A target on the board is a target definition plus its live state. As JSON:

| Field | Meaning |
|---|---|
| `id`, `item`, `kind`, `module`, `deps`, `input_hash` | as in the target definition |
| `state` | one of `blocked`, `ready`, `claimed`, `submitted`, `waiting`, `verified`, `escalated` |
| `attempts` | submissions made since the last reset, not counting those given back as stale |
| `attempt_budget` | the setting of that name |
| `worker`, `vendor` | name and vendor of the worker who holds it or last submitted it; both `null` when nobody does |
| `lease_expires_at` | time the claim ends, or `null` when the state is not `claimed` |
| `commit` | commit ID of the latest submission since the last reset, or `null` |
| `last_report` | report of the latest verdict since the last reset, or `null` |

Besides these fields the board keeps for each target:

- its feedback: a list of texts, oldest first, since the last reset. A failed
  verdict adds its report, unchanged. An owner's note adds the text
  `Owner's note: <note>`;
- for a test or journey target, its locks: the file fingerprints the judge recorded when it
  was verified.

Resetting a target means: `attempts` 0; `worker`, `vendor`, `commit` and
`last_report` `null`; feedback and locks emptied; a submission still waiting for
a verdict becomes void.

All times in the board's JSON are UTC in the form `2026-12-03T10:15:00Z`.

## EN-202  Card
Uses: G-10, G-18

| Field | Meaning |
|---|---|
| `id` | a number, increasing in order of creation |
| `kind` | `question`, `assumption`, `escalation` or `disagreement` |
| `status` | `open` or `answered` |
| `target` | target ID the card is about, or `null` |
| `worker` | name of the worker who caused the card, or `null` |
| `question` | what is being asked, in plain words |
| `options` | list of `{"key": ..., "label": ...}` |
| `recommended` | key of the suggested option |
| `flip` | what would change the recommendation, or `null` |
| `blocking` | whether work on the target waits for the answer |
| `detail` | longer text behind the question, or `null` |
| `answer` | key of the chosen option, or `null` while open |
| `note` | the note given with the answer, or `null` |
| `answered_by` | `owner`, `overseer`, `budget`, or `null` while open |
| `draft` | the overseer's recommended answer, `{"option": <key>, "reasoning": <text>, "at": <time>}`, or `null` when it has drafted none |
| `created_at`, `answered_at` | times; `answered_at` is `null` while open |

## EN-203  Submission
Uses: G-12

| Field | Meaning |
|---|---|
| `id` | a number, increasing in order of creation |
| `target` | target ID |
| `worker` | who submitted |
| `commit` | the commit ID to judge: 40 lower-case hex characters |
| `note` | free text from the worker, or `null` |
| `status` | `pending`, `passed`, `failed` or `void` |
| `created_at` | time |
| `code` | the code the judge gave with the verdict, such as `TESTS_FAILED`, or `null` |
| `timing` | the seconds the judge reported spending, `{"setup_seconds": <n>, "checks_seconds": <n>, "tests_seconds": <n>}`, or `null` |
| `judged_at` | time the verdict was recorded, or `null` while there is none |

## EN-204  Board settings

| Setting | Default | Meaning |
|---|---|---|
| `attempt_budget` | 3 | submissions a target may fail before it is escalated |
| `lease_minutes` | 60 | how long a claim lasts |
| `question_budget` | 20 | question cards the board will put to the owner |
| `require_different_vendor` | true | whether a build must come from another vendor than its tests |

## EN-205  Roles, tokens and errors
Uses: D-4

Every request except the two public ones carries `Authorization: Bearer <token>`.
The token decides the role. Each contract names the roles it allows.

Every refusal has a JSON body `{"error": "<CODE>", "message": "<one sentence>"}`.

| Situation | HTTP status | `error` |
|---|---|---|
| No token, or a token that belongs to no role | 401 | `UNAUTHORIZED` |
| The role is not allowed on this endpoint | 403 | `FORBIDDEN` |
| The body is not a JSON object, a required field is missing, or a field has the wrong type or form | 400 | `BAD_REQUEST` |

A contract may name more specific codes; where it does, those apply.

Worker names and vendor names are 1 to 64 characters from letters, digits,
`_`, `.` and `-`.

## EN-206  Judge queue entry
Uses: EN-203, EN-209, G-9

One submission waiting for a verdict, as the judge receives it:

| Field | Meaning |
|---|---|
| `submission` | submission ID |
| `project` | ID of the project the submission belongs to |
| `repo` | that project's repository address, or `null` when it has none |
| `target`, `item`, `kind`, `module` | which target, of which item |
| `commit` | commit ID to check |
| `examples` | IDs of the examples that check the item, in natural order |
| `locked` | for a build target, the locks of the item's test target, as `{"<path>": "<fingerprint>"}`; for a test or journey target `{}` |
| `regression` | for a build target, the locks of the test target of every other item whose build target is verified, in the same form; for a test or journey target `{}`. A journey target's locks are never in it |
| `base` | the project's `base` when the queue was read |

## EN-207  Activity entry
Uses: EN-227

One line of the board's history: `{"at": <time>, "kind": <word>, "target": <target ID or null>, "text": <one sentence>}`.

`kind` is one of:

| Kinds | About |
|---|---|
| `synced`, `removed`, `reset` | publishing |
| `claimed`, `submitted`, `passed`, `failed`, `expired`, `fronted` | targets and their work |
| `escalated`, `resumed`, `reopened`, `disagreed` | work that came to the owner |
| `asked`, `answered`, `drafted` | cards |
| `started`, `ended`, `stop_requested` | launched sessions |
| `token_made` | the board's own tokens |
| `paused`, `continued`, `staged`, `adopted` | the project as a whole |
| `note`, `note_read` | the owner's notes to the overseer |
| `feedback`, `retro`, `reported`, `report_closed` | what agents and the owner said |
| `review_opened`, `reviews_opened_all`, `proposed`, `review_done` | step-back reviews |
| `draft_saved`, `journey_moved`, `notified`, `notify_failed` | drafts and notifications |

The activity texts give the `target` and `text` of the kinds they list.

## EN-208  Automatic target events
Uses: EN-201

Some events of the target lifecycle are raised by the board itself.

A target is created in `blocked`. Whenever a target is in `blocked` and every
target in its `deps` is `verified`, the event "dependencies verified" happens at
once; so a target without deps is `ready` as soon as it exists.

Whenever a target leaves `verified`, the event "dependency lost" happens to
every target that has it in `deps`. For targets in a state with no row for that
event, nothing happens.

"lease expired" happens to a claimed target when a request reaches the board
after its `lease_expires_at`; the board applies it before handling that request.

"tests reopened" happens to the test target of an item when "owner reopens
tests" happens to the item's build target.
