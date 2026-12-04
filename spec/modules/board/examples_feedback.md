# board: examples for feedback, reviews, themes and reports

## G-54  The feedback examples' setting
Uses: G-40, G-41

The cast of G-40 and G-41 is used. The
board's clock is a fake clock; a time without a date is on 2026-12-03, in UTC.
Every example starts from a board with the shop spec published in `main` as
`r1`, and nothing else unless it says so. "Fig's own project is `cafe`" means
the owner set the owner setting `fig_project` to `cafe`.

## E-730  An agent gives feedback
Checks: C-231
Uses: G-54

Given `ann` holds `C-1.test`
When `main`'s worker token posts feedback with `about` `spec`, `text` `E-2 and E-3 disagree on the fee`, `target` `C-1.test`, `worker` `ann` and `vendor` `anthropic`
Then the answer is 201 with feedback `id` 1, `state` `new`, `report` null, `target` `C-1.test`, `worker` `ann` and `vendor` `anthropic`
And the status's `recent` starts with an entry of kind `feedback`

## E-731  Feedback that is refused
Checks: C-231
Uses: G-54

Given nothing more
When `main`'s worker token posts feedback with `about` `mood`; with an empty `text`; with a `text` of 2001 characters; with `target` `C-9.test`; and the owner posts valid feedback
Then the answers are 400 `BAD_REQUEST` three times, 404 `UNKNOWN_TARGET` and 403 `FORBIDDEN`
And the owner's list of feedback has `total` 0

## E-732  The owner reads feedback page by page
Checks: C-231
Uses: G-54

Given `main`'s worker token gave feedback 1 about `spec`, 2 about `fig` and 3 about `spec`, in that order
When the owner reads `/api/feedback?about=spec&size=1`, then `/api/feedback?state=gone`, and a worker token reads `/api/feedback`
Then the first answer has `feedback` holding only feedback 3, `page` 1, `pages` 2 and `total` 2
And the second answer is 400 `BAD_REQUEST` and the third 403 `FORBIDDEN`

## E-733  Sending feedback on makes a report
Checks: C-231
Uses: G-54

Given `main`'s worker token gave feedback 1 about `spec` with text `The fee table has no gift row`
When the owner changes feedback 1 to `noted`, then to `sent`, then to `dismissed`
Then the first two answers are 200 and feedback 1 ends `sent` with `report` `{"project": "main", "id": 1}`
And the third answer is 409 `INVALID_STATE`
And report 1 of `main` is `open` with `kind` `improvement`, `title` `Feedback 1 about spec`, `text` `The fee table has no gift row`, `by` `owner` and `source` `{"type": "feedback", "id": 1}`

## E-734  Feedback about fig needs fig's own project
Checks: C-231
Uses: G-54

Given `main`'s worker token gave feedback 1 about `fig`, and the owner setting `fig_project` is null
When the owner changes feedback 1 to `sent`, and then to `new`
Then the first answer is 409 `NO_FIG_PROJECT`, the second 400 `BAD_REQUEST`, and feedback 1 is still `new`

## E-735  A worker gives a retro
Checks: C-231
Uses: G-54

Given `ann` handed in `C-1.test`, which was verified, and then handed in `C-2.test`, which failed
When `main`'s worker token posts a retro with `worker` `ann`, `vendor` `anthropic` and only `went_well` `The packets were short`
Then the answer is 201 with `targets` `["C-1.test", "C-2.test"]`, `journeys` `["J-1", "J-2"]`, `went_well` `The packets were short` and `slowed_me`, `unclear` and `fig_should` `""`
And the owner's `/api/retros` has `total` 1, and the status's `recent` starts with an entry of kind `retro`

## E-736  Retros that are refused
Checks: C-231
Uses: G-54

Given nothing more
When `main`'s worker token posts a retro with all four answers empty; one with `unclear` of 2001 characters; and the owner posts a retro with `went_well` `fine`
Then the answers are 400 `BAD_REQUEST`, 400 `BAD_REQUEST` and 403 `FORBIDDEN`

## E-740  The owner asks for a step-back review
Checks: C-232
Uses: G-54

Given nothing more
When the owner posts `/api/reviews` with `reason` `Builds got slower`; the overseer then posts `/api/reviews`; and a worker token posts `/api/reviews`
Then the first answer is 201 with review `id` 1, `trigger` `owner`, `reason` `Builds got slower`, `state` `open`, `worker` null and `proposals` 0
And the second is 409 `REVIEW_OPEN` and the third 403 `FORBIDDEN`
And the status's `recent` starts with an entry of kind `review_opened`

## E-741  Taking a review hands over the brief
Checks: C-232
Uses: G-54

