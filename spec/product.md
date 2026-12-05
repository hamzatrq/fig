# fig

fig is a build system for specs.

The spec is the source. Coding agents are the compiler. fig keeps track of every
buildable item in the spec and of two pieces of work for each: its tests and its
build. Nothing counts as done because an agent says so. An item is done when a
program (the judge) ran its locked tests and they passed.

How to read this spec:

- `journeys/` is the scope. If a journey is `in`, fig v1 does it. If it is
  `later`, it is deliberately not built yet. Every other item serves a journey.
- `glossary.md` explains every word that has a special meaning here.
- `decisions.md` records choices about tools and structure, with the reason and
  what would change the choice.
- `modules/<name>/` holds the detail for one part of fig: its data, lifecycles,
  rules, contracts, screens, invariants and examples.

Every item has an ID. Items point at each other by ID. A fact is written in one
item only; other items link to it.
