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
| claimed | lease expired | - | ready | worker cleared |
| claimed | submit | by the worker who holds it | submitted | `attempts` plus one; pending submission recorded |
| claimed | submit | by any other worker | refuse NOT_YOUR_CLAIM | - |
| claimed | dispute | by the worker who holds it | escalated | escalation card opened |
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
