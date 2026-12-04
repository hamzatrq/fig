# console: invariants

## I-501  Every page is accessible
Uses: EN-501

On every page of the console, in the light and the dark colour scheme
(`prefers-color-scheme`), and with any dialog or panel the page offers open:

- axe-core run with the tags `wcag2a`, `wcag2aa`, `wcag21a` and `wcag21aa`
  reports no violation;
- there is exactly one `h1` and one `main` landmark;
- the first element that takes focus is a link "Skip to content", which moves
  focus to the `main` landmark;
- everything a mouse or a finger can do can be done with the keyboard alone:
  Tab reaches every control in reading order, Enter or Space presses buttons,
  Escape closes a dialog or a full-screen canvas and gives focus back to the
  control that opened it;
- the control that has focus shows a visible outline;
- every control has an accessible name, and the words a test or a person looks
  for are those names;
- what the page tells after an action (answered, saved, started, refused,
  cannot reach the board) is put in a live region (`role="status"`, or
  `role="alert"` for refusals) as well as on the page;
- with `prefers-reduced-motion: reduce` nothing moves by itself: no animated
  transition, blinking or smooth scrolling;
- no state is shown by colour alone: every state, kind and series also has its
  word, as the words of the console give them.

## I-502  Every page fits every screen
Uses: EN-501

At viewport widths of 320, 390, 768, 1280 and 1920 CSS pixels, on every page of
the console:

- the page never scrolls sideways: the document's scroll width is not larger
  than the viewport's width; a wide table or canvas scrolls inside its own box;
- no text or control is cut off or hidden under another, and the fixed bottom
  tabs never cover the last content of the page;
- the bottom tabs, and every button, link, switch and field a finger presses,
  are at least 44 by 44 CSS pixels; links inside running text are exempt;
- below 820 pixels the side navigation "Board" is not shown and the top bar and
  the bottom tabs are; at 820 pixels and more it is the other way round.
