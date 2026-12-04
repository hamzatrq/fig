# console: screens for a project's work

These pages sit under the project header and tabs of EN-501. Target states,
vendors, times and pages are shown with the console's words and messages.

## S-505  Work
Serves: J-7, J-31
Uses: EN-501, I-501, I-502, C-209, C-210, C-228

At `/p/<id>/work`: one row per buildable item that has targets. Titles come from
C-209, targets from C-210, the front of the queue from C-228.

Above the table:

- a search field "Search by ID or title", keeping items whose ID or title holds
  the text, ignoring case;
- a select "Module": "Every module", then the targets' modules alphabetically;
- a select "Vendor": "Any vendor", "Claude", "Codex", "Antigravity", keeping
  items with a target of that `vendor`;
- a group "Show" of toggle buttons, one pressed (`aria-pressed`), "All" at
  first, each followed by how many items it keeps under the other filters.

| Button | Keeps an item when |
|---|---|
| All | always |
| In progress | a target is `claimed` or `submitted` |
| Needs you | a target is `waiting` or `escalated` |
| Ready | a target is `ready` |
| Failed | a target is not `verified` and has a `last_report` |
| Blocked | a target is `blocked` |
| Verified | both targets are `verified` |

Columns: "ID" (a link to `/p/<id>/item/<item ID>`), "Title", "Module", "Tests"
and "Build" (the state words of each target, then "Next in line" when it is at
the front), and "Attempts" (the larger `attempts` of the two, or "–" for 0). The
headings "ID", "Title", "Module" and "Attempts" are buttons sorting by their
column, ascending, then descending when pressed again, marked with `aria-sort`.
At first rows are in natural order.

A row with a target that is `ready` or `blocked` and not at the front has a
button "Move to front", named "Move <target ID> to the front", for the first
such target. Pressing it moves the target to the front and announces
"<target ID> is next in line."; a refusal announces "<target ID> is no longer
waiting to be taken."

Rows come 15 a page, or 30 or 60 as chosen in "Rows per page", with the line
"Showing <first>–<last> of <n> items" and the pager. Changing a filter goes back
to page 1. The address keeps every choice, so a reload or a shared link shows
the same rows: `q`, `module`, `vendor` (`anthropic`, `openai`, `google`), `show`
(`all`, `progress`, `you`, `ready`, `failed`, `blocked`, `verified`), `sort`
(`id`, `title`, `module`, `attempts`), `dir` (`asc`, `desc`), `page`, `size`.

When nothing matches, the table is replaced by "No item matches." and a button
"Clear the filters" that restores every default. Before any spec is published
the page shows "No spec has been published yet."

## S-506  Item
Serves: J-7, J-30, J-32
Uses: EN-501, I-501, I-502, C-210, C-211, C-223, C-231

At `/p/<id>/item/<item ID>`. The `h1` is "<item ID> · <title>"; the breadcrumb
ends "Work / <item ID>", "Work" linking to `/p/<id>/work`. Then the line
"Tests: <state words> · Build: <state words> · Module: <module>", or "Not built:
it serves no journey in scope." when C-211 gives no targets. An ID C-211 refuses
shows "There is no item <item ID> in the published spec." and a link "Work".

Sections, each with an `h2`:

1. "What the spec says": the body as written; "Serves: <IDs>" and "Uses: <IDs>"
   when it has them; under "Examples" each checking example's ID, title and
   body; "Used by: <IDs>" when other items link to it. Every ID is a link to its
   item's page.
2. "Attempts and results": for the test, then the build target (C-210), its ID,
   state words, "Attempt <attempts> of <attempt_budget>", "Held by <worker>
   (<vendor>)" while it has a worker, and "Commit <first 7 characters>" when it
   has one. With a `last_report`, a button "Show the latest report" shows it as
   preformatted text and then reads "Hide the latest report".
3. "Depends on" lists the other items' targets in its targets' `deps`; "Waiting
   on it" the other items' targets that have one of its targets in their
   `deps`. Each shows the target ID, linking to its item, and its state words;
   an empty list says "Nothing."
4. "History": the history (C-223) of both targets, newest first, in a table
   "When", "Target", "What happened", "From", "To", "Who" ("<worker>
   (<vendor>)" or "–"); "Nothing has happened to this item yet." when empty.
5. "Agents said": the feedback (C-231) about one of its targets, newest first,
   each "<worker> (<vendor>), about <about>:" and its text, `about` with a
   capital except `fig`; "No feedback on this item." when empty.

| Event | What happened |
|---|---|
| `dependencies verified` | Ready to take |
| `dependency lost` | A dependency changed |
| `claim` | Claimed |
| `lease expired` | The claim ran out |
| `submit` | Handed in |
| `dispute` | Said the tests are wrong |
| `blocking question` | Asked you and waits |
| `question answered` | Got your answer |
| `verdict pass` | Passed |
| `verdict fail` | Failed |
| `owner resumes` | You said try again |
| `owner reopens tests` | You had the tests rewritten |
| `tests reopened` | Tests reopened |
| `spec changed` | The spec changed |

## S-507  Blockers
Serves: J-30, J-31
Uses: EN-501, EN-502, I-501, I-502, C-226, C-228

At `/p/<id>/blockers`, from C-226 over 7 days and the front of the queue of
C-228. Percentages are whole, rounded half up. A change from the window before
is "+<p>%", "−<p>%" (minus sign U+2212), "new" when that window had 0, or "–"
when both had 0.

Sections, each with an `h2`:

1. A stacked bar chart of the stages "Waiting for a worker" (`worker`), "Agent
   working" (`agent`), "With the judge" (`judge`) and "Waiting for you"
   (`owner`), headed "Most time went to <stage in lower case>: <hours> of
   <total> h in 7 days", or "No target moved in the last 7 days". Its table:
   "Stage", "Last 7 days", "7 days before", "Change".
2. "Blocking the most", "Ranked by how many targets wait behind each one": each
   blocker in the board's order with "<holds> waiting", its target ID linking
   to its item, its state words, "<worker> (<vendor>)" while held, and "since
   <time>" when known. A `ready` or `blocked` one has "Move to front" (named
   "Move <target ID> to the front"), or "Next in line" when at the front; a
   `waiting` or `escalated` one has a link "Answer in the Inbox" to `/inbox`.
   Empty: "Nothing is holding up other work."
