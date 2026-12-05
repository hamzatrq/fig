# launcher: sessions for step-back reviews

## C-603  A session for each step-back review
Serves: J-33
Uses: C-601, C-602, C-221, C-222, C-229, C-232, EN-602

In each round, after it has started worker sessions, the launcher starts review
sessions: for each listed project, in the order listed, and for each review ID
in the project's `reviews`, in the order listed, it starts one session unless a
running session the board lists already has that `review`.

A review session is of the first vendor in the project's `vendors`, so
`anthropic` when the `claude` connection is set and otherwise `openai`. A
project whose `vendors` is empty gets no review session. Review sessions are
started whatever the project's `claimable`, `running` and `limit` are, and
they are not counted in `running` or `limit`, which count worker sessions only.

The launcher starts a review session as it starts a worker's session, with two
differences:

- it asks the board for the session with `"hours": 1` and `"review": <ID>`;
- the vendor's command is given this prompt in place of the worker's, with
  `<ID>` replaced by the review's ID:
  `You are a fig step-back reviewer for this repository. Use the fig skill: run fig review take <ID> and study the packet and the repository. Trace each journey in scope through the code along its flow and propose a fix for every place where the flow breaks. Propose whatever else would get the work done faster. Use fig review propose for each proposal, then fig review finish.`

It prints `started <worker> for <project> review <ID>`. The launcher looks
after a review session and ends it as it does a worker's session.
