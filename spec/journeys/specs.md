# Journeys: checking and keeping the spec

## J-1  Author checks a spec before anyone builds from it
Status: in
Actor: author

The author writes or edits spec files and runs one command. fig lists every
structural problem: broken links, items nobody needs, lifecycles with missing
cases, decision tables with gaps or overlaps, examples that check nothing, and
items too long to hand to an agent. The author can also ask what will be built
and exactly what an agent would be handed for one item.

## J-35  Owner sees the product the spec describes as pictures
Status: in
Actor: owner

The owner sees the product drawn from its spec: how the journeys reach the
contracts and screens, each journey's flow step by step, the screens, the data
and how it connects, the lifecycles, the decisions and the glossary, and what
changed in each revision. Every picture can be moved and zoomed, also on a
phone, and has a text version.

## J-39  The spec always says what is true now
Status: in
Actor: author

The spec is changed where it says something, not by adding items that override
older ones, so an agent never reads two versions of one fact. The checker
refuses wording that points at what another item used to say. The board keeps
what each revision added, changed and removed, so the history is there without
being in the spec. When an item is removed, whoever publishes from the command
line is told which test files to delete with it, and the console names the
removed items when the owner publishes a draft.
