"""One launcher session from start to end (C-602, EN-602)."""

from __future__ import annotations

import base64
import json
import os
import re
import shlex
import shutil
import subprocess
import tomllib
from pathlib import Path

from fig.client.api import Board
from fig.launcher.sandbox import SandboxClient, SandboxCreateFailed, SandboxUnavailable

PROMPT = (
    "You are a fig worker for this repository. Use the fig skill: run whoami, then claim a target, "
    "do the work, commit, push and submit, and keep going until claim says there is nothing to claim."
)
TAIL_LIMIT = 4000
_FIG_TOKEN_RE = re.compile(r"fig_[a-z0-9]{40}")


class LauncherBoard(Board):
    """Board client with PUT and PATCH support for launcher endpoints."""

    def put(self, path: str, payload: dict) -> dict:
        return self._call("PUT", path, payload)

    def patch(self, path: str, payload: dict) -> dict:
        return self._call("PATCH", path, payload)


class SessionPrepError(Exception):
    """Preparation of a session failed before the vendor command started."""


def fetch_connections(board: LauncherBoard) -> dict[str, str | None]:
    body = board.get("/api/connections")
    return {c["name"]: c.get("value") for c in body.get("connections", [])}


def redact_tail(text: str, secrets: list[str]) -> str:
    """Replace connection values, session tokens and fig_* tokens with [hidden], keeping last 4000 chars."""
    cleaned = text
    for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
        cleaned = cleaned.replace(secret, "[hidden]")
    cleaned = _FIG_TOKEN_RE.sub("[hidden]", cleaned)
    return cleaned[-TAIL_LIMIT:]


def _token_file(workdir: Path, session_id: int) -> Path:
    return workdir / ".session_tokens" / str(session_id)


def _save_session_token(workdir: Path, session_id: int, token: str) -> None:
    folder = workdir / ".session_tokens"
    folder.mkdir(parents=True, exist_ok=True)
    path = _token_file(workdir, session_id)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(token)


def _load_session_token(workdir: Path, session_id: int) -> str | None:
    path = _token_file(workdir, session_id)
    try:
        return path.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _remove_session_token(workdir: Path, session_id: int) -> None:
    try:
        _token_file(workdir, session_id).unlink()
    except OSError:
        pass


