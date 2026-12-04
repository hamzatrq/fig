# console: examples for the activity page

## E-958  The activity, last first
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` at 10:00 and handed it in at 10:20
When the owner opens `/p/main/activity`
Then the first row of the table shows "Dec 3, 2026, 10:20 UTC", "Handed in", the link `C-1.test`, and the text of the board's `submitted` entry
And the second row shows "Dec 3, 2026, 10:00 UTC", "Claimed" and the link `C-1.test`

## E-959  Activity of one kind
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` and `oz` claimed `C-2.test`
When the owner opens `/p/main/activity` and chooses "Claimed" in "Kind"
Then the page shows "2 entries", every row shows "Claimed", and the address holds `kind=claimed`

## E-960  Activity of one target
Checks: S-510
Uses: G-63

Given `ann` claimed `C-1.test` and `oz` claimed `C-2.test`
When the owner opens `/p/main/activity`, types `C-2.test` into "Target" and presses Enter
Then every row shows the link `C-2.test`, and the address holds `target=C-2.test`

## E-961  Activity page by page
Checks: S-510
Uses: G-63

Given the owner moved `C-1.test` to the front 45 times
When the owner opens `/p/main/activity?kind=fronted`
Then the page shows "45 entries", "Page 1 of 3" and 20 rows, and "Previous page" is disabled
And after "Next page" it shows "Page 2 of 3" and the address holds `page=2`
And after choosing 50 in "Rows per page" it shows "Page 1 of 1" and 45 rows

## E-962  No activity of a kind
Checks: S-510
Uses: G-63

Given the shop spec is published
When the owner opens `/p/main/activity` and chooses "Retro" in "Kind"
Then the page shows "No activity matches." and "0 entries"

## E-1050  A note to the overseer in the activity
Checks: S-510
Uses: G-63

Given the owner sent the note `Stop new work at 23:00.` and `Keep the judge running.` on two lines, at 10:00
When the owner opens `/p/main/activity`
Then the first row shows "Dec 3, 2026, 10:00 UTC", "Note to the overseer", "–" and `The owner sent note 1.`
And under that text the row shows `Stop new work at 23:00.` and `Keep the judge running.` on two lines, and "Not read yet"

## E-1051  A note the overseer has read
Checks: S-510
Uses: G-63

Given the owner sent the note `Pause cafe tonight.` at 10:00 and the overseer marked note 1 read at 10:30
When the owner opens `/p/main/activity`
Then the first row shows "Dec 3, 2026, 10:30 UTC", "Note read" and `The overseer read note 1.`
And the row of the note shows `Pause cafe tonight.` and "Read Dec 3, 2026, 10:30 UTC", and no "Not read yet"

## E-1052  A long note is shown in full
Checks: S-510
Uses: G-63

Given the owner sent a note of 4000 characters that ends with `END OF NOTE`
When the owner opens `/p/main/activity`
Then the row of the note shows all 4000 characters, `END OF NOTE` included, and the page does not scroll sideways at 320 CSS pixels wide

## E-1053  Notes only
Checks: S-510
Uses: G-63

Given the owner sent one note and `ann` claimed `C-1.test`
When the owner opens `/p/main/activity` and chooses "Note to the overseer" in "Kind"
Then the page shows "1 entry", the one row shows "Note to the overseer", and the address holds `kind=note`

## E-1054  The new kinds in the list of kinds
Checks: S-510
Uses: G-63

Given the shop spec is published
When the owner opens `/p/main/activity`
Then the options of "Kind" end with "Notifying failed", "Note to the overseer", "Note read", "Session stop asked", "New token", "Journey moved" and "Reviews started everywhere", in that order

## E-1055  A journey moved and reviews started everywhere
Checks: S-510
Uses: G-63

Given the owner moved `J-2` to `later` at 10:00 and started step-back reviews in every project at 10:10
When the owner opens `/p/main/activity`
Then the first row shows "Dec 3, 2026, 10:10 UTC" and "Reviews started everywhere"
And a row shows "Dec 3, 2026, 10:00 UTC" and "Journey moved"
And no row shows `journey_moved` or `reviews_opened_all`
