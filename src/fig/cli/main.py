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
    "judge": "fig.judge.cli",
}

USAGE = """usage: fig <command> [options]

  spec lint|packet|targets   check a spec and see what it asks for
  sync                       publish the spec to the board
  claim | submit | ask       take work, hand it in, ask the owner
  show | status              read an item, read project status
  judge                      check handed-in work and record verdicts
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
    module = importlib.import_module(module_name)
    return int(module.main(argv))


def entry() -> None:
    sys.exit(main())
