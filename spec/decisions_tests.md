# Decisions: how work is proven

## D-20  Journey tests run beside item verdicts, never in them
Status: assumed

Chosen: each journey in scope with a flow has one test target, written from the
journey's packet and locked like any test. Its test is not in any item's
regression run. The judge runs every locked journey test on the head of the
project's branch, apart from verdicts, and the board keeps the latest result. A
journey is done when its test passes there.

Options considered: no journey tests; journey tests that every build must also
pass; journey tests run only on request.

Because: item tests prove the parts, not that they fit together. Making every
build pass the journey tests would block each item until all of its journey's
items exist.

Would change if: journey tests take long enough to slow the judge's rounds.

## D-21  A hand-in must contain the latest verified work
Status: assumed

Chosen: the board keeps, per project, the commit of the latest pass. The judge
gives back, without a verdict and without spending an attempt, any hand-in whose
commit does not contain that commit. The worker brings its branch up to date and
hands in again.

Options considered: judge each commit as handed in; a merge queue that merges
for the worker; batches of hand-ins merged and judged together.

Because: the judge already takes one hand-in at a time, so asking each to
contain the last pass makes every verdict hold on top of all earlier ones, and
the worker, not the judge, does the merge.

Would change if: hand-ins come back so often that workers lose real time to it.
