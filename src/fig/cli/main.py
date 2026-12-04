"""The `fig` command.

Each first word of the command line belongs to one module. That module's
`cli.main(argv)` receives the whole argument list (first word included) and
returns the exit code. Modules are imported only when their command is used,
so the worker-side commands never import the board's web framework.
"""

from __future__ import annotations

import importlib
import sys

COMMANDS = {
    "spec": "fig.specs.cli",
    "board": "fig.board.cli",
    "sync": "fig.client.cli",
    "claim": "fig.client.cli",
    "submit": "fig.client.cli",
    "ask": "fig.client.cli",
    "show": "fig.client.cli",
    "status": "fig.client.cli",
    "init": "fig.client.cli",
    "whoami": "fig.client.cli",
    "skill": "fig.client.cli",
    "inbox": "fig.client.cli",
    "draft": "fig.client.cli",
    "answer": "fig.client.cli",
    "wait": "fig.client.cli",
    "mcp": "fig.client.cli",
    "feedback": "fig.client.cli",
    "retro": "fig.client.cli",
    "report": "fig.client.cli",
    "reports": "fig.client.cli",
    "review": "fig.client.cli",
    "themes": "fig.client.cli",
    "theme": "fig.client.cli",
    "stage": "fig.client.cli",
    "adopt": "fig.client.cli",
    "notes": "fig.client.cli",
    "note": "fig.client.cli",
    "judge": "fig.judge.cli",
    "launch": "fig.launcher.cli",
}

USAGE = """usage: fig <command> [options]

  spec lint|packet|targets   check a spec and see what it asks for
  sync                       publish the spec to the board
  claim | submit | ask       take work, hand it in, ask the owner
  show | status              read an item, read project status
  init | whoami              save the board settings, see what this session holds
  skill install              set a project up for agent sessions
  inbox | draft | answer     the overseer's view of the cards
  wait | mcp                 wait for work or an answer; serve the board as tools
  feedback | retro           say what got in the way; end a session's work
  report | reports           report something; the overseer's list of reports
  review | themes | theme    step-back reviews; feedback about fig
  stage | adopt              move a project's stage; adopt existing code
  notes | note               the owner's notes to the overseer
  judge                      check handed-in work and record verdicts
  launch                     start worker sessions in sandboxes
  board serve                start the board
"""


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        sys.stdout.write(USAGE)
        return 0 if argv else 2
    module_name = COMMANDS.get(argv[0])
    if module_name is None:
        sys.stderr.write(f"fig: unknown command {argv[0]!r}\n{USAGE}")
        return 2
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if argv[0] != "board":
            raise
        sys.stderr.write(f"fig: the board needs the full installation of fig "
                         f"with its web packages ({exc.name} is missing)\n")
        return 2
    return int(module.main(argv))


def entry() -> None:
    sys.exit(main())
