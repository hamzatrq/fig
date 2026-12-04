# fig console

The owner's console: a React application in TypeScript (D-12). The board serves
its build from `src/fig/board/console/`, which `npm run build` writes and git
ignores. The spec of every page is in `spec/modules/console/`.

## Commands

```bash
npm ci
```

```bash
npm run verify
```

`verify` is what the judge runs on every build (D-13): ESLint with no warning
allowed, the TypeScript compiler in strict mode, Prettier's check, the
component tests and the production build. Run `npm run format` to fix
formatting. `npm run dev` serves the console on Vite's port and sends `/api`
to a board on `http://127.0.0.1:8000`.

## How the code is organised

| Path | Holds |
|---|---|
| `src/api/client.ts` | `boardRequest`, the one function that calls the board, and its errors |
| `src/api/<area>.ts` | typed answers of the board's endpoints and the TanStack Query hooks that read and change them, one file per area (cards, projects, progress, ...) |
| `src/app/` | the application: providers, the query client, the route table |
| `src/components/` | shared components: layout, page header, tabs, charts, canvas, data table, state words, empty and error states |
| `src/pages/<Page>.tsx` | one route component per screen of the spec, named after it |
| `src/lib/` | pure helpers: words for states and kinds, time and number formatting |
| `src/test/` | test setup and the accessibility helper |

## Rules

- Use the libraries of D-12 for what they do. No hand-written charts, diagram
  layout, pan and zoom, table sorting or paging, focus traps or date arithmetic.
  A new dependency needs a decision in the spec first.
- Function components with hooks, typed props, no `any`. Keep components small;
  a page composes shared components and does not reach into another page.
- Every board call goes through a hook in `src/api/`. Pages never call `fetch`.
- Every interactive element has an accessible name; use Radix primitives for
  dialogs, menus, tabs, switches, selects, tooltips and toasts. Charts get the
  text alternative of EN-502. Status changes are announced (I-501).
- Colours only through the design tokens in `src/styles.css`, so light and dark
  both pass the contrast rules.
- Layout is mobile first and never scrolls sideways (I-502).
- Each component or page with logic has a Vitest test next to it
  (`Name.test.tsx`) using Testing Library queries by role and name, and checks
  `a11yViolations` from `src/test/axe.ts`.
- The spec's browser tests in `tests/spec/` are the acceptance tests. This
  folder's tests are for the code's own quality.
