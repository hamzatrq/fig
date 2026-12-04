# console: screens for projects and connections

## S-503  Projects view
Serves: J-26, J-28, J-21
Uses: EN-501, C-215, C-216, C-222, C-209

Lists every project in order of creation. Each shows its name and ID; a field
"Repository" holding its `repo` and a field "Branch" holding its `branch`, with
a button "Save" that saves both; a switch "Overseer may answer for me" showing
`delegate` and a switch "Start workers automatically" showing `launch`, each
saved when pressed; the line "Workers running: <worker names>" when it has
running sessions; and the buttons "New author token", "New worker token" and
"New overseer token".

Under the list, a form "New project" with the fields "Project ID", "Name",
"Repository" and "Branch" and a button "Create". When the board refuses it
because the ID is taken the view says "That project ID is taken."; for any other
refusal it says "Check the fields."

When the board made tokens, by "Create" or by a "New … token" button, the view
shows each one with its label, "Author token", "Worker token" or "Overseer
token", and the line "Shown once. Copy it now." The tokens stay shown until the
owner presses "Done", and are never shown again.

## S-504  Connections view
Serves: J-21
Uses: EN-501, C-220

Shows three rows, "Claude", "Codex" and "GitHub", for the connections `claude`,
`codex` and `github`. Each row says "Connected, updated <date>" or
"Not connected", has a hidden-text field and a button "Save" that saves what was
typed, and, when connected, a button "Remove". A value is never shown.

Each row has one line of help:

| Row | Help |
|---|---|
| Claude | Run `claude setup-token` on your computer and paste the token. |
| Codex | Run `codex login --device-auth`, then paste the contents of `~/.codex/auth.json`. |
| GitHub | Paste a token that can read and push your projects' repositories. |
