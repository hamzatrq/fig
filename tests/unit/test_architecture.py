"""Decision D-6: the worker-side and judge-side code uses only the standard library."""

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "fig"
LIGHT = ("specs", "client", "judge", "cli", "launcher")


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
    return names


def test_light_packages_import_only_the_standard_library():
    allowed_fig = {"fig"} | {f"fig.{name}" for name in LIGHT}
    problems = []
    for package in LIGHT:
        for path in sorted((SRC / package).rglob("*.py")):
            for name in sorted(_imports(path)):
                top = name.split(".")[0]
                if top == "fig":
                    if not any(name == a or name.startswith(a + ".") for a in allowed_fig - {"fig"}) and name != "fig":
                        problems.append(f"{path.relative_to(SRC)} imports {name}")
                elif top not in sys.stdlib_module_names:
                    problems.append(f"{path.relative_to(SRC)} imports {name}")
    assert not problems, "\n".join(problems)


def test_dispatcher_names_every_command():
    from fig.cli.main import COMMANDS

    assert set(COMMANDS) == {"spec", "board", "sync", "claim", "submit", "ask", "show", "status",
                             "init", "whoami", "skill", "judge",
                             "inbox", "draft", "answer", "launch",
                             "wait", "mcp", "feedback", "retro", "report", "reports",
                             "review", "themes", "theme", "stage", "adopt", "notes", "note"}
