# board: examples for projects and the overseer

## G-41  The board's project examples
Uses: G-40, G-42

The cast of G-40 is used, and also:

- The first project is `main`. "The project `cafe`" is a project the owner made
  with `id` `cafe` and `repo` `https://github.com/acme/cafe`; "`cafe`'s worker
  token" and so on are the tokens the board made for it.
- "The overseer" is a request made with the `overseer` token of the project in
  question, `main` unless the example says otherwise.
- "A simple question" is G-42.

## E-701  Making a project gives its tokens once
Checks: C-215
Uses: G-41

Given a fresh board
When the owner makes the project `cafe` with `repo` `https://github.com/acme/cafe` and no other field
Then the answer is 201 with a project with `id` `cafe`, `name` `cafe`, `branch` `main`, `delegate` false, `launch` false, `paused` false, `origin` null and `stage` `building`
And `tokens` holds an `author`, a `worker` and an `overseer` token, each `fig_` followed by 40 lower-case letters and digits, all three different
And listing projects with the owner token gives `main` then `cafe`

## E-702  Projects that are refused
Checks: C-215
Uses: G-41

Given a board with the project `cafe`
When the owner makes `cafe` again; then `Cafe`; then `x`; then `shop` with `repo` `git@github.com:acme/shop.git`
Then the answers are 409 `PROJECT_EXISTS`, then 400 `BAD_REQUEST` three times, and the board still has two projects

## E-703  A project token sees its own project only
Checks: C-215
Uses: G-41

Given a board with the project `cafe`
When `cafe`'s worker token lists projects, and then makes the project `tea`
Then the list holds only `cafe`, and making `tea` is refused with 403 `FORBIDDEN`

## E-704  The board makes its first project
Checks: C-213
Uses: G-41

Given the four token variables are set, `FIG_PROJECT` is `shop` and `FIG_DB` names a file in an empty directory
When `fig board serve` is started and the owner lists projects
Then the list holds one project with `id` `shop`, `name` `shop` and `repo` null
And `FIG_WORKER_TOKEN` reads `/api/status` of that project

## E-705  A board from before projects keeps its work
Checks: C-213
Uses: G-41

Given a copy of `tests/fixtures/before-projects.db`, a database written by fig before projects existed, holding the shop spec published as `r1` with `C-1.test` verified by `ann` and the tokens of the board examples
When `fig board serve` is started on it with `FIG_PROJECT` unset
Then the owner lists one project, `main`, and its status has `revision` `r1` and `C-1.test` `verified`

## E-706  A launcher token that equals another stops the start
Checks: C-213
Uses: G-41

Given the four token variables are set and `FIG_LAUNCHER_TOKEN` equals `FIG_OWNER_TOKEN`
When `fig board serve` is run
Then it exits with code 2 and standard error names `FIG_LAUNCHER_TOKEN`

## E-707  Changing a project
Checks: C-216
Uses: G-41

Given a board with the project `cafe`
When the owner changes `cafe` with `repo` `https://github.com/acme/cafe2`, `delegate` true and `launch` true
Then the answer is 200 and the project has those values, `name` `cafe` and `branch` `main`
And changing `cafe` with `delegate` `"yes"` is 400 `BAD_REQUEST`, and changing `tea` is 404 `UNKNOWN_PROJECT`

## E-708  A new token replaces the old one
Checks: C-216
Uses: G-41

Given a board with the project `cafe` whose worker token is T1
When the owner asks for a new `worker` token of `cafe` and gets T2
Then T2 reads `/api/status` and T1 is refused with 401 `UNAUTHORIZED`
And `cafe`'s author and overseer tokens still work, and `FIG_WORKER_TOKEN` still works for `main`
And asking for a new `runner` token is 400 `BAD_REQUEST`

## E-709  Two projects do not see each other's work
Checks: C-217
Uses: G-41

Given the shop spec is published in `main` and in `cafe`
When `ann` claims with `main`'s worker token, and then `ann` claims with `cafe`'s worker token
Then both claims return `C-1.test`, one in each project
And the status of `main` and the status of `cafe` each count one target `claimed`