3. "The longest chain left: <n> targets", "Each must be verified before the
   next can start.", then the chain as an ordered list of linked target IDs, and
   a button "Move <first target ID> to the front" when the first is `ready` or
   `blocked` and not at the front. Under 2 targets: the heading "The longest
   chain left" and "No work has to wait for other work."
4. A bar chart of `setup` in minutes to one decimal: "Making the sandbox and
   setup", "Project checks", "Running the tests", headed "<largest part> took
   <p>% of the judge's time in <verdicts> checks", or "No check reported its
   times in the last 7 days".
5. "Builds waiting for a worker": per vendor of `builds_waiting`, most first,
   "<n> with tests by <vendor>"; empty: "No build is waiting."
6. A bar chart of `failures`, most first, in the words below, headed "Most
   failed checks: <words> (<n> of <total>)", or "No check failed in the last 7
   days".

Moving to the front announces "<target ID> is next in line." or, refused,
"<target ID> is no longer waiting to be taken."

| Code | Words |
|---|---|
| `TESTS_FAILED` | Tests failed |
| `REGRESSION_FAILED` | Earlier tests broke |
| `CHECK_FAILED` | A project check failed |
| `LOCK_BROKEN` | A locked test was changed |
| `SETUP_FAILED` | Setup failed |
| `NO_TESTS` | No tests |
| `UNTRACED_EXAMPLE` | An example has no test |
| `COLLECT_FAILED` | Tests could not be collected |
| `BAD_SETTINGS` | fig.toml could not be read |
| any other, and `none` | Other reason |

## S-508  Analytics
Serves: J-30
Uses: EN-501, EN-502, I-501, I-502, C-224, C-225

At `/p/<id>/analytics`. A group of toggle buttons "Range": "Last 7 days", "Last
14 days", "Last 30 days", sets C-224's `days`, 14 at first, kept in the address
as `?days=`. C-225 counts the whole life of the project. Percentages are whole,
rounded half up; a null figure shows "–".

From top to bottom:

1. "At <per_day> a day, the rest is likely done on <likely> (between
   <earliest> and <latest>)."; "Every target is verified." when
   `targets_verified` equals a `targets_total` above 0; otherwise "Nothing was
   verified in the last 7 days, so there is no finish date yet."
2. A stacked bar chart of `verified` per day, a series per vendor of
   `by_vendor`, headed "<sum> targets verified in <days> days, <sum ÷ days, one
   decimal> a day". Table: "Date", one column per vendor, "Total".
3. A line chart of `cycle`: "Typical" (`median_hours`) and "Slowest 1 in 10"
   (`p90_hours`), no point on a day with `count` 0. With a and b the first and
   last `median_hours` of days with a count, headed "Time to verify a target
   rose <p>% to <b> h", "fell <p>% to <b> h" or "held at <b> h", p = |b − a| ÷
   a; "Hours from ready to verified" when under 2 days have a count. Table:
   "Date", "Typical", "Slowest 1 in 10", "Targets".
4. A bar chart of `first_try` ÷ `handed_in` per vendor, headed "<vendor> passes
   on the first try most often: <p>% of <handed_in> hand-ins" (on a tie the
   first in the board's order), or "Nothing has been handed in yet". Table:
   "Vendor", "Hand-ins", "First try", "Rate".
5. A bar chart of `attempts` ("1 attempt", "<n> attempts") and `escalated`
   ("Stuck"), headed "<p>% of verified targets passed on their first attempt",
   p = the count for 1 ÷ the sum of `attempts`, or "No target is verified yet".
   Table: "Attempts", "Targets".
6. "Questions and answers": "<asked> questions asked", "<by_owner> answered by
   you", "<by_overseer> answered by the overseer", "<assumptions> assumptions
   made for you", "<median_wait_minutes> min typical wait for an answer",
   "<drafts_kept ÷ drafted>% of the overseer's drafts you kept".
7. "By module": a table "Module", "Verified" ("<verified> of <targets>"),
   "First try" (`first_try_rate` as a percentage), "Typical time"
   (`median_hours`) and "Agent time" (`agent_hours`), in hours.
