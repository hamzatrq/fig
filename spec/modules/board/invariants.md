# board: invariants

## I-201  One piece of work per worker
A worker never holds more than one target in `claimed` or `waiting`.

## I-202  Nothing is built ahead of its dependencies
A target is in a state other than `blocked` only if every target in its `deps`
was `verified` when it left `blocked`.

## I-203  Only the judge verifies
A target reaches `verified` only through a verdict sent with the `runner` token.

## I-204  The attempt budget holds
`attempts` never exceeds `attempt_budget`.

## I-205  The question budget holds
The number of cards of kind `question` never exceeds `question_budget`.