## E-710  The owner names the project
Checks: C-217
Uses: G-41

Given the shop spec is published in `main` and nothing is published in `cafe`
When the owner reads `/api/status`, then `/api/status?project=cafe`, then `/api/status?project=tea`
Then the first answer has `items_total` 3, the second has `revision` null, and the third is 404 `UNKNOWN_PROJECT`

## E-711  A project token cannot name another project
Checks: C-217
Uses: G-41

Given the shop spec is published in `main` and in `cafe`
When `cafe`'s worker token reads `/api/targets?project=main`, then `/api/targets?project=cafe`
Then the first answer is 403 `FORBIDDEN` and the second lists six targets

## E-712  The judge's queue spans projects
Checks: C-217
Uses: G-41

Given the shop spec is published in `main` and in `cafe`, `ann` handed in `C-1.test` in `main`, then `oz` handed in `C-1.test` in `cafe`
When the runner reads the queue and records a pass with locks for its second entry
Then the queue had two entries in order of submission ID: the first with `project` `main` and `repo` null, the second with `project` `cafe` and `repo` `https://github.com/acme/cafe`
And `C-1.test` is `verified` in `cafe` and still `submitted` in `main`

## E-713  The overseer drafts an answer
Checks: C-218
Uses: G-41

Given `ann` asked a blocking simple question about `C-1.test`, which is card 1
When the overseer drafts card 1 with option `b` and reasoning `Gift orders were free in the old shop.`
Then the answer is 200 and card 1 is `open` with a `draft` of option `b`, that reasoning and a time
And the status's `recent` starts with an entry of kind `drafted`
And after the overseer drafts card 1 again with option `a`, its `draft` has option `a`

## E-714  Drafts that are refused
Checks: C-218
Uses: G-41

Given card 1 is an open simple question and card 2 a question the owner answered
When the overseer drafts card 2; drafts card 1 with option `z`; drafts card 1 with an empty reasoning; drafts card 9; and the owner token and a worker token each draft card 1
Then the answers are 409 `ALREADY_ANSWERED`, 400 `BAD_OPTION`, 400 `BAD_REQUEST`, 404 `UNKNOWN_CARD`, and 403 `FORBIDDEN` twice
And card 1 has `draft` null

## E-715  The overseer answers only when the owner allows it
Checks: C-208
Uses: G-41

Given `ann` asked a blocking simple question about `C-1.test`, which is card 1, and `main` has `delegate` false
When the overseer answers card 1 with option `a` and note `Matches the fee table.`
Then the answer is 403 `NOT_DELEGATED` and card 1 is still `open`
And after the owner changes `main` with `delegate` true, the same answer is 200, card 1 has `answered_by` `overseer` and `note` `Matches the fee table.`, and `C-1.test` is `claimed` by `ann`

## E-716  The overseer must say why
Checks: C-208
Uses: G-41

Given `main` has `delegate` true and card 1 is an open simple question
When the overseer answers card 1 with option `a` and no note
Then the answer is 400 `BAD_REQUEST` and card 1 is still `open`

## E-717  The list of what the overseer did
Checks: C-219
Uses: G-41

Given `main` has `delegate` true, the shop spec is published as `r1`, and card 1 is an open simple question
When the overseer answers card 1 with option `a` and note `Matches the fee table.`, and then publishes the same files as `r2`
Then `/api/actions` lists two actions, the last first: one of kind `published` with text `Published r2: 0 created, 0 changed, 0 removed` and `card` null, then one of kind `answered` with `card` 1 and text `Answered card 1 with "Standard fee": Matches the fee table.`

## E-718  What is not an action
Checks: C-219
Uses: G-41

Given card 1 is an open simple question
When the owner answers card 1, the author publishes the shop spec, and the overseer publishes a spec with a dangling link
Then the overseer's publish is refused with 422 and `/api/actions` answers `{"actions": []}`
