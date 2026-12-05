# console: screens for the whole board

## S-501  Projects
Serves: J-7, J-26, J-27, J-33, J-42
Uses: EN-501, EN-502, I-501, I-502, C-241, C-214, C-215, C-228, C-246, C-222, C-232, C-236

Address `/`, the first page after connecting.

Under the `h1` "Projects": the line "Everything this board builds", a link "New
project" to `/new` and a button "Step back in every project".

Then a summary with an `h2` that states what matters most: "Nothing waits for
you.", "1 card waits for you." or "<N> cards wait for you.", with N the open
cards of all projects; when N is more than 0 a link "Open the inbox" follows.
Under it the figure "<n> targets verified today", the sum over all projects.

Then the judge line, counted from the board's `now`: "Judge last checked in less
than a minute ago", "Judge last checked in 1 minute ago", "Judge last checked in
<N> minutes ago" with N the whole minutes rounded down, or "The judge has not
checked in yet" when `seen_at` is null. When `waiting_since` is more than 10
minutes before `now` and `seen_at` is null or more than 10 minutes before
`now`, the warning "Handed-in work is waiting and the judge is not running."
follows.

Then one card per project, in order of creation, an `article` named by its
`h2`, which holds a link named by the project's name to `/p/<id>`. It shows:
"Paused" while paused, else its stage word; its repository or "No repository";
"<verified> of <total> targets verified"; "<d> of <n> journeys done", from
`journeys_done` and `journeys_total`; "Verified today: <n>"; "Waits for you:
<n>" ("nothing" at 0); "<n> sessions running"; "<n> proposals" while it has
open proposals; "Draft waiting" while it has a draft; "Finish: done" when there
are targets and all are verified, otherwise "Finish: about <likely date>" or,
when `likely` is null, "Finish: not known yet"; and in `adopting` "Changes are
locked until adoption ends."

Each card has a small chart of `cumulative`, the series "Verified", under the
heading "From <first> to <last> targets verified in 14 days"; its table has the
columns "Day" and "Verified", the 14 days ending today.

"Step back in every project" opens a dialog of that name with a field "Why
(optional)" and the buttons "Start reviews" and "Cancel". "Start reviews" opens
a step-back review in every project that has none open, with the reason when
one was typed, and shows the status "Step-back reviews started in <n>
projects.", or "Every project already has one open." when none was opened.

## S-502  Inbox
Serves: J-5, J-6, J-7, J-28, J-23, J-33
Uses: EN-501, I-501, I-502, C-207, C-208, C-219, C-215, C-216, C-218, C-232, C-236, EN-202, EN-211, EN-219, EN-222

Address `/inbox`.

Under the `h1` "Inbox": a group "Project" of toggle buttons, "All projects (N)"
and one per project "<name> (N)", with N its open cards, exactly one pressed;
and a select "Kind" with "Every kind", "Questions",
"Stuck" and "Disagreements". The pressed project is kept in the address as
`?project=<id>`; at first it is "All projects". The kind applies to open cards
only; every section follows the project.

Open cards come first, lowest card ID first, each an `article` named by its
`h2`, the question, with:

1. its kind word, its project's name, "card <id>" and, when it has a target,
   a link named by the target ID to that item's page;
2. "Would change if: <flip>" when it has a flip;
3. "Overseer suggests: <label of the drafted option>" and the reasoning, when
   drafted;
4. with a detail, a button "Details" that shows and hides it, preformatted and
   hidden at first;
5. a field "Note (optional)";
6. one button per option, named by its label alone; the recommended option's
   button is followed by the text "Recommended", which describes it
   (`aria-describedby`).

An option button answers the card with it and the note, if typed. The card
leaves without a reload and the page shows the status
"Answered card <id>: <label>.", or the alert "Someone answered this card
already." when it was answered already. With no open card to show, the page
says "Nothing needs you right now."

Then these `h2` sections, each shown only when it has something:

- "Proposals": proposals in state `new`, oldest first, each an `article` named
  by its `h3`, the title, with its project's name, "Effort: <Small, Medium or
  Large>", "Problem: <problem>", "Change: <change>", "Gain: <gain>", a field
  "Note (optional)" and buttons "Accept" and "Decline", named "Accept <title>"
  and "Decline <title>". They decide it with the note and show the status
  "Accepted: <title>." or "Declined: <title>."; it then leaves.
- "Drafts to publish": per project with a draft, a link "Draft of <name>" to
  `/p/<id>/product?draft=1` and "Saved <time>: <a> added, <c> changed, <r>
  removed".
- "Answered": the 20 cards the owner answered last, last first, each with its
  question and "You chose: <label>";
- "Assumptions made for you": cards of kind `assumption`, highest ID first,
  each with its question and "Assumed: <label>";
- "Done for you": the actions, last recorded first, each with its project's
  name and its text, 10 to a page.

## S-504  Settings
Serves: J-21, J-31, J-33, J-34, J-41
Uses: EN-501, EN-505, I-501, I-502, C-220, C-229, C-242, C-215, EN-212, EN-224, C-204

Address `/settings`. Under the `h1` "Settings" the line "For the whole board.
Each project has its own under its Settings tab." Then these `h2` sections. A
change is saved when made, with the status "Saved."; a removal shows "Removed.".
No secret or address is ever shown, also not after a reload. In "Connections"
and "Notifications" a button shown as "Save" or "Remove" is named after its
field, such as "Save Claude token".

"Connections": a group each for "Claude", "Codex" and "GitHub" (`claude`,
`codex`, `github`), saying "Connected, updated <date>" or "Not connected", with
a hidden-text field "Claude token", "Codex login" or "GitHub token", "Save",
and while connected "Remove". Help lines:

| Group | Help |
|---|---|
| Claude | Run `claude setup-token` on your computer and paste the token. |
| Codex | Run `codex login --device-auth`, then paste the contents of `~/.codex/auth.json`. |
| GitHub | Paste a token that can read and push your projects' repositories. |

"Sessions at once": number fields "Claude sessions at once" and "Codex sessions
at once" (`limits`), 0 to 10, with buttons "Fewer Claude sessions" and "More
Claude sessions" (likewise Codex), disabled at the ends.

"Notifications": a group each for "Phone (ntfy)" and "Slack", saying "Set,
updated <date>" or "Not set", with a hidden-text field "ntfy topic address" or
"Slack webhook address", "Save" and, while set, "Remove". A refused address
marks the field with "Give an address that starts with https://." A group "Tell
me when" holds one checkbox per event: "A card needs me" (`card`), "A journey is
verified" (`journey`), "A whole project is verified" (`project`), "The judge
has gone quiet with work waiting" (`judge_quiet`), "A step-back review has
proposals" (`proposals`).

"Step-back reviews": a field "Start a review when targets take longer by (%)"
(`review_slowdown`) and "Save"; outside 10 to 500 nothing is sent and the field
is marked with "Choose a number from 10 to 500."

"fig's own project": a select "Reports about fig go to" with "Nowhere yet"
(`null`) and each project's name.

"Board tokens": the line "The owner token is set where the board runs.", then a
group each for "Runner token" and "Launcher token" saying "Set where the board
runs", "Made here on <date>" or "Not set", with a button "New runner token" or
"New launcher token" that makes a token shown once.

"This browser": a button "Disconnect" that forgets the token and shows the
connect page.
