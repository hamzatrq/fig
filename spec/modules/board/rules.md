# board: rules

## R-201  Claim rule
Uses: EN-204, EN-209, G-6, G-30

Decides whether one worker may claim one ready target.

"Baseline check" is yes when the board itself claims the target to record a
baseline check of existing code, and no for every claim a worker asks for.
"Project adopting" is yes when the target's project is in the stage
`adopting`. "Same vendor as tests" is yes when the worker's vendor equals the
`vendor` recorded on the test target of the same item. "Vendor setting" is the
setting `require_different_vendor`. "Module busy" is yes when another build
target of the same module is in `claimed`, `submitted` or `waiting` with a
different worker.

| Target kind | Baseline check | Project adopting | Same vendor as tests | Vendor setting | Module busy | => Outcome |
|---|---|---|---|---|---|---|
| test | any | any | any | any | any | allow |
| journey | any | any | any | any | any | allow |
| build | yes | any | any | any | any | allow |
| build | no | yes | any | any | any | refuse ADOPTING |
| build | no | no | yes | true | any | refuse VENDOR_CONFLICT |
| build | no | no | yes | false | yes | refuse MODULE_BUSY |
| build | no | no | yes | false | no | allow |
| build | no | no | no | any | yes | refuse MODULE_BUSY |
| build | no | no | no | any | no | allow |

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

## R-204  Triage rule
Uses: EN-221, G-28

Decides what change to the spec a report calls for, and what shows the change
was made. The overseer makes the change; a report is `specced` once a published
revision holds it.

| Report kind | => Change to the spec | => Done when the published spec has |
|---|---|---|
| bug | an example of the right behaviour, checking the item that is wrong | that example |
| feature | a new or changed journey, contract or screen | the journey, contract or screen, with examples |
| integration | an example that crosses the journeys involved | that example |
| debt | a decision and the items it changes | the decision, and those items changed |
| setup | the project's `fig.toml` or its setup | the changed setup |
| fig | a report in fig's own project | a report there that names this one |
| improvement | the part of the spec, checks or process the proposal or feedback names | that part changed |
| correction | the item the existing code disagrees with | the item changed to say what the code does |

## R-205  Adoption gate
Uses: EN-209, EN-225, G-30, G-32

Decides whether a project may leave adoption.

"Spec published" is yes when the project has a published spec. "Ways in" is
yes when the project lists at least one way in. "All ways specced" is yes when
every way in names an item that is in the published spec. "Areas settled" is
yes when every area is `adopted`. "Disagreements open" is yes when a card of kind `disagreement` is open.

| Project adopting | Spec published | Ways in | All ways specced | Areas settled | Disagreements open | => Ready |
|---|---|---|---|---|---|---|
| no | any | any | any | any | any | no |
| yes | no | any | any | any | any | no |
| yes | yes | no | any | any | any | no |
| yes | yes | yes | no | any | any | no |
| yes | yes | yes | yes | no | any | no |
| yes | yes | yes | yes | yes | yes | no |
| yes | yes | yes | yes | yes | no | yes |

An area is a module name that a way in names or that a build target of the
project has. For an area, `build_targets` counts the project's build targets of
that module, `verified` those that are `verified`, and `settled` those that are
`verified` or are `escalated` with their last `disagreement` card answered
`after_adoption`. `share` is `settled` divided by `build_targets`, rounded half up to two
decimals, or `null` when there are no build targets. `adopted` is true when
the area has no build targets or when `settled` divided by `build_targets`,
not rounded, is at least 0.8.

`missing` lists, in this order, a sentence for every condition that keeps the
project from being ready:

- `The project is not in adoption.`
- `No spec is published.`
- `No way in is listed.`
- `Way in <key> is not specced.`, for each way in, in order of key, whose `item` is `null` or not in the published spec
- `Area <area> has <settled> of <build_targets> build targets settled.`, for each area, in order of name, that is not `adopted`
- `Disagreements open: <n>.`, when at least one is open

## R-206  A journey that fails once its items are built
Uses: EN-221, EN-228, EN-109

Decides whether recording a journey run opens a report.

"Items built" is yes when every build target of the buildable items in the
`Item` column of the journey's flow is `verified`. "Report open" is yes when a
report of the project with `source` `{"type": "journey", "id": <the journey>}`
is `open` or `working`. "Run before" is the result of the journey's current run
before this one, or `none` when this is its first current run.

| Run result | Run before | Items built | Report open | => Report |
|---|---|---|---|---|
| pass | any | any | any | none |
| fail | fail | any | any | none |
| fail | none | no | any | none |
| fail | pass | no | any | none |
| fail | none | yes | yes | none |
| fail | pass | yes | yes | none |
| fail | none | yes | no | open one |
| fail | pass | yes | no | open one |

The report opened is of kind `bug`, with title `<journey ID> fails end to end`,
the run's report as text, `by` `runner` and `source`
`{"type": "journey", "id": "<journey ID>"}`.
