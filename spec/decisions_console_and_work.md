# Decisions: the console and how work flows

## D-12  The console is a React application built from established libraries
Status: confirmed
Uses: D-1

Chosen: the console is written in TypeScript with React and lives in `console/`
at the root of the repository. Vite builds it into `src/fig/board/console/`,
which is not committed; the board serves what is there, and the board's image
builds it. It uses:

| Need | Library |
|---|---|
| Pages and addresses | React Router, with real paths such as `/p/main/work` |
| Reading and changing board data, polling | TanStack Query |
| Tables with sorting, filters and pages | TanStack Table |
| Accessible dialogs, tabs, menus, switches, selects, tooltips, toasts | Radix UI primitives |
| Styling, light and dark | Tailwind CSS with design tokens as CSS variables |
| Forms and their validation | React Hook Form with Zod |
| Charts | Apache ECharts through `echarts-for-react`, SVG renderer |
| Diagrams | Mermaid, from text the console generates out of the spec's tables |
| Moving and zooming pictures | `react-zoom-pan-pinch` |
| Icons | `lucide-react` |
| Dates and durations | `date-fns` |

Nothing these libraries do is written by hand: no hand-drawn chart, diagram
layout, pan and zoom, table sorting or paging, focus trap or date arithmetic.
Components are small, typed function components with hooks; each page is a
route component built from shared components; board requests go through one
typed client module. A library not in this table needs a new decision.

Options considered: one hand-written page; React; Vue; Svelte.

Because: the owner asked for React and its libraries. They are the ones coding
agents know best, and they get accessibility, touch input and edge cases right
where hand-written code usually does not.

Would change if: the built console grows past 1.5 MB compressed, or a library in
the table stops being maintained.

## D-13  The judge checks the console's code quality and accessibility
Status: confirmed
Uses: D-12

Chosen: the project checks in fig's `fig.toml` install the console's pinned
packages and run `npm run verify` in `console/`, which runs, in order: ESLint
with the strict TypeScript, React hooks and `jsx-a11y` rules and no warning
allowed; the TypeScript compiler in strict mode; Prettier's check; the
component tests with Vitest and Testing Library; and the production build. The
browser tests of every screen run axe-core with the WCAG 2.1 A and AA rules.

Because: quality nobody checks drifts. As checks, lint, types, tests and
accessibility are part of what "verified" means for every build.

Would change if: these checks take a large share of the judge's time. Then they
should run only for commits that touch `console/`.

## D-14  Agents use the board through MCP tools and wait with a command
Status: assumed
Uses: D-6

Chosen: `fig mcp` is a Model Context Protocol server over standard input and
output, written with the standard library, offering the client's actions as
tools with typed inputs and outputs. Waiting that may take long stays a command,
`fig wait`, which an agent runs in the background. The other commands stay as
they are.

Options considered: commands only; MCP only; MCP for actions and a command for
waiting.

Because: agents call typed tools more reliably than they read command output,
and Claude Code, Codex and Antigravity all start MCP servers over standard input
and output. A tool call that blocks for an hour is cut off by agents, while all
three can run a command in the background and are told when it ends.

Would change if: the vendors' agents reliably pass messages from an MCP server
to the model while it waits.

## D-15  The spec is changed in place and the board keeps its history
Status: confirmed

Chosen: a change is made in the item that says the thing, and an item that no
longer holds is deleted. No item amends or overrides another. The board keeps
what every published revision added, changed and removed; git keeps the texts.

Options considered: change items in place; add items that amend older ones.

Because: amending items make agents read two versions of one fact, and packets
grow with every change.

Would change if: the targets of an old revision ever have to be built again.

## D-16  Code that already exists is specced in full before it changes
Status: confirmed

Chosen: a project that comes with code starts in adoption. Workers write tests
from the spec of the code as it is; the judge checks each build target against
the code as it is, and no build target is handed to a worker until adoption
ends.

Options considered: spec only what each change touches; spec everything first.

Because: with only parts specced, changes let the product drift away from what
the owner wants, and nothing shows it.

Would change if: a codebase is too large to spec in a few weeks. Then one area
at a time is adopted, with changes to the others frozen.

## D-17  Everything that should change enters as a report and leaves as a spec change
Status: confirmed
Uses: D-15

Chosen: bugs, missing features, problems between parts, debts in the code, setup
problems and problems with fig are all reports. The overseer turns each into
the change to the spec its kind calls for, and the board does the rest as for
any published change.

Because: with one way in, the spec stays the source of the product, and every
change gets tests and a verdict.

## D-18  The board computes figures; agents do the judgement
Status: confirmed

Chosen: the board computes counts, times, chains and rankings exactly and does
no work on language. Grouping feedback into themes, writing proposals and
turning reports into spec changes is done by agent sessions.

Because: the board stays predictable and testable, and the work that needs
judgement goes to the agents that have it.

## D-19  Notifications go to ntfy or to a Slack webhook
Status: assumed
Uses: D-11

Chosen: the owner gives an ntfy topic address, a Slack incoming webhook
address, or both. The board posts to them over HTTPS and keeps the addresses as
it keeps connections: never shown again.

Options considered: email; browser push; ntfy; Slack.

Because: each needs one address and nothing else, both reach a phone, and fig
needs no app or mail server of its own.

Would change if: the owner wants email.

