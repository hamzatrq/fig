# console: data

## EN-501  Console wording and connection
Uses: EN-201, EN-202, C-212

The console is one page, served by the board. Its title is `fig`.

Until it has a token that works, the page shows only a field labelled
"Board token" and a button "Connect". After "Connect" the page keeps the token
in the browser, so a reload does not ask again. If the board does not accept the
token the page says "That token was not accepted." and keeps asking.

Once connected the page has two views, reached by two links at the top:
"Coverage" and "Inbox". When cards are open the second link reads "Inbox (N)",
with N the number of open cards. The page opens on "Coverage". A link
"Disconnect" forgets the token.

The page reads the board again at least every 10 seconds without being reloaded.
When the board cannot be reached it says "Cannot reach the board. Trying again."
and shows nothing else that is new.

Target states are always shown with these words:

| State | Shown as |
|---|---|
| `blocked` | waiting on other items |
| `ready` | ready |
| `claimed` | in progress |
| `submitted` | being checked |
| `waiting` | waiting for your answer |
| `verified` | verified |
| `escalated` | needs you |

Card kinds are shown with these words:

| Kind | Shown as |
|---|---|
| `question` | Question |
| `assumption` | Assumption |
| `escalation` | Stuck |
