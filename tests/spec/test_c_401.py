"""C-401: the command that runs the judge (examples E-401 .. E-405)."""

from __future__ import annotations


from conftest import GOOD_COMMIT

PASSING_TEST = "# E-1 E-2\n\n\ndef test_it():\n    assert True\n"


def shop_repo(git_repo, files=None):
    repo = git_repo("shop")
    repo.write("fig.toml", '[judge]\ntest_dir = "tests/spec"\n')
    for path, text in (files or {}).items():
        repo.write(path, text)
    return repo


def run_judge(run_fig, live, repo, role="runner"):
    return run_fig("judge", "--repo", repo.path, "--once", env=live.env(role))


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines()]


def queue(live):
    r = live.get("runner", "/api/judge/queue")
    assert r.status_code == 200, r.text
    return r.json()["queue"]


def test_e401_judge_empties_queue_and_exits(run_fig, live_board, git_repo):
    """E-401: the judge empties the queue and exits."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    commit = repo.commit()
    status_before = repo.status()
    worktrees_before = repo.worktrees()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test PASS" in lines(proc)
    assert live.target("C-1.test")["state"] == "verified"
    assert queue(live) == []
    assert repo.status() == status_before
    assert repo.worktrees() == worktrees_before


def test_e402_empty_queue(run_fig, live_board, git_repo):
    """E-402: an empty queue prints nothing and exits 0."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo)
    repo.commit()

    proc = run_judge(run_fig, live, repo)

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == ""


def test_e403_commit_not_in_repository(run_fig, live_board, git_repo):
    """E-403: a commit the repository does not have fails with COMMIT_NOT_FOUND."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    repo.commit()
    live.hand_in("ann", "C-1.test", GOOD_COMMIT)

    proc = run_judge(run_fig, live, repo)

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test FAIL COMMIT_NOT_FOUND" in lines(proc)
    report = live.target("C-1.test")["last_report"]
    assert report is not None and report.startswith("COMMIT_NOT_FOUND")


def test_e404_starting_without_what_it_needs(run_fig, live_board, git_repo, tmp_path):
    """E-404: not a git repository, and no FIG_TOKEN, both exit 2."""
    live = live_board()
    assert live.publish().status_code == 200
    not_repo = tmp_path / "plain"
    not_repo.mkdir()
    proc = run_fig("judge", "--repo", not_repo, "--once", env=live.env("runner"))
    assert proc.returncode == 2

    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    repo.commit()
    proc = run_fig("judge", "--repo", repo.path, "--once", env={"FIG_BOARD_URL": live.url})
    assert proc.returncode == 2


def test_e405_judge_needs_the_runner_token(run_fig, live_board, git_repo):
    """E-405: with the worker token the exit code is 1 and the target stays submitted."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo, role="worker")

    assert proc.returncode == 1
    assert "error: FORBIDDEN:" in proc.stderr
    assert live.target("C-1.test")["state"] == "submitted"


def test_c401_missing_config_and_unreachable_board(run_fig, live_board, git_repo):
    """C-401: missing config variables and unreachable board exit 2 with EN-301 messages."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    repo.commit()

    # Neither FIG_BOARD_URL nor FIG_TOKEN set -> reports FIG_BOARD_URL first.
    proc = run_fig("judge", "--repo", repo.path, "--once", env={})
    assert proc.returncode == 2
    assert "error: CONFIG: FIG_BOARD_URL is not set" in proc.stderr

    # FIG_BOARD_URL set, FIG_TOKEN missing -> reports FIG_TOKEN.
    proc = run_fig("judge", "--repo", repo.path, "--once", env={"FIG_BOARD_URL": live.url})
    assert proc.returncode == 2
    assert "error: CONFIG: FIG_TOKEN is not set" in proc.stderr

    # Stopped board -> exits 2 with UNREACHABLE.
    url = live.url
    env = live.env("runner")
    live.stop()
    proc = run_fig("judge", "--repo", repo.path, "--once", env=env)
    assert proc.returncode == 2
    assert f"error: UNREACHABLE: {url}" in proc.stderr


def test_c401_fetches_missing_commit_from_remote(run_fig, live_board, git_repo, tmp_path):
    """C-401: when a submitted commit is absent locally, the judge fetches from remotes once."""
    import subprocess

    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", "-q", str(bare)], check=True)

    worker_repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_TEST})
    worker_repo.commit("initial")
    worker_repo.git("remote", "add", "origin", str(bare))
    worker_repo.git("push", "-q", "origin", "main")

    judge_dir = tmp_path / "judge_clone"
    subprocess.run(["git", "clone", "-q", str(bare), str(judge_dir)], check=True)

    # New commit pushed only to bare remote; judge_clone does not have it yet.
    worker_repo.write("notes.txt", "second commit\n")
    new_commit = worker_repo.commit("second")
    worker_repo.git("push", "-q", "origin", "main")

    live = live_board()
    assert live.publish().status_code == 200
    live.hand_in("ann", "C-1.test", new_commit)

    proc = run_fig("judge", "--repo", judge_dir, "--once", env=live.env("runner"))
    assert proc.returncode == 0, proc.stderr
    assert "C-1.test PASS" in lines(proc)
    assert live.target("C-1.test")["state"] == "verified"


def test_c401_queue_order_and_dirty_worktree_untouched(run_fig, live_board, git_repo):
    """C-401: entries are judged in queue order and dirty working files in PATH stay untouched."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(
        git_repo,
        {
            "tests/spec/test_c_1.py": PASSING_TEST,
            "tests/spec/test_c_2.py": "# E-3\n\n\ndef test_cancel():\n    assert True\n",
        },
    )
    commit = repo.commit()

    # Dirty the working tree before running the judge.
    repo.write("tests/spec/test_c_1.py", "BROKEN UNCOMMITTED EDIT\n")
    repo.write("scratch.txt", "untracked work\n")

    # Submit C-2.test before C-1.test to check submission order.
    live.hand_in("ann", "C-2.test", commit)
    live.hand_in("oz", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)
    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-2.test PASS", "C-1.test PASS"]
    assert live.target("C-2.test")["state"] == "verified"
    assert live.target("C-1.test")["state"] == "verified"
    assert (repo.path / "tests/spec/test_c_1.py").read_text(encoding="utf-8") == "BROKEN UNCOMMITTED EDIT\n"
    assert (repo.path / "scratch.txt").read_text(encoding="utf-8") == "untracked work\n"
