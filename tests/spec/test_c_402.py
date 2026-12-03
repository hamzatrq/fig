"""C-402: judging a test target (examples E-410 .. E-413)."""

from __future__ import annotations

import re

PASSING_TEST = "# E-1 E-2\n\n\ndef test_it():\n    assert True\n"
TOML = '[judge]\ntest_dir = "tests/spec"\ncollect_cmd = "python -m pytest --collect-only -q {files}"\n'


def shop_repo(git_repo, files):
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    for path, text in files.items():
        repo.write(path, text)
    return repo


def run_judge(run_fig, live, repo):
    return run_fig("judge", "--repo", repo.path, "--once", env=live.env("runner"))


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines()]


def test_e410_tests_that_name_every_example_are_locked(run_fig, live_board, git_repo):
    """E-410: tests naming every example pass and are locked for the build."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {
        "tests/spec/test_c_1.py": "# E-1\n\n\ndef test_a():\n    assert True\n",
        "tests/spec/test_c_1_fees.py": "# E-2\n\n\ndef test_b():\n    assert True\n",
        "tests/spec/test_c_10.py": "# E-10\n\n\ndef test_c():\n    assert True\n",
    })
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)

    assert proc.returncode == 0, proc.stderr
    assert live.target("C-1.test")["state"] == "verified"

    live.hand_in("oz", "C-1.build", commit)
    r = live.get("runner", "/api/judge/queue")
    assert r.status_code == 200
    entries = [e for e in r.json()["queue"] if e["target"] == "C-1.build"]
    assert len(entries) == 1
    assert entries[0]["locked"] == {
        "tests/spec/test_c_1.py": repo.blob(commit, "tests/spec/test_c_1.py"),
        "tests/spec/test_c_1_fees.py": repo.blob(commit, "tests/spec/test_c_1_fees.py"),
    }


def test_e411_no_test_files(run_fig, live_board, git_repo):
    """E-411: only test_c_10.py is no test file of C-1: NO_TESTS."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_10.py": "# E-1 E-2\n\n\ndef test_a():\n    assert True\n"})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.test FAIL NO_TESTS" in lines(proc)
    target = live.target("C-1.test")
    assert target["state"] == "ready"
    assert target["attempts"] == 1


def test_e412_an_example_nobody_tests(run_fig, live_board, git_repo):
    """E-412: E-20 does not count for E-2: UNTRACED_EXAMPLE naming E-2."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": "# E-1 E-20\n\n\ndef test_a():\n    assert True\n"})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.test FAIL UNTRACED_EXAMPLE" in lines(proc)
    report = live.target("C-1.test")["last_report"]
    assert report is not None
    assert report.splitlines()[0].strip() == "UNTRACED_EXAMPLE"
    assert re.search(r"E-2(?!\d)", report)


def test_e413_tests_that_cannot_be_loaded(run_fig, live_board, git_repo):
    """E-413: a test file that is not valid Python: COLLECT_FAILED."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": "# E-1 E-2\n\ndef test_a(:\n    this is not python\n"})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.test FAIL COLLECT_FAILED" in lines(proc)