Given review 1 of `main` is `open` and `main`'s worker token gave feedback 1 about `setup`
When `main`'s worker token takes review 1 as `claude-8`, then again as `claude-8`, then as `codex-9`
Then the first answer is 200 with `review` in state `working` with `worker` `claude-8`, and `feedback` holding feedback 1
And its `progress`, `quality` and `blockers` equal what the owner reads at `/api/progress?days=14`, `/api/quality` and `/api/blockers?days=7`
And its `spec` has `items_by_kind` `{"journey": 3, "term": 1, "entity": 1, "lifecycle": 1, "rule": 1, "contract": 3, "screen": 1, "invariant": 1, "example": 4}`
And the second answer is 200 with the same review, and the third is 409 `INVALID_STATE`

## E-742  Proposing and finishing
Checks: C-232
Uses: G-54

Given `claude-8` took review 1 of `main`
When `claude-8` proposes `title` `Cache the sandbox`, `problem` `Setup takes 6 minutes per check`, `change` `Keep a warm image`, `gain` `5 minutes per check`, `effort` `medium`, `kind` `setup`; `codex-9` proposes the same; `claude-8` proposes with `effort` `huge`; and `claude-8` finishes with `summary` `One proposal`
Then the answers are 201 with proposal `id` 1 in state `new`, 409 `NOT_YOUR_REVIEW`, 400 `BAD_REQUEST` and 200
And review 1 is `done` with `summary` `One proposal`, `proposals` 1 and a `done_at`
And a proposal from `claude-8` after that is 409 `INVALID_STATE`

## E-743  The owner accepts and declines proposals
Checks: C-232
Uses: G-54

Given review 1 of `main` holds proposal 1 of kind `checks`, proposal 2 of kind `tool` and proposal 3 of kind `fig`, and the owner setting `fig_project` is null
When the owner accepts proposal 1; declines proposal 2 with `note` `Not now`; accepts proposal 3; accepts proposal 1 again; and the overseer declines proposal 3
Then the answers are 200, 200, 409 `NO_FIG_PROJECT`, 409 `INVALID_STATE` and 403 `FORBIDDEN`
And proposal 1 is `accepted` with `report` `{"project": "main", "id": 1}`; report 1 has `kind` `setup`, proposal 1's title, `by` `owner` and `source` `{"type": "proposal", "id": 1}`
And report 1's `text` is `Problem: <problem>`, `Change: <change>` and `Gain: <gain>` of proposal 1, on three lines
And proposal 2 is `declined` with `note` `Not now`, and proposal 3 is still `new`
And `/api/proposals?review=1&state=new` lists only proposal 3

## E-744  Work that slows down opens a review
Checks: C-232
Uses: G-54

Given no review was ever opened in `main`; `C-1.test`, `C-2.test` and `S-1.test` reached `verified` between 2026-11-24 and 2026-11-26, each 2 hours after its last entry into `ready`; `C-1.build` and `C-2.build` reached `verified` on 2026-12-01 and 2026-12-02, each 3 hours after its last entry into `ready`
And `S-1.build` last entered `ready` at 07:00 and is handed in
When the runner records a pass for `S-1.build` at 10:00
Then `main` has review 1 with `trigger` `slowdown`, `state` `open` and `reason` `Targets took 3.0 hours from ready to verified in the last 5 days, against 2.0 hours in the 5 days before.`

## E-745  A small slowdown opens no review
Checks: C-232
Uses: G-54

Given no review was ever opened in `main`; `C-1.test`, `C-2.test` and `S-1.test` reached `verified` between 2026-11-24 and 2026-11-26, each 2 hours after its last entry into `ready`; `C-1.build` and `C-2.build` reached `verified` on 2026-12-01 and 2026-12-02, each 2.5 hours after its last entry into `ready`
And `S-1.build` last entered `ready` at 07:30 and is handed in
When the runner records a pass for `S-1.build` at 10:00
Then `/api/reviews` of `main` is `{"reviews": []}`

## E-746  No second review within 7 days
Checks: C-232
Uses: G-54

Given `C-1.test`, `C-2.test` and `S-1.test` of `main` reached `verified` between 2026-11-24 and 2026-11-26, each 2 hours after its last entry into `ready`; `C-1.build` and `C-2.build` reached `verified` on 2026-12-01 and 2026-12-02, each 3 hours after its last entry into `ready`
And `S-1.build` last entered `ready` at 07:00 and is handed in, and a review of `main` that the owner opened on 2026-11-28 is `done`
When the runner records a pass for `S-1.build` at 10:00
Then `main` still has only that one review

## E-750  Feedback about fig from every project
Checks: C-233
Uses: G-54