def _git_env(github_token: str | None) -> dict[str, str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    if github_token:
        basic = base64.b64encode(f"x-access-token:{github_token}".encode("utf-8")).decode("ascii")
        count = int(env.get("GIT_CONFIG_COUNT") or 0)
        env["GIT_CONFIG_COUNT"] = str(count + 1)
        env[f"GIT_CONFIG_KEY_{count}"] = "http.extraHeader"
        env[f"GIT_CONFIG_VALUE_{count}"] = f"Authorization: Basic {basic}"
    return env


def _run_git(args: list[str], env: dict[str, str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        env=env,
        timeout=300,
    )


def update_local_clone(workdir: Path, project: str, repo: str, branch: str,
                       github_token: str | None) -> list[str]:
    """Clone or update `workdir/<project>` to the head of `branch` and return `[judge].setup`."""
    workdir.mkdir(parents=True, exist_ok=True)
    project_dir = workdir / project
    env = _git_env(github_token)

    is_repo = project_dir.is_dir() and _run_git(["rev-parse", "--git-dir"], env, cwd=project_dir).returncode == 0
    if not is_repo:
        if project_dir.exists():
            shutil.rmtree(project_dir, ignore_errors=True)
        res = _run_git(["clone", "--quiet", "--branch", branch, "--", repo, str(project_dir)], env)
        if res.returncode != 0:
            shutil.rmtree(project_dir, ignore_errors=True)
            detail = (res.stderr or res.stdout).strip() or f"git clone exited {res.returncode}"
            raise SessionPrepError(f"clone failed: {detail}")
    else:
        _run_git(["remote", "set-url", "origin", repo], env, cwd=project_dir)
        res = _run_git(["fetch", "--quiet", "origin", branch], env, cwd=project_dir)
        if res.returncode != 0:
            detail = (res.stderr or res.stdout).strip() or f"git fetch exited {res.returncode}"
            raise SessionPrepError(f"clone update failed: {detail}")
        res = _run_git(["checkout", "--quiet", "-B", branch, "FETCH_HEAD"], env, cwd=project_dir)
        if res.returncode != 0:
            detail = (res.stderr or res.stdout).strip() or f"git checkout exited {res.returncode}"
            raise SessionPrepError(f"checkout failed: {detail}")
        _run_git(["reset", "--hard", "--quiet", "FETCH_HEAD"], env, cwd=project_dir)

    return _read_setup(project_dir)


def _read_setup(project_dir: Path) -> list[str]:
    toml_path = project_dir / "fig.toml"
    if not toml_path.is_file():
        return []
    try:
        parsed = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as exc:
        raise SessionPrepError(f"fig.toml could not be read: {exc}") from exc
    judge = parsed.get("judge", {})
    if not isinstance(judge, dict):
        raise SessionPrepError("[judge] in fig.toml is not a table")
    setup = judge.get("setup", [])
    if not isinstance(setup, list) or not all(isinstance(cmd, str) for cmd in setup):
        raise SessionPrepError("setup in fig.toml must be a list of strings")
    return list(setup)


def _session_variables(board_url: str, session_token: str, worker: str, vendor: str,
                       conns: dict[str, str | None]) -> dict[str, str]:
    variables = {
        "FIG_BOARD_URL": board_url,
        "FIG_TOKEN": session_token,
        "FIG_WORKER": worker,
        "FIG_VENDOR": vendor,
        "GIT_AUTHOR_NAME": worker,
        "GIT_COMMITTER_NAME": worker,
        "GIT_AUTHOR_EMAIL": f"{worker}@fig.invalid",
        "GIT_COMMITTER_EMAIL": f"{worker}@fig.invalid",
    }
    github = conns.get("github")
    if github:
        variables["FIG_GIT_TOKEN"] = github
    if vendor == "anthropic":
        claude = conns.get("claude")
        if claude:
            variables["CLAUDE_CODE_OAUTH_TOKEN"] = claude
    return variables


def _agent_command(vendor: str) -> str:
    quoted = shlex.quote(PROMPT)
    if vendor == "anthropic":
        return f"claude -p {quoted} --dangerously-skip-permissions"
    return f"codex exec --dangerously-bypass-approvals-and-sandbox {quoted}"


def _sandbox_clone_script(repo: str, branch: str) -> str:
    return "\n".join([
        "set -e",
        'if [ -n "${FIG_GIT_TOKEN:-}" ]; then',
        '  cat > "$HOME/.git-credential-fig" <<\'EOF\'',
        "#!/bin/sh",
        '[ "$1" = "get" ] || exit 0',
        "printf 'username=x-access-token\\npassword=%s\\n' \"$FIG_GIT_TOKEN\"",
        "EOF",
        '  chmod 700 "$HOME/.git-credential-fig"',
        '  git config --global credential.helper "$HOME/.git-credential-fig"',
        "fi",
        f"GIT_TERMINAL_PROMPT=0 git clone --branch {shlex.quote(branch)} -- {shlex.quote(repo)} ~/repo",
    ])


def start_session(board: LauncherBoard, railway: SandboxClient, workdir: Path,
                  project: str, repo: str, branch: str, vendor: str,
                  hours: int, conns: dict[str, str | None],
                  extra_secrets: list[str]) -> str | None:
    """Start one session (C-602). Returns worker name if started, or None if prep failed."""
    created = board.post("/api/sessions", {"project": project, "vendor": vendor, "hours": hours})
    session = created["session"]
    session_id = int(session["id"])
    worker = str(session["worker"])
    session_token = str(created["token"])
    _save_session_token(workdir, session_id, session_token)
    secrets = [session_token, *extra_secrets, *(v for v in conns.values() if v)]
    sandbox_id: str | None = None

    def fail_session(reason: str) -> None:
        if sandbox_id is not None:
            try:
                railway.destroy_sandbox(sandbox_id)
            except SandboxUnavailable:
                pass
        tail = redact_tail(reason, secrets)
        try:
            board.post(f"/api/sessions/{session_id}/end", {"exit_code": None, "tail": tail})
        finally:
            _remove_session_token(workdir, session_id)

    try:
        setup = update_local_clone(workdir, project, repo, branch, conns.get("github"))
        variables = _session_variables(board.url, session_token, worker, vendor, conns)
        sandbox_id = railway.create_sandbox(instructions=setup, variables=variables)
        board.patch(f"/api/sessions/{session_id}", {"sandbox": sandbox_id})

        shell = railway.open_shell(sandbox_id)
        if vendor == "openai":
            codex_auth = conns.get("codex")
            if not codex_auth:
                raise SessionPrepError("codex connection is not set")
            rc, out = shell.run(
                "write-auth",
                'mkdir -p "$HOME/.codex" && chmod 700 "$HOME/.codex" && umask 077 && cat > "$HOME/.codex/auth.json" && chmod 600 "$HOME/.codex/auth.json"',
                stdin_bytes=codex_auth.encode("utf-8"),
                timeout_sec=60,
            )
            if rc != 0:
                raise SessionPrepError(f"writing codex auth failed (exit {rc}): {out.strip()}")

        rc, out = shell.run("clone", _sandbox_clone_script(repo, branch), timeout_sec=300)
        if rc != 0:
            raise SessionPrepError(f"sandbox clone failed (exit {rc}): {out.strip()}")

        shell.start("agent", _agent_command(vendor), cwd="~/repo", wait=False)
        return worker
    except SandboxCreateFailed as exc:
        if exc.sandbox_id is not None:
            sandbox_id = exc.sandbox_id
        fail_session(f"sandbox could not be made: {exc.reason}")
        return None
    except SessionPrepError as exc:
        fail_session(str(exc))
        return None
    except SandboxUnavailable as exc:
        fail_session(f"sandbox unavailable: {exc}")
        raise


def _maybe_save_codex_auth(board: LauncherBoard, shell, conns: dict[str, str | None],
                           secrets: list[str]) -> None:
    rc, raw_auth = shell.run("read-auth", 'cat "$HOME/.codex/auth.json"', timeout_sec=60)
    if rc != 0 or not raw_auth:
        return
    try:
        parsed = json.loads(raw_auth)
    except ValueError:
        return
    if not isinstance(parsed, dict):
        return
    current = conns.get("codex")
    if current == raw_auth:
        return
    board.put("/api/connections/codex", {"value": raw_auth})
    conns["codex"] = raw_auth
    secrets.append(raw_auth)


def check_sessions(board: LauncherBoard, railway: SandboxClient, workdir: Path,
                   conns: dict[str, str | None], extra_secrets: list[str]) -> list[str]:
    """Look after every unended session (C-601, C-602); return printed `ended ...` lines."""
    all_sessions = board.get("/api/sessions").get("sessions", [])
    running_ids = {s["id"] for s in board.get("/api/sessions", {"running": "true"}).get("sessions", [])}
    lines: list[str] = []

    for session in all_sessions:
        if session.get("ended_at") is not None:
            continue
        session_id = int(session["id"])
        sandbox_id = session.get("sandbox")
        is_running_on_board = session_id in running_ids

        if sandbox_id is None:
            if not is_running_on_board:
                board.post(f"/api/sessions/{session_id}/end",
                           {"exit_code": None, "tail": "the session never started"})
                _remove_session_token(workdir, session_id)
            continue

        shell = railway.open_shell(sandbox_id)
        info = shell.status("agent", wait=False)
        still_running = bool(info.get("running", False))
        if still_running and is_running_on_board:
            continue

        if still_running:
            shell.kill("agent", "TERM")
            info = shell.wait_exit("agent")

        raw_output, log_code = shell.logs("agent")
        exit_code = info.get("exitCode") if info.get("exitCode") is not None else log_code

        saved_token = _load_session_token(workdir, session_id)
        secrets = [*extra_secrets, *(v for v in conns.values() if v)]
        if saved_token:
            secrets.append(saved_token)

        if session.get("vendor") == "openai":
            _maybe_save_codex_auth(board, shell, conns, secrets)

        tail = redact_tail(raw_output, secrets)
        board.post(f"/api/sessions/{session_id}/end", {"exit_code": exit_code, "tail": tail})
        _remove_session_token(workdir, session_id)
        railway.destroy_sandbox(sandbox_id)
        lines.append(f"ended {session['worker']}: exit {exit_code}")

    return lines
