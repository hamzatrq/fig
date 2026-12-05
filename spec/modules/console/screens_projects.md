# console: screens for one project and for making one

## S-503  Project overview
Serves: J-7, J-23, J-30, J-31, J-33, J-42
Uses: EN-501, EN-504, EN-502, I-501, I-502, C-209, C-210, C-215, C-224, C-226, C-227, C-228, C-232, C-244, C-247

Address `/p/<id>`, the tab "Overview". The header's buttons act as EN-504 says.

Under the project header, a summary whose `h2` states what matters most, the
first that holds of:

| Situation | `h2` |
|---|---|
| no spec published | No spec has been published yet. |
| every target verified | All <t> targets are verified. |
| the project is paused | Paused with <v> of <t> targets verified. |
| `likely` is known | On pace to finish about <likely>. |
| otherwise | Too little was verified this week to tell when the rest will be done. |

Then the figures "<v> of <t> targets verified"; "<n> targets verified this
week" with "(+<d> on the week before)" or "(−<d> on the week before)"; "<median>
h to verify a target", from the last day of `cycle` with a count, else "– to
verify a target"; "<n> cards wait for you".

Then the chart "Verified targets" of the last 14 days: series "Verified"
(`total_verified` by day) and "All targets" (today's `targets_total`, flat).
Its heading reads "<v> of <t> targets verified, the rest expected about
<likely>", or "<v> of <t> targets verified" when `likely` is null; then, when
known, "Expected between <earliest> and <latest> at this week's pace." Its
table has the columns "Day", "Verified" and "All targets".

Then these `h2` sections:

- "Journeys": each journey in scope, in natural order, as "<ID> <title>",
  "<v> of <t> items verified", the words of its journey test, and "Done" only
  when it is `done`;
- "Working now": each target in `claimed` or `submitted`, as a link named by
  its ID to its item, its state word and its worker; or "Nobody is working.";
- "Blocking the most": the first three blockers, each with its target, its
  state word and "Holds back <holds> targets", and a link "All blockers" to
  the Blockers tab; or "Nothing holds other work back.";
- "Latest results": the five entries of kind `passed` or `failed` recorded last
  (C-227 with `kind=passed` and `kind=failed`; an entry is `{at, kind, target, text}`), each "Pass" or "Fail", its
  target and its time, and a link "Activity" to the Activity tab; or "No
  results yet.";
- "Stages": each stage the project has been in, oldest first, as "<stage
  word>: <start date> to <end date>", or "<stage word>: since <start date>"
  for the current one.

## S-511  Project settings
Serves: J-21, J-26, J-28, J-23, J-31
Uses: EN-501, EN-505, I-501, I-502, C-215, C-216, C-222, C-228, C-238, C-243, C-244, EN-213, C-221

Address `/p/<id>/settings`, the tab "Settings". Each change is saved when made
and the page shows the status "Saved."

"Workers": a switch "Start sessions when there is work" (`launch`); then each
running session of the project as "<worker> (<vendor>), ends <time>" with a
button "Stop <worker>", or the line "No sessions running."; then the line "How
many run at once is set for the whole board." with a link "Board settings" to
`/settings`.

"Stop <worker>" opens a dialog "Stop <worker>?" saying "Its work goes back to
ready." with the buttons "Stop session" and "Cancel". "Stop session" asks the
board to stop the session and shows the status "Stopping <worker>."; a session
whose stop was asked for shows "Stopping" in place of the button. When the
session has ended already, the page shows the alert "<worker> has already
ended."

"Overseer": a switch "Overseer may answer for me" (`delegate`) with the line
"What it answers is listed under Done for you in the inbox."

"Stage": the line "Stage: <stage word>". In `discover`, `shape` and `detail` a
button "Move to Shape", "Move to Detail" or "Move to Building" moves the project
to the next stage; in `detail` the line "Publishing the spec also moves it to
Building." When the board refuses, the page shows the alert "The project cannot
move to that stage now." In `adopting` the line "Adoption ends on the Adoption
tab."

"Repository": fields "Name", "Repository" and "Branch" holding the project's
values and a button "Save". An empty "Repository" saves no repository. When the
board refuses, the page shows the alert "Check the fields."

"Tokens": buttons "New author token", "New worker token" and "New overseer
token", each making a token of the project shown once.

## S-512  New project
Serves: J-26, J-36
Uses: EN-501, I-501, I-502, C-215

Address `/new`. Makes a project in three steps, under the breadcrumb "Projects /
New project".

First, the `h1` "New project", the line "What are you starting from?" and two
buttons: "An idea", with "Nothing is built yet. You and the overseer agree on
the product, and nothing is built until you publish.", and "A product that
already exists", with "Agents spec the code as it is. Nothing in it can change
until every area is specced and every disagreement is settled."

Second, the `h1` "Start from an idea" or "Bring an existing product" and a form:

| Field | Help | Required |
|---|---|---|
| Project ID | 2 to 40 lower-case letters, digits and hyphens, starting with a letter. It never changes. | yes |
| Name | Shown everywhere in the console. The ID when empty. | no |
| Repository | For an idea: "Optional now; needed before building starts." For a product: "The code agents will read." | for a product |
| Branch | Agents commit to it. | holds `main` at first |

Then the list "What happens next": for an idea "Discover", "Shape", "Detail",
"Building"; for a product "Adopting", "Building"; each stage word with one
sentence. Buttons "Create the project" and "Back".

"Create the project" makes the project with the given fields and `origin`
`idea` or `code`; empty fields are left out. Nothing is sent when "Project ID"
breaks its form (the page marks the field with "Check the project ID.") or a
product has no repository (it marks "Repository" with "Give the repository of
the code."). A taken ID marks "Project ID" with "That project ID is taken.";
any other refusal shows the alert "Check the fields."

Third, the `h1` "<name> is ready", the line "Stage: <stage word>", and for each
of "Author token", "Worker token" and "Overseer token" the token with a button
shown as "Copy" and named "Copy <role> token", under the line "Shown once. Copy
it now." Then "In the repository, run:" and the command
`fig init --url <board address> --token <worker token>`, where the board address
is the page's origin with no trailing slash, such as `http://127.0.0.1:8000`,
and a link "Open the project" to `/p/<id>`. Leaving the page drops the tokens
for good.