Given the shop spec is published in `cafe` too; `main`'s worker token gave feedback 1 about `fig` and 2 about `spec`; then `cafe`'s worker token gave feedback 3 about `fig`
When the owner reads `/api/fig-feedback`, `cafe`'s overseer token reads it, and `cafe`'s worker token reads it
Then the first two answers hold feedback 3 with `project` `cafe` and `theme` null, then feedback 1 with `project` `main` and `theme` null
And the third answer is 403 `FORBIDDEN`

## E-751  The overseer groups feedback into a theme
Checks: C-233
Uses: G-54

Given feedback 1 of `main` and 3 of `cafe` are about `fig`, and feedback 2 of `main` is about `spec`
When `main`'s overseer posts a theme `Checks are slow` with feedback `main` 1; changes theme 1 with feedback `cafe` 3; posts a theme `Other` with feedback `main` 1; and posts a theme `Spec` with feedback `main` 2
Then the first answer is 201 with theme `id` 1 in state `open`, and the second 200 with `feedback` `[{"project": "main", "id": 1}, {"project": "cafe", "id": 3}]`
And the third answer is 409 `IN_OTHER_THEME` and the fourth 404 `UNKNOWN_FEEDBACK`
And `/api/fig-feedback` shows `theme` 1 on both, and `/api/themes` lists only theme 1

## E-752  Sending a theme to fig's own project
Checks: C-233
Uses: G-54

Given theme 1 holds feedback 1 of `main`, text `Checks are slow in sandboxes`, and feedback 3 of `cafe`, text `Setup runs every time`, and fig's own project is `cafe`
When the owner sends theme 1, and then changes its title
Then the first answer is 200 with theme 1 `sent` and `report` `{"project": "cafe", "id": 1}`, and the second is 409 `INVALID_STATE`
And report 1 of `cafe` has `kind` `fig`, `title` `Checks are slow`, `from_project` null, `source` `{"type": "theme", "id": 1}` and the text `main: Checks are slow in sandboxes`, a blank line, `cafe: Setup runs every time`
And feedback 1 of `main` and 3 of `cafe` are `sent` with that `report`

## E-753  Sending needs fig's own project, and dismissing
Checks: C-233
Uses: G-54

Given theme 1 is `open` and the owner setting `fig_project` is null
When the owner sends theme 1; `main`'s overseer sends it; and `main`'s overseer dismisses it
Then the answers are 409 `NO_FIG_PROJECT`, 403 `FORBIDDEN` and 200 with theme 1 `dismissed`

## E-760  The owner reports a bug
Checks: C-234
Uses: G-54

Given nothing more
When the owner posts a report with `kind` `bug`, `title` `Gift orders charge a fee` and `text` `A gift order of 10 was charged 5.`
Then the answer is 201 with report `id` 1, `state` `open`, `by` `owner`, `source` null, `from_project` null, `revision` null and `closed_at` null
And the status's `recent` starts with an entry of kind `reported`

## E-761  Reports that are refused
Checks: C-234
Uses: G-54

Given nothing more
When the owner posts a report of kind `idea`; one with a `title` of 121 characters; one with an empty `text`; and the runner posts a valid report
Then the answers are 400 `BAD_REQUEST` three times and 403 `FORBIDDEN`

## E-762  A report about fig goes to fig's own project
Checks: C-234
Uses: G-54

Given fig's own project is `cafe`
When `main`'s worker token posts a report of kind `fig` titled `fig sync is slow`
Then the answer is 201 with `from_project` `main` and `by` `worker`
And `/api/reports?project=cafe` read by the owner lists it, and `main`'s `/api/reports` has `total` 0

## E-763  The overseer takes a report and closes it with a revision
Checks: C-234
Uses: G-54

Given report 1 of `main` is `open`
When the overseer takes it; takes it again; the author publishes the shop spec as `r2`; the overseer marks it done with revision `r9`; and then with revision `r2`
Then the answers are 200 with `state` `working`, 409 `INVALID_STATE`, 409 `UNKNOWN_REVISION`, and 200 with `state` `specced`, `revision` `r2` and a `closed_at`
And the status's `recent` starts with an entry of kind `report_closed`

## E-764  Declining a report
Checks: C-234
Uses: G-54

Given report 1 of `main` is `open`
When a worker token declines it; the owner declines it with an empty `reason`; the owner declines report 99; and the owner declines it with `reason` `Works as specified`
Then the answers are 403 `FORBIDDEN`, 400 `BAD_REQUEST`, 404 `UNKNOWN_REPORT`, and 200 with `state` `declined` and `reason` `Works as specified`

## E-765  Reading reports page by page
Checks: C-234
Uses: G-54

Given the owner reported a `bug`, then a `feature`, then a `bug`, as reports 1, 2 and 3
When a worker token reads `/api/reports?kind=bug&size=1`, then `/api/reports?state=closed`
Then the first answer holds only report 3, with `pages` 2 and `total` 2
And the second answer is 400 `BAD_REQUEST`
