# console: data

## EN-501  The console: connecting, pages and layout
Uses: EN-503, C-212, C-241, C-209

The console is the board's web page, titled `fig`. The board answers it for
every GET path not under `/api/`, not `/healthz` and not a file of the build, so
every route below loads directly.

Until the browser holds a token the board accepts as the owner's, every route
shows only a field "Board token" and a button "Connect". Any other token gives
"That token was not accepted." An accepted token is kept in the browser; a
reload does not ask again. Requests about one project name it with the query
parameter `project`.

| Route | Page and its `h1` |
|---|---|
| `/` | Projects |
| `/inbox` | Inbox |
| `/improve` | Improve fig |
| `/settings` | Settings |
| `/new` | New project |
| `/p/<id>` | the project's Overview; `h1` the project's name |
| `/p/<id>/<tab>` | that tab of the project; `h1` the project's name |
| `/p/<id>/item/<item ID>` | one item; `h1` its ID and title |

Tabs: `product` (and `product/<section>`), `work`, `blockers`, `analytics`,
`feedback`, `reports`, `activity`, `settings`, `adoption`.

At 820 CSS pixels wide and more, a navigation landmark "Board" at the side links
"Projects", "Inbox", "Improve fig", "Settings", then each project in order of
creation, reading its name and `<verified>/<total>` targets, then "New project".
Narrower, a top bar holds "fig" and a select "Go to a project" (options "All
projects", each project's name, "New project"), and a navigation landmark "Tabs"
fixed at the bottom links "Projects", "Inbox", "Improve" and "Settings". While N
cards are open in all projects, the inbox link reads "Inbox (N)". The current
page's link has `aria-current="page"`.

Every project page starts with its header: a breadcrumb "Projects / <name>";
the `h1`; the line "<repository> · <branch> · revision <revision>", with "No
repository" and "nothing published" for what is absent; the stage word, and
"Paused" while paused; a button "Pause" (or "Resume" while paused) and a button
"Step back". Then a navigation landmark "Project" links the tabs "Overview",
"Product", "Work", "Blockers", "Analytics", "Agent feedback", "Reports",
"Activity" and "Settings", with "Adoption" first while the stage is `adopting`.

"Pause" pauses the project and says "Paused. No new work is handed out.";
"Resume" resumes it and says "Resumed." "Step back" opens a step-back review
and says "A step-back review has started. Its proposals will come to your
inbox.", or "A step-back review is already under way." when one is open.

## EN-502  Charts and diagrams

Every chart:

- sits under a heading that states what it shows most, as the page gives it;
- has a legend naming each series in words, also when there is one series;
- has a button "Show as table" that puts a table with the chart's numbers in
  its place, one row per point and one column per series, with column headings;
  the button then reads "Show as chart" and brings the chart back.

Every diagram sits in a canvas that:

- has the buttons "Zoom in", "Zoom out", "Fit" (the whole diagram in view) and
  "Full screen", which fills the window and then reads "Close"; Escape also
  closes it;
- moves when dragged with a mouse or a finger, and zooms by pinching or by the
  wheel with ctrl held; the wheel alone scrolls the page;
- shows the whole diagram when it first appears;
- has a button "Show as text" that puts the same content in its place as a list
  or a table, naming every box and every line between boxes; the button then
  reads "Show as picture".

What a chart or diagram shows is also never told by colour alone: series and
boxes carry their names or a pattern.

## EN-503  Console words and messages
Uses: G-6

Every page reads the board again every 10 seconds without a reload. When the
board cannot be reached the page says "Cannot reach the board. Trying again."
and keeps what it showed. An unknown route shows "This page does not exist.",
an unknown project "There is no project <id>.", each with a link "Projects". A refusal a page names no words for shows "The
board refused that. Nothing was changed." The console never shows error codes,
JSON, `null`, `undefined` or a stack trace.

Board values are always shown with these words.

| Target state | Shown as |
|---|---|
| `blocked` | Blocked |
| `ready` | Ready |
| `claimed` | In progress |
| `submitted` | With the judge |
| `waiting` | Waiting for you |
| `verified` | Verified |
| `escalated` | Stuck |

| Card kind | Shown as |
|---|---|
| `question` | Question |
| `assumption` | Assumption |
| `escalation` | Stuck |
| `disagreement` | Disagreement |

| Report kind | Shown as |
|---|---|
| `bug` | Bug |
| `feature` | Missing feature |
| `integration` | Problem between parts |
| `debt` | Debt in the code |
| `setup` | Setup problem |
| `fig` | Problem with fig |
| `improvement` | Improvement |
| `correction` | Correction |

| Stage | Shown as |
|---|---|
| `discover` | Discover |
| `shape` | Shape |
| `detail` | Detail |
| `adopting` | Adopting |
| `building` | Building |

| Vendor | Shown as |
|---|---|
| `anthropic` | Claude |
| `openai` | Codex |
| `google` | Antigravity |

Any other vendor is shown as written.

Times come from the board and are shown in UTC: a date as `Dec 3, 2026`, a time
as `Dec 3, 2026, 10:15 UTC`. A duration in hours has one decimal and the unit
`h`, as `4.2 h`. The console shows no time relative to the browser's own clock.

A list shown page by page has the line "Page <n> of <m>" and the buttons
"Previous page" and "Next page"; a button that would leave the pages is
disabled.
