# board: lifecycles

## L-201  Target lifecycle
Uses: EN-201, EN-204, EN-208, R-201
States: blocked, ready, claimed, submitted, waiting, verified, escalated
Initial: blocked
Otherwise: refuse INVALID_STATE

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| blocked | dependencies verified | - | ready | - |
| ready | dependency lost | - | blocked | - |
| ready | claim | the claim rule allows the worker | claimed | worker and vendor set; lease starts |
| ready | claim | the claim rule refuses because of the vendor | refuse VENDOR_CONFLICT | - |
| ready | claim | the claim rule refuses because the module is busy | refuse MODULE_BUSY | - |
| ready | claim | the claim rule refuses because the project is adopting | refuse ADOPTING | - |
| claimed | lease expired | - | ready | worker cleared |
| claimed | submit | by the worker who holds it | submitted | `attempts` plus one; pending submission recorded |
| claimed | submit | by any other worker | refuse NOT_YOUR_CLAIM | - |
| claimed | dispute | by the worker who holds it | escalated | escalation card opened, or a disagreement card for a baseline check |
| claimed | dispute | by any other worker | refuse NOT_YOUR_CLAIM | - |
| claimed | blocking question | by the worker who holds it | waiting | lease stops |
| claimed | blocking question | by any other worker | refuse NOT_YOUR_CLAIM | - |
| waiting | question answered | - | claimed | lease starts |
| submitted | verdict pass | - | verified | submission passed; a test target's locks recorded |
| submitted | verdict fail | `attempts` is below `attempt_budget` | ready | submission failed; report joins feedback; worker cleared |
| submitted | verdict fail | `attempts` equals `attempt_budget` | escalated | submission failed; report joins feedback; escalation card opened |
| escalated | owner resumes | - | ready | `attempts` 0; worker cleared; owner's note joins feedback |
| escalated | owner reopens tests | - | blocked | `attempts` 0; worker cleared |
| verified | tests reopened | - | ready | target reset; owner's note joins feedback |
| any | spec changed | - | blocked | target reset |

"Worker cleared" means `worker` and `vendor` become `null`. "Lease starts" means
`lease_expires_at` is `lease_minutes` from now. The events that no request names
are described with the automatic target events.

## L-202  Card lifecycle
Uses: EN-202, EN-209, EN-211, R-202
States: open, answered
Initial: open
Otherwise: refuse ALREADY_ANSWERED

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| open | owner answers | - | answered | `answer`, `note`, `answered_at` are set; `answered_by` is `owner` |
| open | overseer answers | the project's `delegate` is true | answered | `answer`, `note`, `answered_at` are set; `answered_by` is `overseer`; an action is recorded |
| open | overseer answers | the project's `delegate` is false | refuse NOT_DELEGATED | - |
| open | budget answers | - | answered | `answer` is the recommended option; `answered_by` is `budget` |
| open | overseer drafts | - | open | `draft` is set, replacing an earlier one |

A card made as an assumption by the question rule goes through "budget
answers" the moment it is created, so it is never seen open.

## L-203  Report lifecycle
Uses: EN-221, EN-223, R-204
States: open, working, specced, declined
Initial: open
Otherwise: refuse INVALID_STATE

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| open | take | - | working | - |
| open | done | the revision is in the project's revision records | specced | `revision` and `closed_at` set |
| open | done | the revision is in none of the project's revision records | refuse UNKNOWN_REVISION | - |
| open | decline | - | declined | `reason` and `closed_at` set |
| working | done | the revision is in the project's revision records | specced | `revision` and `closed_at` set |
| working | done | the revision is in none of the project's revision records | refuse UNKNOWN_REVISION | - |
| working | decline | - | declined | `reason` and `closed_at` set |

"The project" is the project that holds the report. A report is done when the
published revision makes the change to the spec that the triage rule names for
its kind.

## L-204  Proposal lifecycle
Uses: EN-219, EN-221
States: new, accepted, declined
Initial: new
Otherwise: refuse INVALID_STATE

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| new | accept | the proposal's kind is not `fig`, or fig's own project is set | accepted | `note` set; a report made and named in `report` |
| new | accept | the proposal's kind is `fig` and fig's own project is not set | refuse NO_FIG_PROJECT | - |
| new | decline | - | declined | `note` set |

## L-205  Project stage lifecycle
Uses: EN-209, R-205
States: new, discover, shape, detail, adopting, building
Initial: new
Otherwise: refuse BAD_STAGE

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| new | made | `origin` is `idea` | discover | stage starts |
| new | made | `origin` is `code` | adopting | stage starts |
| new | made | `origin` is `null` | building | stage starts |
| discover | move to shape | - | shape | stage ends; stage starts |
| shape | move to detail | - | detail | stage ends; stage starts |
| detail | move to building | - | building | stage ends; stage starts |
| discover | publish | - | refuse NOT_READY_TO_BUILD | - |
| shape | publish | - | refuse NOT_READY_TO_BUILD | - |
| detail | publish | - | building | stage ends; stage starts |
| adopting | publish | - | adopting | - |
| building | publish | - | building | - |
| adopting | adoption finished | the adoption gate says ready | building | stage ends; stage starts |
| adopting | adoption finished | the adoption gate says not ready | refuse NOT_READY | - |

`new` stands for a project being made: the board applies "made" as it makes the
project, so no project is ever seen in `new`. "Stage ends" means the last entry
of the project's `stages` gets `ended_at` now; "stage starts" means an entry for
the state reached is added with `started_at` now and `ended_at` `null`.
"Publish" is a publish of a spec, from a request or from a draft, before its
files are checked.
