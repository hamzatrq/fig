# console: screens for feedback, activity, adoption and reports

Project pages here sit under the project header and tabs of EN-501. Values are
shown with the console's words; lists come page by page with its pager. A
"<worker> (<vendor>)" with no worker reads "An agent".

## S-509  Agent feedback
Serves: J-32, J-33
Uses: EN-501, I-501, I-502, C-231, C-232

At `/p/<id>/feedback`: a tab list with the tabs "Feedback", which reads
"Feedback (<n> new)" while n feedback are `new`, "Retros" and "Step-back
reviews". The address keeps the tab as `?tab=feedback`, `retros` or `reviews`;
"Feedback" at first.

**Feedback.** A group of toggle buttons "About": "Anything", "Spec", "Setup",
"Tools", "Work", "fig", each followed by its count in the chosen state, and a
select "State": "New" (at first), "Noted", "Sent on", "Dismissed". Feedback
comes newest first, 20 a page, each with its `about` in those words, "<worker>
(<vendor>)", "while on <target ID>" linking to the item when it has a target,
its time and its text. A `new` or `noted` one has the buttons "Send on" (for
`about` fig: "Send to fig") and "Dismiss", and a `new` one also "Mark as noted".
They set the state `sent`, `dismissed` or `noted` and announce "Sent on as
report <report ID>.", "Dismissed." or "Marked as noted."; the feedback then
leaves the list. A refusal because fig's own project is not chosen announces
"Choose fig's own project in Settings first." A `sent` one shows "Sent as
report <report ID>". Empty: "No feedback here."

**Retros.** Newest first, 10 a page, each with "<worker> (<vendor>)", its time,
the answers given under "Went well", "Slowed me down", "Was unclear" and "fig
should" (an empty answer is left out), "Targets: <IDs>" and "Journeys: <IDs>".
Empty: "No retro yet. Each session gives one when it stops."

**Step-back reviews.** Newest first, each headed "Review <id>", with "Asked by
you", "Asked by the overseer" or "Opened because work slowed down", the reason
when set, its state ("Waiting for a session", "Under way with <worker>", or
"Done <done_at>"), and its summary once done. Then its proposals (C-232's
`GET /api/proposals?review=<id>`), oldest first: the title as an `h3`, the kind
(`spec` Spec, `checks` Checks, `setup` Setup, `process` Way of working, `tool`
Tool, `fig` fig), "Effort: <Small, Medium or Large>", and "Problem: <problem>",
"Change: <change>", "Gain: <gain>". A `new` proposal has a field "Note
(optional)" and the buttons "Accept" and "Decline", which decide it with the
note and announce "Accepted: <title>." or "Declined: <title>.". A decided one
shows "Accepted. It became report <report ID>." or "Declined.", and "Your
note: <note>" when it has one. Empty: "No step-back review yet. Press Step back
to start one."

## S-510  Activity
Serves: J-30
Uses: EN-501, I-501, I-502, C-227

At `/p/<id>/activity`: the project's activity, the last recorded first. A
select "Kind" ("Every kind", then the kinds below in that order), a field
"Target" applied when Enter is pressed in it, and the line "<total> entries"
("1 entry" for one).

