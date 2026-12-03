"""Tests for C-404, the judge fetching its own repository (examples E-430 .. E-434)."""

from __future__ import annotations

import base64
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

PASSING_C1 = "# E-1 E-2\n\n\ndef test_c1():\n    assert True\n"
PASSING_C2 = "# E-3\n\n\ndef test_c2():\n    assert True\n"
PASSING_S1 = "# E-4\n\n\ndef test_s1():\n    assert True\n"
TOML = '[judge]\ntest_dir = "tests/spec"\n'


def lines(proc) -> list[str]:
    return [ln.strip() for ln in proc.stdout.splitlines()]


def shop_repo(git_repo, files: dict[str, str] | None = None):
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    for path, text in (files or {}).items():
        repo.write(path, text)
    return repo


def make_git_wrapper(tmp_path: Path) -> tuple[dict[str, str], Path]:
    """Return env overrides that log every `git` invocation's argv via PATH."""
    real_git = shutil.which("git")
    assert real_git is not None
    bin_dir = tmp_path / "git_wrap_bin"
    bin_dir.mkdir(exist_ok=True)
    log_path = tmp_path / "git_argv.jsonl"
    wrapper = bin_dir / "git"
    wrapper.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        'log = os.environ.get("TEST_GIT_ARGV_LOG")\n'
        "if log:\n"
        '    with open(log, "a", encoding="utf-8") as f:\n'
        '        f.write(json.dumps(sys.argv) + "\\n")\n'
        f"os.execv({real_git!r}, [{real_git!r}, *sys.argv[1:]])\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return (
        {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "TEST_GIT_ARGV_LOG": str(log_path),
        },
        log_path,
    )


def assert_token_absent(
    token: str,
    *,
    repo_dir: Path | None = None,
    proc=None,
    report: str | None = None,
    argv_log: Path | None = None,
) -> None:
    encoded = base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
    needles = (token, encoded)
    needle_bytes = tuple(n.encode("utf-8") for n in needles)

    if repo_dir is not None and repo_dir.exists():
        for path in repo_dir.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for b in needle_bytes:
                    assert b not in data, f"token leaked in {path}"

    if proc is not None:
        for n in needles:
            assert n not in proc.stdout, "token leaked in stdout"
            assert n not in proc.stderr, "token leaked in stderr"

    if report:
        for n in needles:
            assert n not in report, "token leaked in last_report"

    if argv_log is not None and argv_log.exists():
        for line in argv_log.read_text(encoding="utf-8").splitlines():
            argv = json.loads(line)
            joined = " ".join(argv)
            for n in needles:
                assert n not in joined, f"token leaked in git argv: {argv}"


