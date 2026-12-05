# console: the Product tab

The Product tab draws a project's spec as pictures and lists: how journeys reach
the code, each journey's flow, the screens, the data, the lifecycles, what each
revision changed, the decisions and the glossary.

## S-514  Product: sections, stages and the draft
Serves: J-35, J-23, J-39
Uses: EN-501, EN-209, EN-222, I-501, I-502, C-201, C-215, C-235, C-236, C-237, C-238

The tab draws the project's spec as the board gives it (C-235), in eight
sections at `/p/<id>/product/<section>`; `/p/<id>/product` shows the first. A
navigation landmark "Product" links them in this order, the current one with
`aria-current="page"`: "Map" (`map`), "Flows" (`flows`), "Screens"
(`screens`), "Data" (`data`), "Lifecycles" (`lifecycles`), "Changes"
(`changes`), "Decisions" (`decisions`) and "Glossary" (`glossary`).

Above the links a list "Stages" shows the stages of the project's way, read
from its `stages` (C-215): Discover, Shape, Detail and Building when its first
stage was `discover`; Adopting and Building when it was `adopting`; Building
alone otherwise. A stage the project has left reads "<stage> · ended <date>";
the current one reads "<stage> · now" and has `aria-current="step"`; a stage
not reached yet shows only its word.

**The draft.** While the project has a draft (C-236), a region "Draft" says
"A draft was saved on <time>: <a> added, <c> changed, <r> removed." and then
the draft's note. It holds a switch "Show the draft", a field "Revision" filled
with the draft's `saved_at` written `YYYYMMDD-HHMM` in UTC, and a button
"Publish the draft".

"Publish the draft" publishes the draft under the revision in the field. Then
the page announces "Published <revision>.", followed by "Removed: <IDs>." when
the draft removed items, and the region goes. When the board
refuses because of the project's stage (`NOT_READY_TO_BUILD`) the region says
"Move the project to Detail before publishing."; when the draft has findings
(`SPEC_INVALID`) it says "The draft has problems the overseer must fix first."
A refusal changes nothing.

While "Show the draft" is on, the address carries `draft=1`, the line "You are
looking at the draft. It is not published." is shown, and every section draws
the draft (C-235 with `draft=true`). Wherever a section names an item the
draft adds, changes or removes, it carries the words
"New in the draft", "Changed in the draft" or "Removed in the draft"; in a
diagram these words are in the item's box. Opening an address with `draft=1`
turns the switch on.

A project with a draft and no published spec always shows the draft, and the
region has no switch. A project with neither shows the stages and "Nothing to
draw yet. The overseer's first draft will appear here." in place of the
sections.

## S-515  Product: map and journeys
Serves: J-35
Uses: S-514, EN-501, EN-502, I-501, I-502, C-201, C-202, C-203, C-205, C-209, C-235, C-245

**Map** (`map`). Under the heading "How the journeys reach the code", a diagram
has three columns, from the items drawn (published or draft): journeys whose
`Status` is `in`, contracts and screens serving one of them, and their modules.
Lines join each journey to each item serving it, and each item to its module.
Target states come from C-209; an item it does not list has no targets. A
journey's box reads its ID, title and "<v>/<t>", its items' targets verified
of all. An item's box reads its ID and one of these words, which a legend
explains:

| The item's two targets | Box reads |
|---|---|
| both `verified` | Verified |
| one is `waiting` or `escalated` | Needs you |
| otherwise, one is `claimed`, `submitted` or `verified` | In progress |
| otherwise | Not started |

The text version is a table "Journey", "Item", "Module", "Tests", "Build", one
row per journey and item serving it, journeys then items in natural order,
states in words or `-` without targets.

Pressing a journey or item, as a box or in the text version, selects it and
puts `select=<ID>` in the address. A panel above the diagram shows it; with
none it says "Choose a journey or an item to see what it
connects to." For a journey: its ID and title, "<v> of <t> targets verified" or
"No item serves it yet.", its items' IDs under their module names (each
selects that item), and a link "See its flow" to
`flows?journey=<ID>` when it has a flow. For an item: its ID, module and title,
"Tests: <state>" and "Build: <state>", "Serves" with the journeys' IDs (each
selects that journey), and a link "Open the item" to `/p/<id>/item/<ID>`.

**Journeys.** Under the diagram, a list "Journeys" holds every journey drawn,
in natural order: its ID, its title, the words "In scope", "Later"
or "Not building" for its `Status` `in`, `later` or `never`, and a button "Move
to later" for a journey in scope or "Move to in" for any other. A button's
accessible name is its label, a colon, and the journey's ID and title, as
"Move to later: <ID> <title>". Pressing it moves the journey into the project's
draft (C-245); the page announces "Added to the draft. Publish it under
Draft." and shows the draft as S-514 does, "Show the draft" on.

