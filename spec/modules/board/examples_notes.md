# board: examples for notes, moving journeys and stepping back everywhere

## E-883  The owner sends the overseer a note
Checks: C-244
Uses: G-50

Given the shop spec is published in `main`, and the clock is at 10:00
When the owner posts the note `Look at the gift fee first`
Then the answer is 201 with note `id` 1, `text` `Look at the gift fee first`, `state` `unread`, `created_at` `2026-12-03T10:00:00Z` and `read_at` null
And the status's `recent` starts with an entry of kind `note` and text `The owner sent note 1.`

## E-884  Notes that are refused
Checks: C-244
Uses: G-50

Given the shop spec is published in `main`
When the owner posts a note with an empty `text`; one with a `text` of 4001 characters; the overseer posts a note; a worker token reads `/api/notes`; and the owner reads `/api/notes?state=done`
Then the answers are 400 `BAD_REQUEST`, 400 `BAD_REQUEST`, 403 `FORBIDDEN`, 403 `FORBIDDEN` and 400 `BAD_REQUEST`
And the owner's `/api/notes` answers `{"notes": []}`

## E-885  The overseer reads its notes and marks them read
Checks: C-244
Uses: G-50

Given the owner posted note 1 at 10:00 and note 2 at 10:05 in `main`
When the overseer reads `/api/notes?state=unread`, marks note 1 read at 10:10 and again at 10:20, and reads `/api/notes?state=read` and `/api/notes`
Then the first answer lists notes 2 and 1, in that order
And both marks answer 200 with note 1 `read` and `read_at` `2026-12-03T10:10:00Z`
And `?state=read` lists only note 1, and `/api/notes` lists notes 2 and 1
And the status's `recent` holds one entry of kind `note_read`, with text `The overseer read note 1.`

## E-886  Marking notes that cannot be marked
Checks: C-244
Uses: G-50

Given the owner posted note 1 in `main`
When the overseer marks note 9 read, and the owner marks note 1 read
Then the answers are 404 `UNKNOWN_NOTE` and 403 `FORBIDDEN`, and note 1 is still `unread`

## E-887  A note belongs to one project
Checks: C-244
Uses: G-50

Given the project `cafe`, and the owner posted the note `Pause the checkout work` to `/api/notes?project=cafe` as note 1
When `main`'s overseer reads `/api/notes` and marks note 1 read, and `cafe`'s overseer reads `/api/notes`
Then `main`'s overseer gets `{"notes": []}` and 404 `UNKNOWN_NOTE`
And `cafe`'s overseer gets note 1, `unread`

## E-888  Moving a journey out of scope makes a draft
Checks: C-245
Uses: G-50

Given the shop spec is published in `main` as `r1` and there is no draft
When the owner moves `J-2` to `later`
Then the answer is 200 with a draft with `by` `owner`, `note` `Move J-2 to later`, `changed` `["J-2"]` and `added` and `removed` empty
And `/api/spec?draft=true` shows `J-2` with `change` `changed` and `meta` holding `status` `later`
And the status's `revision` is still `r1`, `C-2.test` is still `ready`, and `recent` starts with an entry of kind `journey_moved` and text `J-2 moved to later in the draft.`

## E-889  Moving a journey inside a draft that exists
Checks: C-245
Uses: G-50

Given the shop spec is published in `main`, and the author saved as the draft the shop spec with one word changed in the body of `C-2`, with `note` `Gift fee`
When the owner moves `J-2` to `later`
Then the draft has `changed` `["J-2", "C-2"]`, `by` `owner` and the `note` `Gift fee`, a new line, and `Move J-2 to later`

## E-890  The moved journey is published with the draft
Checks: C-245
Uses: G-50

Given the shop spec is published in `main` as `r1`, and the owner moved `J-2` to `later`
When the owner publishes the draft as `r2`
Then the answer has `removed` `C-2.test`, `C-2.build`
And the status's `J-2` has `status` `later`, and `/api/draft` answers `{"draft": null}`

## E-891  Moves that change nothing or are refused
Checks: C-245
Uses: G-50

Given the shop spec is published in `main` and there is no draft
When the owner moves `J-1` to `in`; `J-9` to `later`; `C-1` to `later`; `J-3` to `in`; `J-2` to `never`; and the author moves `J-2` to `later`
Then the answers are 200 `{"draft": null}`, 404 `UNKNOWN_JOURNEY`, 404 `UNKNOWN_JOURNEY`, 422 `SPEC_INVALID` with an `UNCHECKED` finding on `C-3`, 400 `BAD_REQUEST` and 403 `FORBIDDEN`
And `/api/draft` still answers `{"draft": null}`

## E-892  No spec to move a journey in
Checks: C-245
Uses: G-50

Given the project `cafe` with no spec and no draft
When the owner moves `J-1` of `cafe` to `later`
Then the answer is 409 `NO_SPEC`

## E-895  Stepping back in every project
Checks: C-246
Uses: G-50

Given the projects `main`, `cafe` and `tea`, made in that order, where `cafe` has review 1 `open`
When the owner posts `/api/reviews/all` with `reason` `Weekly look`
Then the answer is 201 `{"opened": [{"project": "main", "review": 2}, {"project": "tea", "review": 3}], "skipped": ["cafe"]}`
And review 2 of `main` is `open` with `trigger` `owner` and `reason` `Weekly look`
And `main`'s status's `recent` holds an entry of kind `reviews_opened_all` and one of kind `review_opened`, and `cafe`'s `/api/reviews` lists only review 1

## E-896  When every project already has a review
Checks: C-246
Uses: G-50

Given the projects `main` and `cafe`, each with a review `working`
When the owner posts `/api/reviews/all` with no body fields
Then the answer is 201 `{"opened": [], "skipped": ["main", "cafe"]}`

## E-897  Who may step back everywhere
Checks: C-246
Uses: G-50

Given the projects `main` and `cafe` with no reviews
When `main`'s overseer posts `/api/reviews/all`, and the owner posts it with a `reason` of 2001 characters
Then the answers are 403 `FORBIDDEN` and 400 `BAD_REQUEST`, and neither project has a review
