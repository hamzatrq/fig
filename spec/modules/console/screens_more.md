# console: screens for feedback, activity, adoption and reports

## S-509  Agent feedback
Serves: J-32, J-33
Uses: EN-501, EN-503, I-501, I-502, EN-216, EN-217, EN-218, EN-219, EN-221, C-231, C-232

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
They set the state `sent`, `dismissed` or `noted` and show the status "Sent on
as report <report ID>.", "Dismissed." or "Marked as noted."; the feedback then
leaves the list. A refusal because fig's own project is not chosen shows the
alert "Choose fig's own project in Settings first." A `sent` one shows "Sent as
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
note and show the status "Accepted: <title>." or "Declined: <title>.". A
decided one
shows "Accepted. It became report <report ID>." or "Declined.", and "Your
note: <note>" when it has one. Empty: "No step-back review yet. Press Step back
to start one."

## S-510  Activity
Serves: J-30
Uses: EN-501, EN-503, I-501, I-502, EN-207, EN-226, C-205, C-227, C-244, C-245, C-246, C-247

At `/p/<id>/activity`: the project's activity, the last recorded first. A
select "Kind" ("Every kind", then the kinds below in that order), a field
"Target" applied when Enter is pressed in it, and the line "<total> entries".

A table with the columns "When", "Kind", "Target" (a link to the target's item,
or "–") and "What happened" (the entry's text). A `note` entry's text, `The
owner sent note <id>.`, names a note of C-244; under it the row shows that
note's text in full, line breaks kept, then "Read <read_at>" or "Not read yet".
20 rows a page, or 50 or 100 as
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
saved; `notified` Notified you; `notify_failed` Notifying failed; `note` Note
to the overseer; `note_read` Note read; `stop_requested` Session stop asked;
`token_made` New token; `journey_moved` Journey moved; `reviews_opened_all`
Reviews started everywhere; `stale` Sent back: not on the latest work;
`journey_passed` Works end to end; `journey_failed` Fails end to end.

## S-513  Adoption
Serves: J-37
Uses: EN-501, EN-503, I-501, I-502, EN-202, EN-209, EN-225, R-205, C-207, C-208, C-215, C-239, C-240

At `/p/<id>/adoption`, from the adoption status (C-239) and the project's open
cards of kind `disagreement` (C-207). While the project's stage is not
`adopting` the page has the project header and under it only "This project is
not being adopted."

Sections, each with an `h2`:

1. "Ready to finish adoption" when the status says `ready`, with "Every way in
   names an item, every area is settled and no disagreement is open." and a
   button "Finish adoption". Pressing it finishes adoption and shows the status
   "Adoption finished. Workers may now change the code."; the project's stage
   becomes Building and the Adoption tab goes. Otherwise "Not ready to finish
   adoption", then each text of `missing` as a list item, and no button. Under
   either: "<n> ways in", "<n> areas" and "<n> disagreements open".
2. "Areas": a table "Area", "Build targets", "Verified", "Settled", "Share"
   (whole percent, rounded down) and "Adopted" ("Yes" when the area's
   `adopted` is true, otherwise "Not yet"), in the board's order. An area whose
   `share` is null shows "No build targets" as its share.
   Empty: "No area is listed yet."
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
   shows the status "Answered: <label>."; the card leaves the list. Empty: "No
   disagreement is open."

## S-518  Improve fig
Serves: J-32, J-34
Uses: EN-501, EN-503, I-501, I-502, EN-209, EN-216, EN-220, EN-224, C-215, C-229, C-231, C-233

At `/improve`, for the whole board, from the themes and the feedback about fig
of every project (C-233). A project is named by its name. Under the `h1` the line "What agents say about fig
itself, gathered from every project", then the figures "Feedback about fig:
<n>", "Open themes: <n>" and "Sent to fig: <n>" (themes sent).

Sections, each with an `h2`:

1. "Themes": the themes in the board's order. Each shows its title as an `h3`,
   its state ("Open", "Sent to fig" or "Dismissed"), "<n> feedback", one
   "<project>: <n>" per project its feedback comes from, in order of creation,
   and each of its feedback's text with "<worker> in <project>". An open theme
   has the buttons "Send to fig" and "Dismiss". "Send to fig" sends it and
   shows the status "Sent to fig as report <report ID>."; a refusal because
   fig's own project is not chosen shows the alert "Choose fig's own project in
   Settings first." and changes nothing. "Dismiss" shows the status
   "Dismissed.". A sent theme
   shows "Sent to fig as report <report ID>". Empty: "No theme yet. The
   overseer groups feedback about fig into themes."
2. "Not in a theme yet": the feedback about fig without a theme, newest first,
   20 a page, each with its text, "<worker> (<vendor>) in <project>" and its
   time. Empty: "Every piece of feedback about fig is in a theme."

## S-519  Reports
Serves: J-34, J-38
Uses: EN-501, EN-503, I-501, I-502, EN-209, EN-221, EN-224, C-215, C-216, C-229, C-234

At `/p/<id>/reports`: what should change in the project, newest first.

A form "New report" has a select "Kind" (the report kinds, "Bug" first), a field
"Title" (at most 120 characters), a field "What should change" (at most 4000)
and a button "Send report". It sends nothing while "Title" or "What should
change" is empty, and marks the empty field with "Give a title." or "Say what
should change.". Sent, it shows the status "Report <id> sent." (for kind `fig`,
"Report <id> sent to fig's own project."), clears the form and, unless it went
to fig's own project, shows the report first in the list. A refusal because
fig's own project is not chosen shows the alert "Choose fig's own project in
Settings first."

Above the list, a select "State" ("Every state", "Open", "Being worked on", "In
the spec", "Declined" for `open`, `working`, `specced`, `declined`) and a select
"Kind" ("Every kind", then the report kinds). 20 reports a page; the address
keeps `state`, `kind` and `page`. Empty: "No report matches."

Each report shows "Report <id>", its title as an `h3`, its kind, its state, its
time, its text, and where it came from: "From <source>" (`feedback` agent
feedback, `proposal` a step-back review, `theme` a theme of feedback about fig,
`disagreement` a disagreement), or with no source "From <by>" (`owner` you,
`author` the author, `worker` an agent, `overseer` the overseer), followed by
" in <name of from_project>" when set. A specced one shows "In the spec since revision
<revision>", a declined one "Declined: <reason>".

An `open` or `working` report has a button "Decline", which shows a field "Why"
and a button "Decline report". With "Why" empty it sends nothing and marks the
field with "Say why."; otherwise it declines the report with that reason and
shows the status "Report <id> declined."
