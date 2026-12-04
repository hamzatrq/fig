"""The checks of R-401 and R-402: settings, test files, commands and reports."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from fig.judge.checkout import fingerprint

OUTPUT_LIMIT = 4000

DEFAULTS = {
    "test_dir": "tests/spec",
    "collect_cmd": "python -m pytest --collect-only -q {files}",
    "test_cmd": "python -m pytest -q {files}",
    "checks": [],
    "timeout_seconds": 900,
    "setup": [],
}


@dataclass
class Verdict:
    code: str  # "PASS" or a fail code
    report: str
    locks: dict[str, str] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return self.code == "PASS"


class BadSettings(Exception):
    """`fig.toml` cannot be read as settings; the message says what is wrong."""


def is_text(value: object) -> bool:
    return isinstance(value, str)


def is_text_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def is_positive_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


SETTING_TYPES = {
    "test_dir": ("a string", is_text),
    "collect_cmd": ("a string", is_text),
    "test_cmd": ("a string", is_text),
    "checks": ("a list of strings", is_text_list),
    "timeout_seconds": ("a positive integer", is_positive_integer),
    "setup": ("a list of strings", is_text_list),
}


def read_settings(root: Path) -> dict:
    """The `[judge]` settings of `fig.toml` at the top of the checkout."""
    settings = dict(DEFAULTS)
    path = root / "fig.toml"
    if not path.is_file():
        return settings
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8")).get("judge", {})
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise BadSettings(f"fig.toml is not valid TOML: {exc}") from None
    if not isinstance(table, dict):
        raise BadSettings("[judge] in fig.toml is not a table")
    for name, value in table.items():
        if name in SETTING_TYPES:
            description, valid = SETTING_TYPES[name]
            if not valid(value):
                raise BadSettings(f"{name} in fig.toml must be {description}")
            settings[name] = value
    return settings


def test_files(root: Path, test_dir: str, item: str) -> list[str]:
    """Paths of the item's test files relative to the checkout, in ascending order."""
    slug = item.lower().replace("-", "_")
    directory = root / test_dir
    if not directory.is_dir():
        return []
    names = [
        p.name for p in directory.iterdir()
        if p.is_file() and (p.stem == f"test_{slug}" or p.stem.startswith(f"test_{slug}_"))
    ]
    return [(PurePosixPath(test_dir) / name).as_posix() for name in sorted(names)]


def _command_env() -> dict[str, str]:
    """The project's commands never see the repository read token (C-404)."""
    return {k: v for k, v in os.environ.items() if k != "FIG_GIT_TOKEN"}


def run_command(command: str, root: Path, timeout: float) -> tuple[bool, str]:
    """Run a shell command in the checkout; return (succeeded, report text)."""
    try:
        done = subprocess.run(
            command, shell=True, cwd=root, timeout=timeout,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=_command_env(),
        )
        ok, output = done.returncode == 0, done.stdout
    except subprocess.TimeoutExpired as exc:
        ok, output = False, (exc.stdout or b"") + f"\ntimed out after {timeout} seconds\n".encode()
    text = output.decode(errors="replace")[-OUTPUT_LIMIT:]
    return ok, f"$ {command}\n{text}"


def with_files(template: str, paths: list[str]) -> str:
    return template.replace("{files}", " ".join(shlex.quote(p) for p in paths))


def failure(code: str, detail: str) -> Verdict:
    return Verdict(code, f"{code}\n{detail}")


def judge_test(root: Path, repo: Path, entry: dict, run_cmd=None) -> Verdict:
    """R-401: checks for a test target."""
    try:
        settings = read_settings(root)
    except BadSettings as exc:
        return failure("BAD_SETTINGS", str(exc))
    files = test_files(root, settings["test_dir"], entry["item"])
    if not files:
        return failure("NO_TESTS", f"no test files for {entry['item']} in {settings['test_dir']}")
    texts = [(root / f).read_text(encoding="utf-8", errors="replace") for f in files]
    missing = [
        example for example in entry["examples"]
        if not any(re.search(re.escape(example) + r"(?!\d)", text) for text in texts)
    ]
    if missing:
        return failure("UNTRACED_EXAMPLE", "\n".join(missing))
    runner = run_cmd or (lambda cmd, cwd, timeout, _setup: run_command(cmd, cwd, timeout))
    ok, output = runner(with_files(settings["collect_cmd"], files), root, settings["timeout_seconds"], settings["setup"])
    if not ok:
        return failure("COLLECT_FAILED", output)
    locks = {f: fingerprint(repo, entry["commit"], f) for f in files}
    return Verdict("PASS", "PASS", locks)


def judge_build(root: Path, repo: Path, entry: dict, run_cmd=None) -> Verdict:
    """R-402: checks for a build target."""
    try:
        settings = read_settings(root)
    except BadSettings as exc:
        return failure("BAD_SETTINGS", str(exc))
    timeout = settings["timeout_seconds"]
    setup = settings["setup"]
    locked, regression = entry["locked"], entry["regression"]
    broken = [
        path for path, expected in {**locked, **regression}.items()
        if fingerprint(repo, entry["commit"], path) != expected
    ]
    if broken:
        return failure("LOCK_BROKEN", "\n".join(broken))
    runner = run_cmd or (lambda cmd, cwd, t, _setup: run_command(cmd, cwd, t))
    for command in settings["checks"]:
        ok, output = runner(command, root, timeout, setup)
        if not ok:
            return failure("CHECK_FAILED", output)
    for code, paths in (("TESTS_FAILED", list(locked)), ("REGRESSION_FAILED", list(regression))):
        if paths:
            ok, output = runner(with_files(settings["test_cmd"], paths), root, timeout, setup)
            if not ok:
                return failure(code, output)
    return Verdict("PASS", "PASS")
