# console: examples for a project's work pages, continued

## E-578  Where the time went
Checks: S-507
Uses: G-64

Given the shop spec was published at 08:00 and nothing has been claimed
When the clock is at 12:00 and the owner opens `/p/main/blockers`
Then the first chart is headed "Most time went to waiting for a worker: 12.0 h of 12.0 h in 7 days"
And after its "Show as table" the row "Waiting for a worker" shows "12.0 h", "0.0 h" and "new", and the row "Agent working" shows "0.0 h", "0.0 h" and "–"

## E-579  A project where nothing moves
Checks: S-507
Uses: G-64

Given a fresh board
When the owner opens `/p/main/blockers`
Then the page shows "No target moved in the last 7 days", "Nothing is holding up other work.", "No work has to wait for other work.", "No check reported its times in the last 7 days", "No build is waiting." and "No check failed in the last 7 days"

## E-580  Blockers ranked by what they hold
Checks: S-507
Uses: G-64

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers`
Then under "Blocking the most" the rows are `C-1.test` "3 waiting" "Ready", `C-1.build` "2 waiting" "Blocked", `C-2.test` "1 waiting" and `S-1.test` "1 waiting", in that order
And the first row has a button "Move to front" named `Move to front: C-1.test`

## E-581  Moving a blocker to the front
Checks: S-507
Uses: G-64

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers` and presses `Move to front: C-1.build`
Then the page shows the status `C-1.build is next in line.` and the row `C-1.build` shows "Next in line" and no "Move to front"
And the board's front of the queue is `C-1.build`

## E-582  A blocker that needs the owner
Checks: S-507
Uses: G-64

Given `ann` claimed `C-1.test` at 09:00 and disputed it at 09:30
When the owner opens `/p/main/blockers`
Then the row `C-1.test` shows "3 waiting", "Stuck", "ann (Claude)" and "since Dec 3, 2026, 09:30 UTC"
And it has a link "Answer in the Inbox" to `/inbox` and no "Move to front"

## E-583  The longest chain
Checks: S-507
Uses: G-64

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/blockers`
Then the page shows "The longest chain left: 3 targets" and the list `C-1.test`, `C-1.build`, `C-2.build`
And it has the button `Move C-1.test to the front`

## E-584  The judge's time
Checks: S-507
Uses: G-64

Given two verdicts recorded today with timing setup 300, checks 60, tests 240 seconds, and setup 180, checks 0, tests 120 seconds
When the owner opens `/p/main/blockers`
Then a chart is headed "Making the sandbox and setup took 53% of the judge's time in 2 checks"
And its table has the columns "Part" and "Minutes", and shows "Making the sandbox and setup" "8.0 min", "Project checks" "1.0 min" and "Running the tests" "6.0 min"

## E-585  Why checks failed
Checks: S-507
Uses: G-64

Given fail verdicts recorded today with the codes `TESTS_FAILED`, `TESTS_FAILED`, `SETUP_FAILED` and none
When the owner opens `/p/main/blockers`
Then a chart is headed "Most failed checks: Tests failed (2 of 4)"
And its table has the columns "Reason" and "Failed checks", and shows "Tests failed" 2, "Setup failed" 1 and "Other reason" 1, and no code

## E-586  Builds waiting by who wrote their tests
Checks: S-507
Uses: G-64

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test` and `oz` verified `C-1.build`
When the owner opens `/p/main/blockers`
Then under "Builds waiting for a worker" the page shows "2 with tests by Claude"

## E-587  When the rest is likely done
Checks: S-508
Uses: G-64

Given `ann` verified `C-1.test`, `C-2.test` and `S-1.test` today
When the owner opens `/p/main/analytics`
Then the page shows "At 0.4 a day, the rest is likely done on Dec 10, 2026 (between Dec 9, 2026 and Dec 13, 2026)."

## E-588  No finish date without pace
Checks: S-508
Uses: G-64

Given the shop spec is published and nothing is verified
When the owner opens `/p/main/analytics`
Then the page shows "Nothing was verified in the last 7 days, so there is no finish date yet."
And after `ann` and `oz` verify all six targets, within 15 seconds it shows "Every target is verified."

## E-589  Verified each day, by vendor
Checks: S-508
Uses: G-64

Given `ann` verified `C-1.test` and `C-2.test` on Dec 2 and `oz` verified `C-1.build` on Dec 3
When the owner opens `/p/main/analytics` and presses "Last 7 days"
Then the address holds `days=7` and a chart is headed "3 targets verified in 7 days, 0.4 a day"
And its table has the columns "Date", "Claude", "Codex" and "Total" and 7 rows, with "Dec 2, 2026" 2, 0, 2 and "Dec 3, 2026" 0, 1, 1

## E-590  The time to verify a target
Checks: S-508
Uses: G-64

Given the shop spec was published on Dec 2 at 08:00 and `ann` verified `C-1.test` at 10:00 that day
And on Dec 3 at 08:00 the author published the spec with one word changed in `C-2`, and `ann` verified `C-2.test` at 11:00
When the owner opens `/p/main/analytics`
Then a chart is headed "Time to verify a target rose 50% to 3.0 h"
And its table shows "Dec 2, 2026" with Typical "2.0 h" and Targets 1, and "Dec 3, 2026" with Typical "3.0 h" and Targets 1

## E-591  First tries by vendor
Checks: S-508
Uses: G-64

Given `ann` handed in `C-1.test` and `S-1.test` and each passed at once, and `oz` handed in `C-2.test`, which failed once and then passed
When the owner opens `/p/main/analytics`
Then a chart is headed "Claude passes on the first try most often: 100% of 2 hand-ins"
And its table has the columns "Vendor", "First try", "Hand-ins" and "Passed", with the rows "Claude", "100%", 2, 2 and "Codex", "0%", 1, 0

## E-592  Attempts verified targets needed
Checks: S-508
Uses: G-64

Given the same work as in `E-591`
When the owner opens `/p/main/analytics`
Then a chart is headed "67% of verified targets passed on their first attempt"
And its table shows "1 attempt" 2, "2 attempts" 1, "3 attempts" 0 and "Stuck" 0

## E-593  Questions and answers
Checks: S-508
Uses: G-64

Given `main` has `delegate` true and `ann` asked two simple questions at 10:00
And the owner answered the first at 10:30, and the overseer drafted option `a` for the second and answered it with `a` at 10:50
When the owner opens `/p/main/analytics`
Then under "Questions and answers" it shows "2 questions asked", "1 answered by you", "1 answered by the overseer", "0 assumptions made for you", "30 min typical wait for an answer" and "100% of the overseer's drafts you kept"

## E-594  Work by module
Checks: S-508
Uses: G-64

Given the shop spec was published at 10:00 and `ann` claimed `C-1.test` at 10:00, handed it in at 10:30 and the runner recorded a pass at 11:00
When the owner opens `/p/main/analytics`
Then the "By module" table has one row: "orders", "1 of 6", "100%", "1.0 h" and "0.5 h"
