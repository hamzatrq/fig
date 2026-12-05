# console: screens for a project's work

## S-505  Work
Serves: J-7, J-31, J-42
Uses: EN-501, EN-503, I-501, I-502, EN-201, EN-215, C-209, C-210, C-228

At `/p/<id>/work`: one row per item that has targets, journeys included.

Above the table:

- a search field "Search by ID or title", keeping items whose ID or title holds
  the text, ignoring case;
- a select "Kind": "Every kind", "Contracts and screens", "Journey tests";
- a select "Module": "Every module", then the targets' modules alphabetically;
- a select "Vendor": "Any vendor", "Claude", "Codex", "Antigravity", by the
  targets' `vendor`;
- a group "Show" of toggle buttons, one pressed (`aria-pressed`), each named by
  its label and how many items it keeps under the other filters, such as
  "Ready 2". It keeps an item when: "All" (at first), always; "In progress", a
  target is `claimed` or `submitted`; "Needs you", `waiting` or `escalated`;
  "Ready", `ready`; "Failed", a target is not `verified` and has a
  `last_report`; "Blocked", `blocked`; "Verified", every target is `verified`.

Columns: "ID" (a link to `/p/<id>/item/<item ID>`), "Title", "Module", "Tests"
and "Build" (the state words of each target, then "Next in line" when it is at
the front), and "Attempts" (the larger `attempts`, or "–" for 0). A journey's
only target, of kind `journey`, fills "Tests"; its "Build" shows "–" and its
title comes from its journey. The headings "ID", "Title", "Module" and
"Attempts" are buttons sorting by their column, ascending, then descending when
pressed again, marked with `aria-sort`; "ID" sorts in natural order (`J-4`
before `C-1`, `C-2` before `C-10`), as at first.

A row with a target that is `ready` or `blocked` and not at the front has a
button "Move to front", with the accessible name "Move to front: <target ID>",
for the first such target. Pressing it moves the target to the front and shows
the status "<target ID> is next in line."; a refusal shows the alert "<target
ID> is no longer waiting to be taken."

Rows come 15 a page, or 30 or 60 as chosen in "Rows per page", with the line
"Showing <first>–<last> of <n> items" and the pager. Changing a filter goes back
to page 1. The address keeps every choice: `q`, `kind` (`all`, `items`,
`journeys`), `module`, `vendor`, `show` (`all`, `progress`, `you`, `ready`,
`failed`, `blocked`, `verified`), `sort` (`id`, `title`, `module`, `attempts`),
`dir` (`asc`, `desc`), `page`, `size`.

When nothing matches, the table gives way to "No item matches." and a button
"Clear the filters" restoring every default. Before any spec is published
the page shows "No spec has been published yet."

## S-506  Item
Serves: J-7, J-30, J-32, J-42
Uses: EN-501, EN-503, I-501, I-502, EN-214, EN-216, EN-228, C-209, C-210, C-211, C-223, C-231, C-247

At `/p/<id>/item/<item ID>`, under the project header: the `h1` "<item ID> ·
<title>", the breadcrumb "Projects / <name> / Work / <item ID>" ("Work" links to
`/p/<id>/work`), and no tab marked current. Then one line: for a contract or
screen, "Tests: <state words> · Build: <state words> · Module: <module>", or
"Not built: it serves no journey in scope." without targets; for a journey with
a target (C-210), "Journey test: <its state words> · <journey test words>" from
C-209's `test`; for one without, "No journey test: it has no flow." or, when not
in scope, "No journey test: it is not in scope."; other kinds, no line. An
unknown ID shows "There is no item <item ID> in the published spec." and a link
"Work".

Sections, each with an `h2`:

1. "What the spec says": the body, its "Serves: <IDs>" and "Uses: <IDs>",
   under "Examples" each checking example's ID, title and body, and
   "Used by: <IDs>", every ID linking to its item's page.
2. "Attempts and results": per target, test first, its ID, state words,
   "Attempt <attempts> of <attempt_budget>", "Held by <worker> (<vendor>)"
   while `claimed` or `waiting`, and "Commit <first 7 characters>" when set.
   With a `last_report`, a button "Show the latest report" shows it as
   preformatted text and then reads "Hide the latest report".
3. For a journey, "Runs end to end": its runs (C-247), newest first, 10 a page,
   each "Passed" or "Failed", "Commit <first 7 characters>" and its time, and a
   button "Details" that shows the run's report and hides it when pressed
   again. None: "No run yet."
4. "Depends on": the other items' targets in its targets' `deps`; "Waiting on
   it": the other items' targets with one of its targets in their `deps`. Each
   is linked, with state words. None: "Nothing."
5. "History": its targets' entries, latest `at` first; at one `at`, the build
   target's before the test target's, later before earlier. A table "When",
   "Target", "What happened", "From", "To", "Who" ("<worker> (<vendor>)" or
   "–"); none: "Nothing has happened to this item yet."
6. "Agents said": the feedback about its targets, newest first, each "<worker>
   (<vendor>), about <about>:" and its text, `about` capitalised except `fig`;
   none: "No feedback on this item."

Events: `dependencies verified` Ready to take; `dependency lost` Dependency
changed; `claim` Claimed; `lease expired` Claim ran out; `submit` Handed in;
`stale` Sent back: not on the latest work; `dispute` Said the tests are wrong;
`blocking question` Asked you; `question answered` Got your answer; `verdict
pass` Passed; `verdict fail` Failed; `owner resumes` You said try again; `owner
reopens tests` Tests to be rewritten; `tests reopened` Tests reopened; `spec
changed` Spec changed.

