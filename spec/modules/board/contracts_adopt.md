# board: contracts for adopting existing code

## C-239  Ways in and the end of adoption
Serves: J-37
Uses: EN-225, R-205, L-205, L-201, EN-202, EN-209, EN-205, EN-207, R-203, C-240, C-208, C-215

These endpoints act on one project, in any stage.

`POST /api/adoption/ways` — roles: `overseer`, `author`, `worker`. Request
`{"ways": [{"key": "GET /api/orders", "kind": "endpoint", "area": "orders", "item": "C-1"}, ...]}`
with 1 to 500 ways; `item` may be absent or `null`. A way in the wrong form, or
two ways with one key, is refused with 400 `BAD_REQUEST` and nothing changes.
Otherwise each way takes the place of the project's way with the same key,
keeping its `created_at`, or is added. Answer 200 `{"ways": [<way in>, ...]}`:
all the project's ways in, in order of key.

`DELETE /api/adoption/ways?key=<key>` — the same roles. A key no way in has is
refused with 404 `UNKNOWN_WAY`. Answer 200 with the remaining ways in, as above.

`GET /api/adoption` — all project roles. Answer 200:

```
{"stage": "adopting", "ways": [<way in>, ...],
 "areas": [{"area": "orders", "build_targets": 4, "verified": 2, "settled": 3, "share": 0.75, "adopted": false}],
 "disagreements_open": 1, "ready": false,
 "missing": ["Area orders has 3 of 4 build targets settled.", "Disagreements open: 1."]}
```

`ways` are in order of key and `areas` in order of name. `ready`, `missing`,
the areas and their figures are as the adoption gate gives them;
`disagreements_open` counts the open cards of kind `disagreement`.

`POST /api/adoption/finish` — role: `owner`. When the adoption gate says the
project is not ready, the answer is 409 `NOT_READY` with `missing` in the body
beside `error` and `message`, and nothing changes. Otherwise "adoption
finished" happens to the project, an activity entry of kind `adopted` is
recorded. Then every target that is `escalated` with its last `disagreement`
card answered `after_adoption` goes through "owner resumes" of the target
lifecycle: it becomes `ready` with `attempts` 0 and `worker` and `vendor`
`null`, and that card's note, when it has one, joins its feedback as an owner's
note. Answer 200
`{"project": <project>, "resumed": ["<target ID>", ...]}`, the targets in
natural order.

## C-240  Baseline checks and disagreements
Serves: J-37
Uses: R-201, L-201, L-205, EN-201, EN-202, EN-203, EN-206, EN-209, EN-205, EN-207, R-203, C-202, C-205, C-215, G-32

While a project is in `adopting`, the claim rule refuses its build targets to
every worker with `ADOPTING`. The judge checks them against the existing code
instead.

`GET /api/baseline` — role: `runner`. Answer 200
`{"baseline": [{"project", "repo", "branch", "target", "locked", "regression"}, ...]}`:
one entry for every `ready` build target of every project in `adopting`,
projects in order of creation and targets in natural order. `repo`, `locked`
and `regression` mean what they mean in a judge queue entry; `branch` is the
project's branch.

`POST /api/baseline/<target>` — role: `runner`. It acts on one project. Request:

```
{"result": "fail", "commit": "<commit ID>", "report": "<text>", "code": "TESTS_FAILED", "timing": {"setup_seconds": 40, "checks_seconds": 0, "tests_seconds": 12}}
```

`result` is `pass` or `fail`; `commit` 40 lower-case hex characters, otherwise
400 `BAD_COMMIT`; `report` is required and only its last 20000 characters are
kept; `code` and `timing` are optional and have the form a verdict gives them.

| Situation | Answer |
|---|---|
| The project has no such target | 404 `UNKNOWN_TARGET` |
| The project is not in `adopting` | 409 `NOT_ADOPTING` |
| The target is not a build target in `ready` | 409 `NOT_READY` |

On `pass` these events happen to the target, for the worker `baseline` with
vendor `fig`: "claim" as a baseline check, "submit" with the commit, and
"verdict pass" with the report, code and timing. On `fail`: "claim" as a
baseline check, then "dispute", which opens a card of kind `disagreement` with
`worker` `baseline`, `blocking` true, the question
`The existing code fails the tests of <item ID>. Which is right?`, options
`after_adoption` "The spec is right: change the code after adoption" and
`change_spec` "The code is right: change the spec", `recommended`
`change_spec`, `flip` null and the report as `detail`. The report becomes the
target's `last_report` and an activity entry of kind `disagreed` is recorded.
No submission is made, the target's `commit` stays `null`, and the result's
`code` and `timing` are kept nowhere.

A target verified by a baseline pass counts as verified wherever the board
counts verified targets, in progress and in the notifications that a journey or
the project is verified, except in these figures, which measure agents' work: the
first-try and attempt figures of quality, the per-vendor counts of
progress, and the slowdown check that opens reviews.

Answer 200 `{"target": <target>, "unblocked": ["<target ID>", ...], "card": <card or null>}`,
`unblocked` as a verdict gives it and `card` the disagreement card.