A table with the columns "When", "Kind", "Target" (a link to the target's item,
or "–") and "What happened" (the entry's text). 20 rows a page, or 50 or 100 as
chosen in "Rows per page". The address keeps `kind`, `target`, `page` and
`size`; changing a filter goes back to page 1. Empty: "No activity matches."

Kinds are shown as: `synced` Published; `removed` Removed; `reset` Reset;
`claimed` Claimed; `submitted` Handed in; `passed` Passed; `failed` Failed;
`expired` Claim ran out; `fronted` Moved to the front; `escalated` Stuck;
`resumed` Tried again; `reopened` Tests reopened; `disagreed` Disagreement;
`asked` Asked; `answered` Answered; `drafted` Answer drafted; `started` Session
started; `ended` Session ended; `paused` Paused; `continued` Resumed; `staged`
Stage changed; `adopted` Adopted; `feedback` Feedback; `retro` Retro;
`reported` Reported; `report_closed` Report closed; `review_opened` Review
opened; `proposed` Proposal; `review_done` Review done; `draft_saved` Draft
saved; `notified` Notified you; `notify_failed` Notifying failed.

## S-513  Adoption
Serves: J-37
Uses: EN-501, I-501, I-502, C-207, C-208, C-239, C-240

At `/p/<id>/adoption`, from the adoption status (C-239) and the project's open
cards of kind `disagreement` (C-207). While the project's stage is not
`adopting` the page shows only "This project is not being adopted."

Sections, each with an `h2`:

1. "Ready to finish adoption" when the status says `ready`, with "Every way in
   names an item, every area is settled and no disagreement is open." and a
   button "Finish adoption". Pressing it finishes adoption and announces
   "Adoption finished. Workers may now change the code."; the project's stage
   becomes Building and the Adoption tab goes. Otherwise "Not ready to finish
   adoption", then each text of `missing` as a list item, and no button. Under
   either: "<n> ways in", "<n> areas" and "<n> disagreements open".
2. "Areas": a table "Area", "Build targets", "Verified", "Settled", "Share"
   (whole percent, rounded down) and "80% settled" ("Yes" or "Not yet"), in the
   board's order. Empty: "No area has build targets yet."
3. "Ways in": a select "Area" ("Every area", then each area of a way in,
   alphabetically) and a table "Way in" (its key), "Kind" (`page` Page,
   `endpoint` Endpoint, `command` Command, `job` Scheduled job, `message`
   Message), "Area" and "Item" (the item ID linking to its item page, or "No
   item yet"), 20 rows a page. Empty: "No way in is listed yet."
4. "Where the code and the spec disagree": the open disagreement cards, lowest
   card ID first, each with "Card <id>", its target ID linking to the item, its
   question, a button "Details" that shows the card's detail and hides it when
   pressed again (hidden at first), a field "Note (optional)", and one button
   per option labelled with the option's label, the recommended one also
   carrying "Recommended". Pressing an option answers the card with the note and
   announces "Answered: <label>."; the card leaves the list. Empty: "No
   disagreement is open."

## S-518  Improve fig
Serves: J-34
Uses: EN-501, I-501, I-502, C-233

At `/improve`, for the whole board, from the themes and the feedback about fig
of every project (C-233). Under the `h1` the line "What agents say about fig
itself, gathered from every project", then the figures "Feedback about fig:
<n>", "Open themes: <n>" and "Sent to fig: <n>" (themes sent).

Sections, each with an `h2`:

1. "Themes": the themes in the board's order. Each shows its title as an `h3`,
   its state ("Open", "Sent to fig" or "Dismissed"), "<n> feedback", one
   "<project>: <n>" per project its feedback comes from, in order of creation,
   and each of its feedback's text with "<worker> in <project>". An open theme
   has the buttons "Send to fig" and "Dismiss". "Send to fig" sends it and
   announces "Sent to fig as report <report ID>."; a refusal because fig's own
   project is not chosen announces "Choose fig's own project in Settings
   first." and changes nothing. "Dismiss" announces "Dismissed.". A sent theme
   shows "Sent to fig as report <report ID>". Empty: "No theme yet. The
   overseer groups feedback about fig into themes."
2. "Not in a theme yet": the feedback about fig without a theme, newest first,
   20 a page, each with its text, "<worker> (<vendor>) in <project>" and its
   time. Empty: "Every piece of feedback about fig is in a theme."

## S-519  Reports
Serves: J-38
Uses: EN-501, I-501, I-502, C-234

At `/p/<id>/reports`: what should change in the project, newest first.

A form "New report" has a select "Kind" (the report kinds, "Bug" first), a field
"Title" (at most 120 characters), a field "What should change" (at most 4000)
and a button "Send report". With an empty title or text it says "Give a title
and say what should change." and sends nothing. Sent, it announces "Report <id>
sent." (for kind `fig`, "Report <id> sent to fig's own project."), clears the
form and, unless it went to fig's own project, shows the report first in the
list. A refusal because fig's own project is not chosen says "Choose fig's own
project in Settings first."

Above the list, a select "State" ("Every state", "Open", "Being worked on", "In
the spec", "Declined" for `open`, `working`, `specced`, `declined`) and a select
"Kind" ("Every kind", then the report kinds). 20 reports a page; the address
keeps `state`, `kind` and `page`. Empty: "No report matches."

Each report shows "Report <id>", its title as an `h3`, its kind, its state, its
time, its text, and where it came from: "From <source>" (`feedback` agent
feedback, `proposal` a step-back review, `theme` a theme of feedback about fig,
`disagreement` a disagreement), or with no source "From <by>" (`owner` you,
`author` the author, `worker` an agent, `overseer` the overseer), followed by
" in <from_project>" when set. A specced one shows "In the spec since revision
<revision>", a declined one "Declined: <reason>".

An `open` or `working` report has a button "Decline", which shows a field "Why"
and a button "Decline report". With "Why" empty it says "Say why." and sends
nothing; otherwise it declines the report with that reason and announces
"Report <id> declined."
