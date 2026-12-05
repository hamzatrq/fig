# console: data

## EN-501  The console: connecting, pages and layout
Uses: EN-503, EN-504, C-212, C-241, C-209, R-203, EN-209

The console is the board's web page, titled `fig`. The board answers it for
every GET path not under `/api/`, not `/healthz` and not a file of the build, so
every address below loads directly. Requests about one project name it with
`?project=<id>`, as R-203 says.

Until the browser holds a token the board accepts as the owner's, every address
shows only the connect page: the `h1` "Connect to your board", a field "Board
token" and a button "Connect", and no navigation. Any other token gives the
alert "That token was not accepted." An accepted token is kept in the browser;
a reload does not ask again.

| Address | Page | Its one `h1` |
|---|---|---|
| `/` | Projects | Projects |
| `/inbox` | Inbox | Inbox |
| `/improve` | Improve fig | Improve fig |
| `/settings` | Settings | Settings |
| `/new` | New project | New project |
| `/p/<id>` | the project's Overview | the project's name |
| `/p/<id>/<tab>` | that tab of the project | the project's name |
| `/p/<id>/item/<item ID>` | one item | the item's, as its page says |
| any other | Page not found | Page not found |
| `/p/<id>...` for no project | Project not found | Project not found |

Tabs: `product` (and `product/<section>`), `work`, `blockers`, `analytics`,
`feedback`, `reports`, `activity`, `settings`, `adoption`. "Page not found"
says "This page does not exist." and "Project not found" says "There is no
project <id>.", each with a link "Projects"; neither has a project header.

At 820 CSS pixels wide and more, a navigation landmark "Board" at the side links
"Projects", "Inbox", "Improve fig", "Settings", then each project in order of
creation, named "<name> <verified>/<total>" from its targets, then "New
project".
Narrower, a top bar holds "fig" and a select "Go to a project" (options "All
projects", each project's name, "New project"), and a navigation landmark "Tabs"
fixed at the bottom links "Projects", "Inbox", "Improve" and "Settings". While N
cards are open in all projects, the inbox link reads "Inbox (N)". The current
page's link has `aria-current="page"`.

## EN-502  Charts and diagrams

Every chart:

- sits under a heading that states what it shows most, as the page gives it;
- has a legend naming every series, also when there is only one; every series
  has a name;
- has a button "Show as table" that puts a table with the chart's numbers in
  its place: one row per point, one column per series with the series' name as
  heading, and any further columns the page names, such as "Change" or
  "Total"; the button then reads "Show as chart" and brings the chart back.

Every diagram sits in a canvas that:

- has the buttons "Zoom in", "Zoom out", "Fit" (the whole diagram in view) and
  "Full screen", which fills the window and then reads "Close"; Escape also
  closes it;
- moves when dragged with the mouse, and zooms with the wheel while ctrl is
  held; the wheel alone scrolls the page; on a touch screen a finger drags and
  pinching zooms, which the library does and no test checks;
- takes focus with Tab; while it has focus the arrow keys move the diagram and
  `+` and `-` zoom;
- shows the whole diagram when it first appears;
- has a button "Show as text" that puts the same content in its place as a list
  or a table, naming every box and every line between boxes; the button then
  reads "Show as picture". This text is the keyboard's way to reach a box: the
  boxes themselves need not take focus.

Every box of a diagram carries its name as text.

## EN-503  Console words and messages
Uses: G-6

Every page reads the board again every 10 seconds without a reload, but never
replaces a value the owner is typing: a field the owner changed keeps its value
until it is saved or left. When the board cannot be reached the page shows the
alert "Cannot reach the board. Trying again." and keeps what it showed. A
refusal a page names no words for shows the alert "The board refused that.
Nothing was changed."

The console never shows error codes, JSON, `null`, `undefined` or a stack trace
of its own. Text quoted from the spec, from reports, from cards' details and
from agents is exempt: it is shown as written, preformatted.

Board values are shown with these words. Target states: "Blocked" (`blocked`),
"Ready" (`ready`), "In progress" (`claimed`), "With the judge" (`submitted`),
"Waiting for you" (`waiting`), "Verified" (`verified`), "Stuck" (`escalated`).
Card kinds: "Question", "Assumption", "Stuck" (`escalation`), "Disagreement".
Report kinds: "Bug", "Missing feature" (`feature`), "Problem between parts"
(`integration`), "Debt in the code" (`debt`), "Setup problem" (`setup`),
"Problem with fig" (`fig`), "Improvement", "Correction". Stages: "Discover",
"Shape", "Detail", "Adopting", "Building". Vendors: "Claude" (`anthropic`),
"Codex" (`openai`), "Antigravity" (`google`), any other as written. A journey's
test: "No flow" (`none`), "Journey test not written" (`unwritten`), "Not run
yet" (`not_run`), "Works end to end" (`passing`), "Fails end to end since
<since>" (`failing`, with the `since` of its `test`). A worker is shown as
"<worker> (<vendor>)", and as "An agent" when there is none.

A count is written with its noun in the singular for 1 and in the plural
otherwise: "1 target", "0 targets", "2 targets"; "1 card waits", "2 cards
wait".

Times come from the board and are shown in UTC: a date as `Dec 3, 2026`, a time
as `Dec 3, 2026, 10:15 UTC`. Hours always have one decimal and " h", in tables
too: `2.0 h`. The console shows no time relative to the browser's own clock.

Every list shown page by page has the line "Page <n> of <m>" and the buttons
"Previous page" and "Next page"; a button that would leave the pages is
disabled.

## EN-504  The project header
Uses: EN-503

Every page of one project, its tabs and its item pages, starts with the project
header:

- a breadcrumb "Projects / <name>";
- the project's name, which is the page's `h1` on a tab and plain text on an
  item page, where the item takes the `h1`;
- the line "<repository> · <branch> · revision <revision>", with "No
  repository" for no repository and "nothing published" in place of "revision
  <revision>" before any publish;
- the stage word, and "Paused" while the project is paused;
- a button "Pause", or "Resume" while paused, a button "Step back" and a
  button "Tell the overseer";
- a navigation landmark "Project" with the tab links "Overview", "Product",
  "Work", "Blockers", "Analytics", "Agent feedback", "Reports", "Activity" and
  "Settings", and "Adoption" first while the stage is `adopting`. The current
  tab's link has `aria-current="page"`; on an item page no tab is current.

"Pause" pauses the project and shows the status "Paused. No new work is handed
out."; "Resume" resumes it and shows the status "Resumed." "Step back" opens a
step-back review and shows the status "A step-back review has started. Its
proposals will appear under Agent feedback, Step-back reviews.", or the alert
"A step-back review is already under way." when one is open.

"Tell the overseer" opens a dialog "Tell the overseer" with a field "What
should the overseer know?" and the buttons "Send" and "Cancel". "Send" sends
the text as a note to the project's overseer and shows the status "Sent to the
overseer."; with an empty field nothing is sent and the page marks the field
with "Write a note."

## EN-505  A token shown once
Uses: EN-503

A button "New <role> token" opens a dialog named "Make a new <role> token?"
saying "The old one stops working at once.", with the buttons "Make a new token"
and "Cancel". "Cancel" changes nothing. "Make a new token" asks the board for
the new token and shows it under "<Role> token", with the line "Shown once.
Copy it now.", a button shown as "Copy" and named "Copy <role> token", which
puts it on the clipboard, and a button "Done". After "Done", or after leaving
the page, the token is never shown again.