class AuthGitHttpServer:
    """Serves a bare git repository over HTTP requiring Basic Auth x-access-token:<token>."""

    def __init__(self, root: Path, token: str):
        root.mkdir(parents=True, exist_ok=True)
        self.bare = root / "shop.git"
        subprocess.run(["git", "init", "--bare", "-q", str(self.bare)], check=True)
        subprocess.run(["git", "-C", str(self.bare), "symbolic-ref", "HEAD", "refs/heads/main"], check=True)
        self.expected_auth = "Basic " + base64.b64encode(f"x-access-token:{token}".encode("utf-8")).decode("ascii")
        self.requests: list[tuple[str, str | None]] = []

        bare_dir = str(self.bare)
        expected = self.expected_auth
        req_log = self.requests

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=bare_dir, **kwargs)

            def log_message(self, fmt, *args):
                pass

            def _check_auth(self) -> bool:
                auth = self.headers.get("Authorization")
                req_log.append((self.path, auth))
                if auth != expected:
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Basic realm="git"')
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return False
                return True

            def _strip_prefix(self) -> None:
                path = self.path.split("?", 1)[0]
                if path == "/shop.git":
                    path = "/"
                elif path.startswith("/shop.git/"):
                    path = path[len("/shop.git"):]
                self.path = path

            def do_GET(self):
                if not self._check_auth():
                    return
                self._strip_prefix()
                super().do_GET()

            def do_HEAD(self):
                if not self._check_auth():
                    return
                self._strip_prefix()
                super().do_HEAD()

            def do_POST(self):
                if not self._check_auth():
                    return
                self.send_error(405)

        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = self._server.server_address[1]
        self.url = f"http://127.0.0.1:{port}/shop.git"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def publish_from(self, repo) -> None:
        remotes = repo.git("remote").splitlines()
        if "http_origin" not in remotes:
            repo.git("remote", "add", "http_origin", str(self.bare))
        repo.git("push", "-q", "http_origin", "main")
        subprocess.run(["git", "-C", str(self.bare), "update-server-info"], check=True)

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def test_e430_starting_from_an_empty_directory(run_fig, live_board, git_repo, tmp_path):
    """E-430: cloning into a non-existent --repo path judges the commit and leaves a git repo with it."""
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = shop.commit()
    live.hand_in("ann", "C-1.test", commit)

    clone_dir = tmp_path / "judge_repo"
    assert not clone_dir.exists()

    proc = run_fig("judge", "--repo", clone_dir, "--source", shop.path, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test PASS" in lines(proc)
    assert live.target("C-1.test")["state"] == "verified"
    assert clone_dir.is_dir()
    assert subprocess.run(
        ["git", "-C", str(clone_dir), "rev-parse", "--git-dir"],
        capture_output=True, text=True,
    ).returncode == 0
    assert subprocess.run(
        ["git", "-C", str(clone_dir), "cat-file", "-e", f"{commit}^{{commit}}"],
        capture_output=True, text=True,
    ).returncode == 0


def test_c404_clones_into_existing_empty_directory(run_fig, live_board, git_repo, tmp_path):
    """C-404: when PATH is an existing empty directory, --source clones into it."""
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = shop.commit()
    live.hand_in("ann", "C-1.test", commit)

    empty_dir = tmp_path / "empty_repo"
    empty_dir.mkdir()

    proc = run_fig("judge", "--repo", empty_dir, "--source", shop.path, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test PASS" in lines(proc)
    assert live.target("C-1.test")["state"] == "verified"
    assert subprocess.run(
        ["git", "-C", str(empty_dir), "cat-file", "-e", f"{commit}^{{commit}}"],
        capture_output=True, text=True,
    ).returncode == 0


def test_e431_a_repository_that_is_already_there(run_fig, live_board, git_repo, tmp_path):
    """E-431: an existing git repository at PATH is reused without cloning --source."""
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = shop.commit()
    live.hand_in("ann", "C-1.test", commit)

    existing = tmp_path / "R"
    subprocess.run(["git", "clone", "-q", str(shop.path), str(existing)], check=True)
    nonexistent_source = tmp_path / "nothing_here"
    assert not nonexistent_source.exists()

    proc = run_fig("judge", "--repo", existing, "--source", nonexistent_source, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test PASS" in lines(proc)
    assert live.target("C-1.test")["state"] == "verified"


def test_e432_a_directory_with_other_files_in_it(run_fig, live_board, git_repo, tmp_path):
    """E-432: non-empty non-git directory exits 2 and leaves its contents intact."""
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    shop.commit()

    other = tmp_path / "other"
    other.mkdir()
    (other / "notes.txt").write_text("keep me\n", encoding="utf-8")

    proc = run_fig("judge", "--repo", other, "--source", shop.path, "--once", env=live.env("runner"))

    assert proc.returncode == 2
    assert [p.name for p in other.iterdir()] == ["notes.txt"]
    assert (other / "notes.txt").read_text(encoding="utf-8") == "keep me\n"


def test_e433_a_clone_that_fails(run_fig, live_board, tmp_path):
    """E-433: a failed clone exits 2 with error: CLONE: <D> and leaves nothing at P."""
    live = live_board()
    assert live.publish().status_code == 200

    p_path = tmp_path / "P"
    d_path = tmp_path / "D"
    d_path.mkdir()
    assert not p_path.exists()

    proc = run_fig("judge", "--repo", p_path, "--source", d_path, "--once", env=live.env("runner"))

    assert proc.returncode == 2
    assert f"error: CLONE: {d_path}" in proc.stderr
    assert not p_path.exists()


def test_e434_private_repo_cloned_with_read_token_not_kept(run_fig, live_board, git_repo, tmp_path):
    """E-434: private HTTP repo clones with FIG_GIT_TOKEN, never keeps/prints it, and fails without it."""
    secret = "tok-e434-secret"
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = shop.commit()
    live.hand_in("ann", "C-1.test", commit)

    server = AuthGitHttpServer(tmp_path / "http_srv", secret)
    try:
        server.publish_from(shop)
        wrap_env, argv_log = make_git_wrapper(tmp_path)

        clone_dir = tmp_path / "private_clone"
        proc = run_fig(
            "judge", "--repo", clone_dir, "--source", server.url, "--once",
            env={**live.env("runner"), **wrap_env, "FIG_GIT_TOKEN": secret},
        )
        assert proc.returncode == 0, proc.stderr
        assert "C-1.test PASS" in lines(proc)
        assert live.target("C-1.test")["state"] == "verified"
        assert_token_absent(
            secret,
            repo_dir=clone_dir,
            proc=proc,
            report=live.target("C-1.test")["last_report"],
            argv_log=argv_log,
        )

        # Without FIG_GIT_TOKEN, cloning fails with exit 2 and error: CLONE: <url>.
        no_tok_dir = tmp_path / "no_token_clone"
        proc_no_tok = run_fig(
            "judge", "--repo", no_tok_dir, "--source", server.url, "--once",
            env=live.env("runner"),
        )
        assert proc_no_tok.returncode == 2
        assert f"error: CLONE: {server.url}" in proc_no_tok.stderr
        assert not no_tok_dir.exists()
    finally:
        server.close()


def test_c404_token_for_later_fetch_and_ignored_in_settings_file(run_fig, live_board, git_repo, tmp_path):
    """C-404: FIG_GIT_TOKEN is never read from settings file, authenticates later fetches without --source, and never leaks on failure."""
    secret = "tok-e434-secret"
    wrong_secret = "tok-wrong-secret"
    live = live_board()
    assert live.publish().status_code == 200
    shop = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    c1 = shop.commit("c1")
    live.hand_in("ann", "C-1.test", c1)

    server = AuthGitHttpServer(tmp_path / "http_srv", secret)
    try:
        server.publish_from(shop)
        wrap_env, argv_log = make_git_wrapper(tmp_path)

        # FIG_GIT_TOKEN in ~/.fig.env must be ignored.
        fake_home = tmp_path / "home"
        fake_home.mkdir()
        (fake_home / ".fig.env").write_text(f"FIG_GIT_TOKEN={secret}\n", encoding="utf-8")
        from_file_dir = tmp_path / "from_settings_file"
        proc_file = run_fig(
            "judge", "--repo", from_file_dir, "--source", server.url, "--once",
            env={**live.env("runner"), "HOME": str(fake_home)},
        )
        assert proc_file.returncode == 2
        assert f"error: CLONE: {server.url}" in proc_file.stderr
        assert not from_file_dir.exists()

        # Wrong token on clone fails cleanly without leaking the token.
        wrong_dir = tmp_path / "wrong_token"
        proc_wrong = run_fig(
            "judge", "--repo", wrong_dir, "--source", server.url, "--once",
            env={**live.env("runner"), **wrap_env, "FIG_GIT_TOKEN": wrong_secret},
        )
        assert proc_wrong.returncode == 2
        assert f"error: CLONE: {server.url}" in proc_wrong.stderr
        assert not wrong_dir.exists()
        assert_token_absent(wrong_secret, proc=proc_wrong, argv_log=argv_log)

        # Initial clone with valid token.
        judge_dir = tmp_path / "judge_clone"
        proc1 = run_fig(
            "judge", "--repo", judge_dir, "--source", server.url, "--once",
            env={**live.env("runner"), **wrap_env, "FIG_GIT_TOKEN": secret},
        )
        assert proc1.returncode == 0, proc1.stderr
        assert "C-1.test PASS" in lines(proc1)

        # Push a second commit to the authenticated HTTP remote and judge WITHOUT --source.
        shop.write("tests/spec/test_c_2.py", PASSING_C2)
        c2 = shop.commit("c2")
        server.publish_from(shop)
        live.hand_in("ann", "C-2.test", c2)

        proc2 = run_fig(
            "judge", "--repo", judge_dir, "--once",
            env={**live.env("runner"), **wrap_env, "FIG_GIT_TOKEN": secret},
        )
        assert proc2.returncode == 0, proc2.stderr
        assert "C-2.test PASS" in lines(proc2)
        assert live.target("C-2.test")["state"] == "verified"
        assert_token_absent(
            secret,
            repo_dir=judge_dir,
            proc=proc2,
            report=live.target("C-2.test")["last_report"],
            argv_log=argv_log,
        )

        # Push a third commit and judge WITHOUT FIG_GIT_TOKEN: fetch fails -> COMMIT_NOT_FOUND.
        shop.write("tests/spec/test_s_1.py", PASSING_S1)
        c3 = shop.commit("c3")
        server.publish_from(shop)
        live.hand_in("ann", "S-1.test", c3)

        proc3 = run_fig("judge", "--repo", judge_dir, "--once", env=live.env("runner"))
        assert proc3.returncode == 0, proc3.stderr
        assert "S-1.test FAIL COMMIT_NOT_FOUND" in lines(proc3)
    finally:
        server.close()
