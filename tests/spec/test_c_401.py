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
    assert live.target("C-1.test")["state"] == "submitted"
