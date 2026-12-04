"""`fig init` and `fig skill install`: saving the settings and setting a project up."""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import zipfile
from pathlib import Path

from fig.client.api import Board, settings_path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
PYZ_PACKAGES = ["", "cli", "specs", "client", "judge", "launcher"]
PYZ_SKILL_TEXT = "client/skill/SKILL.md"
MAIN_PY = "from fig.cli.main import entry\n\nentry()\n"
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
SKILL_FOLDERS = [".agents/skills/fig", ".claude/skills/fig"]
SETTINGS_FILE = ".claude/settings.json"
HOOK_COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/skills/fig/scripts/fig.pyz" whoami --hook'
HOOK_MATCHER = "startup|resume|compact"


class BadSettingsFile(Exception):
    """`.claude/settings.json` cannot be merged into."""


def init(_board: None, args: argparse.Namespace) -> int:
    """C-307: check the address and token, then replace the settings file."""
    Board(args.url, args.token).get("/api/status")
    values = {"FIG_BOARD_URL": args.url, "FIG_TOKEN": args.token,
              "FIG_WORKER": args.worker, "FIG_VENDOR": args.vendor}
    text = "".join(f"{name}={value}\n" for name, value in values.items() if value)
    path = settings_path()
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.chmod(path, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"saved {path}")
    return 0


def build_pyz() -> bytes:
    """The bytes of `fig.pyz`: every fig command except `fig board`, the same on every build."""
    names = {"__main__.py": MAIN_PY.encode("utf-8")}
    for package in PYZ_PACKAGES:
        folder = PACKAGE_ROOT / package
        for path in folder.glob("*.py"):
            names[f"fig/{path.relative_to(PACKAGE_ROOT).as_posix()}"] = path.read_bytes()
    names[f"fig/{PYZ_SKILL_TEXT}"] = (PACKAGE_ROOT / PYZ_SKILL_TEXT).read_bytes()
    buffer = io.BytesIO()
    buffer.write(b"#!/usr/bin/env python3\n")
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in sorted(names):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, names[name])
    return buffer.getvalue()


def _merged_settings(path: Path) -> str | None:
    """The new text of `.claude/settings.json`, or None when it needs no change."""
    settings: object = {}
    if path.exists():
        try:
            settings = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as error:
            raise BadSettingsFile(f"{SETTINGS_FILE} is not valid JSON: {error}") from error
    hooks = settings.get("hooks", {}) if isinstance(settings, dict) else None
    entries = hooks.get("SessionStart", []) if isinstance(hooks, dict) else None
    if not isinstance(entries, list):
        raise BadSettingsFile(f"{SETTINGS_FILE} does not hold a JSON object with a usable hooks.SessionStart")
    for entry in entries:
        if isinstance(entry, dict) and any(isinstance(h, dict) and h.get("command") == HOOK_COMMAND
                                           for h in entry.get("hooks", [])):
            return None
    entries.append({"matcher": HOOK_MATCHER, "hooks": [{"type": "command", "command": HOOK_COMMAND}]})
    settings.setdefault("hooks", hooks)["SessionStart"] = entries
    return json.dumps(settings, indent=2, ensure_ascii=False) + "\n"


def _write(root: Path, relative: str, content: bytes, executable: bool = False) -> None:
    path = root / relative
    if path.exists() and path.read_bytes() == content:
        print(f"unchanged {relative}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    if executable:
        path.chmod(0o755)
    print(f"wrote {relative}")


def skill_install(_board: None, args: argparse.Namespace) -> int:
    """C-309: write the skill bundle twice and add the session start hook."""
    root = Path(args.dir)
    try:
        merged = _merged_settings(root / SETTINGS_FILE)
    except BadSettingsFile as error:
        sys.stderr.write(f"error: {error}\n")
        return 2
    skill_text = (PACKAGE_ROOT / PYZ_SKILL_TEXT).read_bytes()
    pyz = build_pyz()
    for folder in SKILL_FOLDERS:
        _write(root, f"{folder}/SKILL.md", skill_text)
        _write(root, f"{folder}/scripts/fig.pyz", pyz, executable=True)
    if merged is None:
        print(f"unchanged {SETTINGS_FILE}")
    else:
        _write(root, SETTINGS_FILE, merged.encode("utf-8"))
    return 0
