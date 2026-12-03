# Bootstrap board

fig did not exist while fig v1 was being built, so the board and the judge were
played by hand, following the same rules the spec gives them:

- The spec was written first and reviewed once by readers who had not seen it
  being written. Only findings with a concrete case were accepted.
- For every contract and screen, tests were written first, from the packet
  only, by an agent that never saw the implementation.
- A different agent built each module against those tests and was not allowed
  to edit them. A test believed to be wrong had to be disputed with a concrete
  case; the dispute was decided by the person playing owner.
- "Done" was decided by running the tests, never by an agent's report.
- Attempt budget: 3 per target.

This file is the record. Once fig could run, it was pointed at its own spec and
its own judge re-checked every target; that run is recorded at the end.

## Roles

| Role | Played by |
|---|---|
| Owner, author, judge | the orchestrating session |
| Test authors | separate agent sessions, one per module, given only the spec and the test harness |
| Builders | separate agent sessions, one per module, given the spec and the locked tests |

## Log

### Spec review (one round, two blind readers)

Each reader derived the outcome of every example from the contracts alone and
could report only problems with a concrete case.

| Reader | Examples derived | Matched | Findings accepted |
|---|---|---|---|
| board, console | 68 | 67 | 3: one wrong example (E-298); orderings that depended on timestamps; answering a card after its target moved on |
| specs, client, judge | 64 | 63 | 7: one wrong example (E-120); packet text not reproducible from parsed items; judge exit code on refusal; order of checks in `fig submit`; order of configuration checks; what `--json` prints; how the dispatcher reaches the board |

All ten were fixed in the spec. No second round: the stop rule is one round,
then the spec is frozen and later problems arrive as disputes with a concrete case.

Spec frozen at the commit that adds this entry.

