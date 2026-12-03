"""Getting a commit's files into a temporary directory, without touching the repository."""

from __future__ import annotations

import contextlib
import io
import subprocess
import tarfile
import tempfile
from collections.abc import Iterator
from pathlib import Path


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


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
