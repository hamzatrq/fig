# console: invariants

## I-501  Every page is accessible
Uses: EN-501

Every page of the console is checked in the light and the dark colour scheme
(`prefers-color-scheme`), and in each of these states: as loaded; with every
"Details", "Show as table" and "Show as text" button pressed; with a canvas in
"Full screen"; and with each dialog the page's screen names open. In each:

- axe-core run with the tags `wcag2a`, `wcag2aa`, `wcag21a` and `wcag21aa`
  reports no violation;
- a toggle button shows its state with `aria-pressed`, and a button that shows
  and hides a part with `aria-expanded`;
- there is exactly one `h1` and one `main` landmark;
- the first Tab focuses a link "Skip to content", which moves focus to `main`;
- with the keyboard alone, Tab reaches every control in reading order, Enter
  or Space presses buttons and toggles switches and checkboxes, and Escape
  closes a dialog or a full-screen canvas and gives focus back to the control
  that opened it;
- the control that has focus has a visible outline: its computed `outline-style`
  is not `none` or it has a `box-shadow`;
- every control has an accessible name; a control whose name differs from its
  visible text has a name that starts with that text;
- every target state, card kind and stage a page shows is written in its word,
  not only shown by a colour.

Messages follow one rule. A refusal or an error is shown in a `role="alert"`
region ("shows the alert ..."); a confirmation, such as answered, saved or
started, in a `role="status"` region ("shows the status ..."). That region is
the only place on the page that holds the text. A message about one field's
value is not an alert: it sits next to the field, the field points to it with
`aria-describedby` and has `aria-invalid="true"` ("marks the field ... with
...").

With `prefers-reduced-motion: reduce`, every element has a computed
`animation-name` of `none` or an `animation-duration` of at most 0.01 seconds,
every `transition-duration` is at most 0.01 seconds, and the document's
`scroll-behavior` is `auto`.

## I-502  Every page fits every screen
Uses: EN-501

At viewport widths of 320, 390, 768, 1280 and 1920 CSS pixels, on every page of
the console:

- the page never scrolls sideways: the document's scroll width is not larger
  than the viewport's width; a wide table or canvas scrolls inside its own box;
- scrolled to the end, the last element in `main` ends above the top of the
  fixed bottom tabs;
- the bottom tabs, and every button, link, switch and field, and every checkbox
  together with its label, are at least 44 by 44 CSS pixels, except links
  inside a sentence or a table cell;
- below 820 pixels the side navigation "Board" is not shown and the top bar and
  the bottom tabs are; at 820 pixels and more it is the other way round.
