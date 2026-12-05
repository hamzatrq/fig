# Journeys: checking and keeping the spec

## J-1  Author checks a spec before anyone builds from it
Status: in
Actor: author
Uses: G-48

The author writes or edits spec files and runs one command. fig lists every
structural problem: broken links, items nobody needs, lifecycles with missing
cases, decision tables with gaps or overlaps, examples that check nothing, and
items too long to hand to an agent. The author can also ask what will be built
and exactly what an agent would be handed for one item.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | author | Writes or edits the spec files | - | 2 |
| 2 | author | Runs `fig spec lint`, which lists every finding | C-101 | 3, 4 |
| 3 | author | Fixes what the findings name and runs the check again | - | 2 |
| 4 | author | Lists what will be built with `fig spec targets` | C-103 | 5 |
| 5 | author | Reads what an agent would be handed for one item with `fig spec packet` | C-102 | - |

## J-35  Owner sees the product the spec describes as pictures
Status: in
Actor: owner
Uses: G-65, EN-502

The owner sees the product drawn from its spec: how the journeys reach the
contracts and screens, each journey's flow step by step, the screens, the data
and how it connects, the lifecycles, the decisions and the glossary, and what
changed in each revision. Every picture can be moved and zoomed, also on a
phone, and has a text version.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | owner | Opens the project's Product tab | S-514 | 2 |
| 2 | board | Gives the spec as items | C-235 | 3 |
| 3 | owner | Sees how the journeys reach the contracts and screens, and moves and zooms the map | S-515 | 4 |
| 4 | owner | Follows one journey's flow step by step, then the screens and the lifecycles | S-516 | 5 |
| 5 | owner | Looks at the data, the decisions and the glossary | S-517 | 6 |
| 6 | owner | Reads what changed in each revision | C-237 | 7 |
| 7 | owner | Opens a picture on a phone and reads it as text | S-515 | - |

## J-39  The spec always says what is true now
Status: in
Actor: author
Uses: R-108, EN-223

The spec is changed where it says something, not by adding items that override
older ones, so an agent never reads two versions of one fact. The checker
refuses wording that points at what another item used to say. The board keeps
what each revision added, changed and removed, so the history is there without
being in the spec. When an item is removed, whoever publishes from the command
line is told which test files to delete with it, and the console names the
removed items when the owner publishes a draft.

| Step | Actor | Does | Item | Next |
|---|---|---|---|---|
| 1 | author | Changes the item that says the thing, and deletes items that no longer hold | - | 2 |
| 2 | author | Checks the spec; wording that points at what another item used to say is refused | C-101 | 3, 4 |
| 3 | author | Publishes from the command line and is told which test files to delete | C-301 | 5 |
| 4 | owner | Publishes the overseer's draft in the console and sees the removed items named | S-514 | 5 |
| 5 | board | Records what the revision added, changed and removed | C-201 | 6 |
| 6 | owner | Reads what each revision changed | S-517 | - |