## S-516  Product: screens, flows and lifecycles
Serves: J-35
Uses: S-514, EN-102, EN-109, R-103, EN-501, EN-502, I-501, I-502, C-201, C-235

**Screens** (`screens`). One entry per screen of the spec, in natural order,
headed by its title, with its ID, the line "Serves: <journey IDs>" and the line
"Uses: <IDs>" naming the contracts in its `Uses`. Each journey ID links to
`map?select=<ID>` and each contract ID to `/p/<id>/item/<ID>`. With no screen
the section says "This spec has no screens."

**Flows** (`flows`). One button per journey that has a flow, in natural order,
labelled "<ID> <title>"; the chosen one has `aria-pressed="true"` and is in the
address as `journey=<ID>`, at first the first one. Then "Journeys without a
flow: <IDs>" naming in-scope journeys that have none. With no flow at all the
section says "No journey has a flow yet. The overseer writes one into each
journey as it details it."

Under the heading "<ID> · <title>", a diagram has one lane per actor, named as
written, in order of first appearance; one box per step in its actor's lane,
reading its `Does` and its `Item`; and an arrow from each step to every step in
its `Next`. The text version is a table "Step", "Actor", "Does", "Item", "Next"
holding the rows as written. In both, an `Item` links to `/p/<id>/item/<Item>`.

A disclosure "The spec text this is drawn from" shows the journey's heading
line and body as written, preformatted so every space is kept, then "The overseer writes this table in the journey.
The checker makes sure every contract and screen in it serves the journey."

**Lifecycles** (`lifecycles`). One part per lifecycle of the spec, in natural
order, headed "<ID> · <title>", each with its own diagram: one box per state in
its `States`; a start mark pointing at its initial state (its `Initial`, else
the first of its `States`); and, for each row of its table whose `From` and
`To` are states, an arrow from `From` to `To`
labelled with the `Event`, drawn once when rows share all three. Rows whose
`From` is `any` are listed under the diagram as "From any state, <event> leads
to <To>." Rows whose `To` is a refusal, `refuse` and a code, are neither drawn nor
listed. The text
version is a table "From", "Event", "Condition", "To" holding the drawn and
listed rows as written, with `any` shown as "any state". With no lifecycle the
section says "This spec has no lifecycles."

## S-517  Product: data, changes, decisions and glossary
Serves: J-35, J-39
Uses: S-514, EN-106, EN-223, EN-501, EN-502, I-501, I-502, C-201, C-235, C-237

**Data** (`data`). Under the heading "What the product keeps", a diagram has
one box per entity of the spec, reading its title and its fields: the values of
the column `Field` of its table, when its table has that column. A line joins
two entities when either one links to the other. The text version is a table
"Entity", "Fields", "Connected to", one row per entity in natural order, fields
and connected entities' titles separated by commas.

Pressing an entity, as a box or in the text version, selects it and puts
`entity=<ID>` in the address. A panel then shows its ID, title and fields, the
line "Connected to:" with one button per connected entity, which selects that
entity, and a link "Open the item" to `/p/<id>/item/<ID>`. With no entity the
section says "This spec has no data yet."

**Changes** (`changes`). The project's revisions as the board recorded them
(C-237), newest first, 20 per page. Each shows "Revision <revision>", its time,
and "<a> added, <c> changed, <r> removed", then the lines "Added: <IDs>",
"Changed: <IDs>" and "Removed: <IDs>", each only when it has IDs. An ID the
published spec still holds links to `/p/<id>/item/<ID>`; any other is plain
text. With no revision the section says "Nothing has been published yet."

**Decisions** (`decisions`). Three buttons "All (<n>)", "Assumed (<n>)" and
"Confirmed (<n>)", counting the decisions each shows; the pressed one has
`aria-pressed="true"` and, unless it is "All", puts `status=assumed` or
`status=confirmed` in the address. Then one entry per decision shown, in
natural order: its ID, the word "Assumed" or "Confirmed" when it has a
`Status`, its title, the paragraphs of its body that start with "Chosen:",
"Because:" and "Would change if:", as written, and a link "Open the decision" to
`/p/<id>/item/<ID>`. With no decision the section says "This spec has no
decisions."

**Glossary** (`glossary`). A search field "Search the glossary", then one entry
per term in natural order with its ID, its title and its body. Typing keeps the
terms whose title or body contains the typed text, ignoring upper and lower
case; when none is kept the section says "No term matches."
