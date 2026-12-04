# console: the Product tab

The Product tab draws a project's spec as pictures and lists: how journeys reach
the code, each journey's flow, the screens, the data, the lifecycles, what each
revision changed, the decisions and the glossary.

## S-514  Product: sections, stages and the draft
Serves: J-35, J-23
Uses: EN-501, I-501, I-502, C-215, C-235, C-236

The Product tab draws the project's spec as the board gives it (C-235). It has
eight sections, each at `/p/<id>/product/<section>`; `/p/<id>/product` shows
the first. A navigation landmark "Product" holds their links in this order, the
current one with `aria-current="page"`:

| Link | Section |
|---|---|
| Map | `map` |
| Flows | `flows` |
| Screens | `screens` |
| Data | `data` |
| Lifecycles | `lifecycles` |
| Changes | `changes` |
| Decisions | `decisions` |
| Glossary | `glossary` |

Above the links a list "Stages" shows the stages of the project's way, read
from its `stages` (C-215): Discover, Shape, Detail and Building when its first
stage was `discover`; Adopting and Building when it was `adopting`; Building
alone otherwise. A stage the project has left reads "<stage> · ended <date>";
the current one reads "<stage> · now" and has `aria-current="step"`; a stage
not reached yet shows only its word.

**The draft.** While the project has a draft (C-236), a region "Draft" says
"A draft was saved on <time>: <a> added, <c> changed, <r> removed.", counting
its `added`, `changed` and `removed`, then the draft's note when it has one. The
region holds a switch "Show the draft", a field "Revision" filled with the
draft's `saved_at` written `YYYYMMDD-HHMM` in UTC, and a button "Publish the
draft".

"Publish the draft" publishes the draft under the revision in the field. Then
the page announces "Published <revision>.", the region goes and every section
shows the newly published spec. When the board refuses because of the
project's stage (`NOT_READY_TO_BUILD`) the region says "Move the project to
Detail before publishing."; when the draft has findings (`SPEC_INVALID`) it
says "The draft has problems the overseer must fix first." A refusal changes
nothing.

While "Show the draft" is on, the address carries `draft=1`, the line "You are
looking at the draft. It is not published." is shown, and every section draws
the draft (C-235 with `draft=true`) in place of the published spec. Wherever a
section names an item the draft adds, changes or removes, the item carries the
words "New in the draft", "Changed in the draft" or "Removed in the draft"; in
a diagram these words are in the item's box. Opening an address with `draft=1`
turns the switch on.

A project with a draft and no published spec always shows the draft, and the
region has no switch. A project with neither shows the stages and "Nothing to
draw yet. The overseer's first draft will appear here." in place of the
sections.

## S-515  Product: map and flows
Serves: J-35
Uses: S-514, EN-501, EN-502, I-501, I-502, C-209, C-235

**Map** (`map`). Under the heading "How the journeys reach the code", a diagram
has three columns: every journey with status `in`, every buildable item in
scope, and the modules of those items. A line joins each journey to each item
that serves it, and each item to its module. A journey's box reads its ID,
title and "<v>/<t>": the targets of its items that are verified, of all of
them (C-209). An item's box reads its ID and one of these words, which a legend
explains:

| The item's two targets | Box reads |
|---|---|
| both `verified` | Verified |
| one is `waiting` or `escalated` | Needs you |
| otherwise, one is `claimed`, `submitted` or `verified` | In progress |
| otherwise | Not started |

The text version is a table "Journey", "Item", "Module", "Tests", "Build", one
row per journey and item serving it, journeys then items in natural order,
states in words.

Pressing a journey or item, as a box or in the text version, selects it and
puts `select=<ID>` in the address. A panel above the diagram shows the
selection; with none it says "Choose a journey or an item to see what it
connects to." For a journey: its ID and title, "<v> of <t> targets verified" or
"No item serves it yet.", the serving items' IDs grouped under their module
names (each selects that item), and a link "See its flow" to
`flows?journey=<ID>` when it has a flow. For an item: its ID, module and title,
"Tests: <state>" and "Build: <state>", "Serves" with the journeys' IDs (each
selects that journey), and a link "Open the item" to `/p/<id>/item/<ID>`.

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
line and body as written, then "The overseer writes this table in the journey.
The checker makes sure every contract and screen in it serves the journey."
