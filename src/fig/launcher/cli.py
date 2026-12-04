"""`fig launch`: run the launcher loop (C-601, EN-601)."""

from __future__ import annotations

import argparse
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from fig.client.api import BoardError, Unreachable
from fig.launcher.sandbox import DEFAULT_API, SandboxClient, SandboxUnavailable
from fig.launcher.session import LauncherBoard, check_sessions, fetch_connections, start_session


@dataclass(frozen=True)
class LauncherConfig:
    board_url: str
    token: str
    railway_token: str
    railway_environment_id: str
    railway_api: str
    max_sessions: int
    session_hours: int


class ConfigProblem(Exception):
    """A required launcher environment variable is missing or invalid."""


def _parse_positive_int(name: str, raw: str, *, maximum: int | None = None) -> int:
    if not raw.isdigit():
        raise ConfigProblem(f"{name} is not valid")
    value = int(raw)
    if value < 1 or (maximum is not None and value > maximum):
        raise ConfigProblem(f"{name} is not valid")
    return value


def load_config() -> LauncherConfig:
    """Read and validate EN-601 environment variables before contacting the board."""
    required = ("FIG_BOARD_URL", "FIG_TOKEN", "RAILWAY_TOKEN", "RAILWAY_ENVIRONMENT_ID")
    values: dict[str, str] = {}
    for name in required:
        val = os.environ.get(name, "").strip()
        if not val:
            raise ConfigProblem(f"{name} is not set")
        values[name] = val

    railway_api = os.environ.get("FIG_RAILWAY_API", "").strip() or DEFAULT_API

    raw_max = os.environ.get("FIG_MAX_SESSIONS", "").strip()
    max_sessions = _parse_positive_int("FIG_MAX_SESSIONS", raw_max) if raw_max else 1

    raw_hours = os.environ.get("FIG_SESSION_HOURS", "").strip()
    session_hours = _parse_positive_int("FIG_SESSION_HOURS", raw_hours, maximum=12) if raw_hours else 3

    return LauncherConfig(
        board_url=values["FIG_BOARD_URL"],
        token=values["FIG_TOKEN"],
        railway_token=values["RAILWAY_TOKEN"],
        railway_environment_id=values["RAILWAY_ENVIRONMENT_ID"],
        railway_api=railway_api,
        max_sessions=max_sessions,
        session_hours=session_hours,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fig launch")
    parser.add_argument("--workdir", required=True, metavar="DIR")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=float, default=30.0, metavar="SECONDS")
    return parser


def _fail(message: str, code: int) -> int:
    sys.stderr.write(f"error: {message}\n")
    sys.stderr.flush()
    return code


def _run_round(board: LauncherBoard, railway: SandboxClient, config: LauncherConfig, workdir: Path) -> None:
    extra_secrets = [config.token, config.railway_token]
    conns = fetch_connections(board)

    for line in check_sessions(board, railway, workdir, conns, extra_secrets):
        print(line, flush=True)

    plan = board.get("/api/launch")
    for entry in plan.get("projects", []):
        project = entry["project"]
        repo = entry["repo"]
        branch = entry["branch"]
        for vendor_info in entry.get("vendors", []):
            if vendor_info["claimable"] > 0 and vendor_info["running"] < config.max_sessions:
                worker = start_session(
                    board,
                    railway,
                    workdir,
                    project,
                    repo,
                    branch,
                    vendor_info["vendor"],
                    config.session_hours,
                    conns,
                    extra_secrets,
                )
                if worker is not None:
                    print(f"started {worker} for {project}", flush=True)


def main(argv: list[str]) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv[1:])
        if args.interval < 0:
            parser.error("--interval must not be negative")
    except SystemExit as stop:
        return int(stop.code or 0)

    try:
        config = load_config()
    except ConfigProblem as error:
        return _fail(f"CONFIG: {error}", 2)

    board = LauncherBoard(config.board_url, config.token)
    railway = SandboxClient(config.railway_token, config.railway_environment_id, config.railway_api)
    workdir = Path(args.workdir)

    while True:
        try:
            _run_round(board, railway, config, workdir)
        except Unreachable as error:
            if args.once:
                return _fail(f"UNREACHABLE: {error.address}", 2)
            sys.stderr.write("board unreachable, retrying\n")
            sys.stderr.flush()
        except SandboxUnavailable as error:
            if args.once:
                return _fail(f"SANDBOX: {error}", 2)
            sys.stderr.write("sandbox unavailable, retrying\n")
            sys.stderr.flush()
        except BoardError as error:
            return _fail(f"{error.code}: {error.message}", 1)

        if args.once:
            return 0
        time.sleep(args.interval)
