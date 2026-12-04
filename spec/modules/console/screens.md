# console: screens

## S-501  Coverage view
Serves: J-7, J-27
Uses: EN-501, C-209, C-211, C-212, C-214

Shows how much of each journey is built.

From top to bottom:

1. A summary line: "<items_verified> of <items_total> items verified".
2. A line about the judge, counted from the board's `now`: "Judge last checked
   in less than a minute ago", "Judge last checked in 1 minute ago", "Judge last
   checked in <N> minutes ago" with N the whole minutes rounded down, or "The
   judge has not checked in yet" when `seen_at` is null. When `waiting_since` is
   more than 10 minutes before `now` and `seen_at` is null or more than 10
   minutes before `now`, it is followed by the warning "Handed-in work is
   waiting and the judge is not running."
3. One section per journey with status `in`, in natural order. Its heading is
   the journey's title. Under it the line "<verified> of <total> verified" for
   that journey, then one row per item of the journey.
4. A section headed "Later" listing the titles of journeys with status `later`,
   and a section headed "Not building" listing those with status `never`. A
   section with nothing to list is not shown.

An item row shows the item's ID, its title, and the two phrases
"Tests: <state words>" and "Build: <state words>". The row is a button.

Pressing an item row opens a detail panel for that item, headed by its ID and
title. The panel shows the item's body as written, then under the heading
"Examples" each example that checks it with its ID, title and body, then, when
other items link to it, a line "Used by: <IDs>". A button "Close" closes the
panel.

Before any spec is published the view shows only "No spec has been published yet."

## S-502  Inbox view
Serves: J-5, J-6, J-7, J-28
Uses: EN-501, C-207, C-208, C-212, C-219

Shows the cards and lets the owner answer them.

Open cards come first, lowest card ID first. When there are none the view says
"Nothing needs you right now."

An open card shows:

1. its kind in words and, when it has a target, the target ID;
2. the question;
3. when it has a `flip`, the line "Would change if: <flip>";
   when it has a `draft`, the line "Overseer suggests: <label of the drafted
   option>" followed by the draft's reasoning;
4. when it has a `detail`, a control "Details" that shows the detail text when
   pressed and hides it again when pressed again; the detail is hidden at first;
5. a text field labelled "Note (optional)";
6. one button per option, labelled with the option's label; the recommended
   option's button also carries the word "Recommended".

Pressing an option button answers the card with that option and the note. The
card then leaves the open cards without a reload.

Under the open cards, a section headed "Answered" lists the cards the owner
answered, highest card ID first, each with its question and the line
"You chose: <label of the answer>". A section headed "Done for you" lists the
project's actions, the last recorded first, each with its text. A section headed
"Assumptions made for you" lists cards of kind `assumption`, highest card ID
first, each with its question and the line "Assumed: <label of the answer>". A
section with nothing to list is not shown.
