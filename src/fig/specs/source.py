"""Reading a spec directory and the settings file from disk."""

from __future__ import annotations

import tomllib
from pathlib import Path


class UsageError(Exception):
    """The spec directory or the settings file cannot be used."""


def read_directory(directory: str | Path) -> dict[str, str]:
    """Every `.md` file under `directory` as {relative path with `/`: text}."""
    root = Path(directory)
    if not root.is_dir():
        raise UsageError(f"spec directory {str(directory)!r} does not exist")
    files = {}
    for path in sorted(root.rglob("*.md")):
        if path.is_file():
            try:
                files[path.relative_to(root).as_posix()] = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as error:
                raise UsageError(f"cannot read {path}: {error}") from error
    if not files:
        raise UsageError(f"spec directory {str(directory)!r} holds no .md file")
    return files


def read_limits(config: str | None) -> dict:
    """The `[limits]` table of `config`, or of ./fig.toml when `config` is None."""
    if config is None:
        path = Path("fig.toml")
        if not path.is_file():
            return {}
    else:
        path = Path(config)
        if not path.is_file():
            raise UsageError(f"settings file {config!r} does not exist")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as error:
        raise UsageError(f"cannot read {path}: {error}") from error
    limits = data.get("limits", {})
    if not isinstance(limits, dict):
        raise UsageError(f"[limits] in {path} must be a table")
    return limits