## S-507  Blockers
Serves: J-30, J-31
Uses: EN-501, EN-502, EN-503, I-501, I-502, EN-203, EN-215, C-226, C-228

At `/p/<id>/blockers`, over the last 7 days. Percentages are whole, rounded
half up. A change is "+<p>%" or "−<p>%" (U+2212) from the 7 days
before, "new" when those had 0, or "–" when both had 0.

Sections, each with an `h2`:

1. A bar chart with one group of two bars per stage, "Waiting for a worker"
   (`worker`), "Agent working" (`agent`), "With the judge" (`judge`) and
   "Waiting for you" (`owner`), series "Last 7 days" and "7 days before".
   Heading: "Most time went to <stage in lower case>: <hours> of <total> in 7
   days", or "No target moved in the last 7 days". Table: "Stage", "Last 7
   days", "7 days before", "Change".
2. "Blocking the most": each blocker in order, with "<holds> waiting", its
   linked target ID, its state words, "<worker> (<vendor>)", and "since
   <time>" when known. A `ready` or `blocked` one has "Move to front" (named
   "Move to front: <target ID>"), or "Next in line" when at the front; a `waiting` or `escalated` one a link "Answer in the Inbox" to
   `/inbox`. Empty: "Nothing is holding up other work."
3. "The longest chain left: <n> targets", the chain as an ordered list of
   linked target IDs, and a button "Move <first target ID> to the front" when
   the first is `ready` or `blocked` and not at the front. Under 2: "No work has
   to wait for other work."
4. A bar chart of `setup`, one series "Minutes", bars "Making the sandbox and
   setup", "Project checks", "Running the tests", headed "<largest part> took
   <p>% of the judge's time in <verdicts> checks", or "No check reported its
   times in the last 7 days". Table: "Part", "Minutes" (as "8.0 min").
5. "Builds waiting for a worker": "<n> with tests by <vendor>" per vendor of
   `builds_waiting`, most first. Empty: "No build is waiting."
6. A bar chart of `failures`, one series "Failed checks", one bar per reason,
   most first, headed "Most failed checks: <reason> (<n> of <total>)", or "No
   check failed in the last 7 days". Table: "Reason", "Failed checks".

Moving to the front shows the status "<target ID> is next in line." or the
alert "<target ID> is no longer waiting to be taken."

Reasons: `TESTS_FAILED` Tests failed; `REGRESSION_FAILED` Earlier tests broke;
`CHECK_FAILED` Check failed; `LOCK_BROKEN` Locked test changed; `SETUP_FAILED`
Setup failed; `NO_TESTS` No tests; `UNTRACED_EXAMPLE` Example without a test;
`COLLECT_FAILED` Tests not collected; `BAD_SETTINGS` Bad fig.toml; any other,
and `none`, Other reason.

## S-508  Analytics
Serves: J-30
Uses: EN-501, EN-502, EN-503, I-501, I-502, EN-202, C-224, C-225, C-216, C-218

At `/p/<id>/analytics`. A group of toggle buttons "Range": "Last 7 days", "Last
14 days", "Last 30 days", sets C-224's `days`, 14 at first, kept in the address
as `?days=`. Percentages are whole, rounded half up; a null figure shows "–".

From top to bottom:

1. The first that applies: "Every target is verified." when
   `targets_verified` equals a `targets_total` above 0; "At <per_day> a day,
   the rest is likely done on <likely> (between <earliest> and <latest>)." when
   `likely` is set; otherwise "Nothing was verified in the last 7 days, so
   there is no finish date yet."
2. A stacked bar chart of `verified` per day, one series per vendor of
   `by_vendor`, named in vendor words, headed "<sum> targets verified in <days>
   days, <sum ÷ days, one decimal> a day". Table: "Date", one column per
   vendor, "Total".
3. A line chart of `cycle` with the series "Typical" (`median_hours`) and
   "Slowest 1 in 10" (`p90_hours`), no point on a day with `count` 0. With a
   and b the first and last `median_hours` of days with a count, headed "Time
   to verify a target rose <p>% to <b> h", "fell <p>% to <b> h" or "held at <b>
   h", p = |b − a| ÷ a; "Hours from ready to verified" when under 2 days have a
   count. Table: "Date", "Typical", "Slowest 1 in 10", "Targets".
4. A bar chart of `first_try` ÷ `handed_in`, one bar per vendor, one series
   "First try", headed "<vendor> passes on the first try most often: <p>% of
   <handed_in> hand-ins", on a tie the vendor first alphabetically; "Nothing
   has been handed in yet" without vendors. Table: "Vendor", "First try",
   "Hand-ins", "Passed".
5. A bar chart of `attempts` ("1 attempt", "<n> attempts") and `escalated`
   ("Stuck"), one series "Targets", headed "<p>% of verified targets passed on
   their first attempt", p = the count for 1 ÷ the sum of `attempts`, or "No
   target is verified yet". Table: "Attempts", "Targets".
6. "Questions and answers": "<asked> questions asked", "<by_owner> answered by
   you", "<by_overseer> answered by the overseer", "<assumptions> assumptions
   made for you", "<median_wait_minutes> min typical wait for an answer",
   "<drafts_kept ÷ drafted>% of the overseer's drafts you kept" (with "–" for a
   wait that is null or a share of 0 drafts).
7. "By module": a table "Module", "Verified" ("<verified> of <targets>"),
   "First try" (`first_try_rate` as a percentage), "Typical time"
   (`median_hours`) and "Agent time" (`agent_hours`), in hours.
