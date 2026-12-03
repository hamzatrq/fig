"""`fig judge`: check handed-in commits and record verdicts on the board (C-401)."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from fig.judge import board_api, checkout, gates


def parse_args(argv: list[str]) -> argparse.Namespace | None:
    parser = argparse.ArgumentParser(prog="fig judge")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--source")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=float, default=10)
    try:
        return parser.parse_args(argv)
    except SystemExit:
        return None


def judge_entry(repo: Path, entry: dict) -> gates.Verdict:
    """Check one queue entry's commit in a temporary checkout."""
    if not checkout.ensure_commit(repo, entry["commit"]):
        return gates.failure("COMMIT_NOT_FOUND", f"commit {entry['commit']} is not in the repository")
    judge = gates.judge_test if entry["kind"] == "test" else gates.judge_build
    try:
        with checkout.checkout(repo, entry["commit"]) as root:
            return judge(root, repo, entry)
    except Exception as exc:  # one entry must never take the judge down
        return gates.failure("JUDGE_ERROR", f"{type(exc).__name__}: {exc}")


def handle_queue(url: str, token: str, repo: Path) -> None:
    queue = board_api.request(url, token, "GET", "/api/judge/queue")["queue"]
    for entry in queue:
        verdict = judge_entry(repo, entry)
        try:
            board_api.request(url, token, "POST", "/api/verdicts", {
                "submission": entry["submission"],
                "result": "pass" if verdict.passed else "fail",
                "report": verdict.report,
                "locks": verdict.locks,
            })
        except board_api.BoardRefused as refusal:
            if refusal.status in (404, 409):  # the board no longer wants this verdict (C-405)
                continue
            raise
        print(f"{entry['target']} {'PASS' if verdict.passed else 'FAIL ' + verdict.code}", flush=True)


def main(argv: list[str]) -> int:
    args = parse_args(argv[1:])
    if args is None:
        return 2
    for variable in ("FIG_BOARD_URL", "FIG_TOKEN"):
        if not os.environ.get(variable):
            sys.stderr.write(f"error: CONFIG: {variable} is not set\n")
            return 2
    repo = Path(args.repo)
    if args.source is not None and not checkout.is_repository(repo) and (
            not repo.exists() or checkout.is_empty_directory(repo)):
        if not checkout.clone(args.source, repo):
            sys.stderr.write(f"error: CLONE: {args.source}\n")
            return 2
    if not checkout.is_repository(repo):
        sys.stderr.write(f"error: {args.repo} is not a git repository\n")
        return 2
    url, token = os.environ["FIG_BOARD_URL"], os.environ["FIG_TOKEN"]
    while True:
        try:
            handle_queue(url, token, repo)
        except board_api.BoardRefused as refusal:
            sys.stderr.write(f"error: {refusal}\n")
            return 1
        except board_api.BoardUnreachable as unreachable:
            if args.once:
                sys.stderr.write(f"error: UNREACHABLE: {unreachable}\n")
                return 2
            sys.stderr.write("board unreachable, retrying\n")
            sys.stderr.flush()
        if args.once:
            return 0
        time.sleep(args.interval)
