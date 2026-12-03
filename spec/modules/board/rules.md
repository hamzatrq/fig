# board: rules

## R-201  Claim rule
Uses: EN-204, G-6

Decides whether one worker may claim one ready target.

"Same vendor as tests" is yes when the worker's vendor equals the `vendor`
recorded on the test target of the same item. "Vendor setting" is the setting
`require_different_vendor`. "Module busy" is yes when another build target of
the same module is in `claimed`, `submitted` or `waiting` with a different
worker.

| Target kind | Same vendor as tests | Vendor setting | Module busy | => Outcome |
|---|---|---|---|---|
| test | any | any | any | allow |
| build | yes | true | any | refuse VENDOR_CONFLICT |
| build | yes | false | yes | refuse MODULE_BUSY |
| build | yes | false | no | allow |
| build | no | any | yes | refuse MODULE_BUSY |
| build | no | any | no | allow |

## R-202  Question rule
Uses: EN-202, EN-204

Decides what happens to a question a worker asks.

"Budget left" is yes when fewer cards of kind `question` have ever been created
than `question_budget`.

| Budget left | Blocking | => Card kind | => Card status | => Target |
|---|---|---|---|---|
| yes | yes | question | open | goes to `waiting` |
| yes | no | question | open | stays `claimed` |
| no | any | assumption | answered with the recommended option | stays `claimed` |
