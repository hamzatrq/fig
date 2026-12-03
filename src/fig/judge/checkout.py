"""Getting a commit's files into a temporary directory, without touching the repository."""

from __future__ import annotations

import base64
import contextlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
from collections.abc import Iterator
from pathlib import Path


def git_env() -> dict[str, str]:
    """The environment of every git command the judge runs (C-404).

    With `FIG_GIT_TOKEN` set, git sends HTTP basic authentication to `http://` and
    `https://` remotes. The token travels in the environment only: never in a
    command line, a file or anything printed.
    """
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    token = os.environ.get("FIG_GIT_TOKEN")
    if token:
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode("ascii")
        count = int(env.get("GIT_CONFIG_COUNT") or 0)
        env["GIT_CONFIG_COUNT"] = str(count + 1)
        env[f"GIT_CONFIG_KEY_{count}"] = "http.extraHeader"
        env[f"GIT_CONFIG_VALUE_{count}"] = f"Authorization: Basic {basic}"
    return env


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          stdin=subprocess.DEVNULL, env=git_env())


def is_empty_directory(path: Path) -> bool:
    return path.is_dir() and not any(path.iterdir())


def clone(source: str, path: Path) -> bool:
    """Clone `source` into `path`; on failure leave no directory this created."""
    created = not path.exists()
    result = subprocess.run(["git", "clone", "--quiet", "--", source, str(path)],
                            capture_output=True, stdin=subprocess.DEVNULL, env=git_env())
    if result.returncode == 0:
        return True
    if created and path.exists():
        shutil.rmtree(path, ignore_errors=True)
    elif path.is_dir():
        for child in path.iterdir():
            shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink()
    return False


def is_repository(path: Path) -> bool:
    return path.is_dir() and git(path, "rev-parse", "--git-dir").returncode == 0


def has_commit(repo: Path, commit: str) -> bool:
    return git(repo, "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}").returncode == 0


def ensure_commit(repo: Path, commit: str) -> bool:
    """Whether the repository has the commit, fetching once if it does not."""
    if has_commit(repo, commit):
        return True
    git(repo, "fetch", "--all")
    return has_commit(repo, commit)


def fingerprint(repo: Path, commit: str, path: str) -> str | None:
    """The ID git gives to the file's content at the commit, or None if it is absent."""
    result = git(repo, "rev-parse", "--verify", "--quiet", f"{commit}:{path}")
    return result.stdout.decode().strip() if result.returncode == 0 else None


@contextlib.contextmanager
def checkout(repo: Path, commit: str) -> Iterator[Path]:
    """The commit's files in a new temporary directory, removed afterwards."""
    archive = git(repo, "archive", "--format=tar", commit)
    with tempfile.TemporaryDirectory(prefix="fig-judge-") as directory:
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
            tar.extractall(directory, filter="data")
        yield Path(directory)
