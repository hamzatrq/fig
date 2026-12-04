"""`fig judge`: check handed-in commits and record verdicts on the board (C-401)."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from fig.judge import board_api, checkout, gates
from fig.judge.sandbox import (
    DEFAULT_API,
    DEFAULT_SANDBOX_DIR,
    EntrySandbox,
    SandboxClient,
    SandboxCreateFailed,
    SandboxUnavailable,
)


def parse_args(argv: list[str]) -> argparse.Namespace | None:
    parser = argparse.ArgumentParser(prog="fig judge")
    parser.add_argument("--repo")
    parser.add_argument("--source")
    parser.add_argument("--workdir")
    parser.add_argument("--sandbox", action="store_true")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--interval", type=float, default=10)
    try:
        args = parser.parse_args(argv)
        if args.workdir and (args.repo or args.source):
            parser.error("--workdir cannot be used with --repo or --source")
        if not args.workdir and not args.repo:
            parser.error("either --repo or --workdir is required")
        return args
    except SystemExit:
        return None


def judge_entry(repo: Path, entry: dict, sandbox_client: SandboxClient | None = None,
                sandbox_dir: str = DEFAULT_SANDBOX_DIR) -> gates.Verdict:
    """Check one queue entry's commit in a temporary checkout (and sandbox when configured)."""
    if not checkout.ensure_commit(repo, entry["commit"]):
        return gates.failure("COMMIT_NOT_FOUND", f"commit {entry['commit']} is not in the repository")
    judge = gates.judge_test if entry["kind"] == "test" else gates.judge_build
    entry_sandbox = (
        EntrySandbox(sandbox_client, repo, entry["commit"], sandbox_dir)
        if sandbox_client is not None else None
    )
    run_cmd = entry_sandbox.run_command if entry_sandbox is not None else None
    try:
        with checkout.checkout(repo, entry["commit"]) as root:
            return judge(root, repo, entry, run_cmd=run_cmd)
    except SandboxCreateFailed as exc:
        return gates.failure("SETUP_FAILED", exc.reason)
    except SandboxUnavailable:
        raise
    except Exception as exc:  # one entry must never take the judge down
        return gates.failure("JUDGE_ERROR", f"{type(exc).__name__}: {exc}")
    finally:
        if entry_sandbox is not None:
            entry_sandbox.destroy()


def _first_project(url: str, token: str) -> str | None:
    try:
        projects = board_api.request(url, token, "GET", "/api/projects").get("projects") or []
    except board_api.BoardRefused as refusal:
        if refusal.status == 404:
            return None
        raise
    return projects[0]["id"] if projects else None


def _submit_verdict(url: str, token: str, entry: dict, verdict: gates.Verdict) -> None:
    try:
        board_api.request(url, token, "POST", "/api/verdicts", {
            "submission": entry["submission"],
            "result": "pass" if verdict.passed else "fail",
            "report": verdict.report,
            "locks": verdict.locks,
        })
    except board_api.BoardRefused as refusal:
        if refusal.status in (404, 409):  # the board no longer wants this verdict (C-405)
            return
        raise
    print(f"{entry['target']} {'PASS' if verdict.passed else 'FAIL ' + verdict.code}", flush=True)


def handle_queue(url: str, token: str, repo: Path | None, workdir: Path | None = None,
                 sandbox_client: SandboxClient | None = None,
                 sandbox_dir: str = DEFAULT_SANDBOX_DIR) -> None:
    queue = board_api.request(url, token, "GET", "/api/judge/queue")["queue"]
    if not queue:
        return
    first_project = _first_project(url, token) if repo is not None else None
    for entry in queue:
        if repo is not None:
            if first_project is not None and entry.get("project") not in (None, first_project):
                continue
            verdict = judge_entry(repo, entry, sandbox_client, sandbox_dir)
            _submit_verdict(url, token, entry, verdict)
            continue

        assert workdir is not None
        repo_url = entry.get("repo")
        if not repo_url:
            verdict = gates.failure("NO_REPO", f"project {entry.get('project')} has no repository")
            _submit_verdict(url, token, entry, verdict)
            continue
        workdir.mkdir(parents=True, exist_ok=True)
        project_repo = workdir / str(entry["project"])
        if not checkout.is_repository(project_repo):
            if not checkout.clone(repo_url, project_repo):
                sys.stderr.write(f"clone failed: {repo_url}, retrying\n")
                sys.stderr.flush()
                continue
        verdict = judge_entry(project_repo, entry, sandbox_client, sandbox_dir)
        _submit_verdict(url, token, entry, verdict)


def main(argv: list[str]) -> int:
    args = parse_args(argv[1:])
    if args is None:
        return 2
    for variable in ("FIG_BOARD_URL", "FIG_TOKEN"):
        if not os.environ.get(variable):
            sys.stderr.write(f"error: CONFIG: {variable} is not set\n")
            return 2

    sandbox_client: SandboxClient | None = None
    sandbox_dir = os.environ.get("FIG_SANDBOX_DIR") or DEFAULT_SANDBOX_DIR
    if args.sandbox:
        for variable in ("RAILWAY_TOKEN", "RAILWAY_ENVIRONMENT_ID"):
            if not os.environ.get(variable):
                sys.stderr.write(f"error: CONFIG: {variable} is not set\n")
                return 2
        sandbox_client = SandboxClient(
            os.environ["RAILWAY_TOKEN"],
            os.environ["RAILWAY_ENVIRONMENT_ID"],
            os.environ.get("FIG_RAILWAY_API") or DEFAULT_API,
        )

    repo: Path | None = None
    workdir: Path | None = None
    if args.workdir is not None:
        workdir = Path(args.workdir)
        if workdir.exists() and not workdir.is_dir():
            sys.stderr.write(f"error: {args.workdir} is not a directory\n")
            return 2
    else:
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
            handle_queue(url, token, repo, workdir, sandbox_client, sandbox_dir)
        except board_api.BoardRefused as refusal:
            sys.stderr.write(f"error: {refusal}\n")
            return 1
        except board_api.BoardUnreachable as unreachable:
            if args.once:
                sys.stderr.write(f"error: UNREACHABLE: {unreachable}\n")
                return 2
            sys.stderr.write("board unreachable, retrying\n")
            sys.stderr.flush()
        except SandboxUnavailable:
            sys.stderr.write("sandbox unavailable, retrying\n")
            sys.stderr.flush()
            if args.once:
                return 2
        if args.once:
            return 0
        time.sleep(args.interval)
