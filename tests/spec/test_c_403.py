"""C-403: judging a build target (examples E-420 .. E-425)."""

from __future__ import annotations

TOML = '[judge]\ntest_dir = "tests/spec"\n'

C1_TEST = (
    "# E-1 E-2\n"
    "import pathlib\n\n\n"
    "def test_fee():\n"
    '    print("OUTPUT_MARKER_C1")\n'
    '    assert pathlib.Path("shop/fee.py").exists()\n'
)
C2_TEST = (
    "# E-3\n"
    "import pathlib\n\n\n"
    "def test_cancel():\n"
    '    assert pathlib.Path("shop/cancel.py").exists()\n'
)
CODE = "VALUE = 1\n"


def shop_repo(git_repo, toml=TOML):
    repo = git_repo("shop")
    repo.write("fig.toml", toml)
    return repo


def run_judge(run_fig, live, repo):
    return run_fig("judge", "--repo", repo.path, "--once", env=live.env("runner"))


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines()]


def verify_c1_test(run_fig, live, repo):
    """ann hands in C-1.test at a commit whose test fails until shop/fee.py exists; the judge verifies it."""
    repo.write("tests/spec/test_c_1.py", C1_TEST)
    commit = repo.commit("tests")
    live.hand_in("ann", "C-1.test", commit)
    proc = run_judge(run_fig, live, repo)
    assert "C-1.test PASS" in lines(proc), proc.stdout + proc.stderr
    assert live.target("C-1.test")["state"] == "verified"
    return commit


def start(live_board):
    live = live_board()
    assert live.publish().status_code == 200
    return live


def test_e420_build_passes_its_locked_tests(run_fig, live_board, git_repo):
    """E-420: a build that passes its locked tests is verified."""
    live = start(live_board)
    repo = shop_repo(git_repo)
    verify_c1_test(run_fig, live, repo)
    repo.write("shop/fee.py", CODE)
    commit = repo.commit("build")
    live.hand_in("oz", "C-1.build", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build PASS" in lines(proc), proc.stdout + proc.stderr
    assert live.target("C-1.build")["state"] == "verified"


def test_e421_build_fails_its_tests(run_fig, live_board, git_repo):
    """E-421: a build without shop/fee.py: TESTS_FAILED with test output."""
    live = start(live_board)
    repo = shop_repo(git_repo)
    verify_c1_test(run_fig, live, repo)
    repo.write("README.md", "nothing here\n")
    commit = repo.commit("build")
    live.hand_in("oz", "C-1.build", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build FAIL TESTS_FAILED" in lines(proc), proc.stdout + proc.stderr
    report = live.target("C-1.build")["last_report"]
    assert report is not None
    assert report.splitlines()[0].strip() == "TESTS_FAILED"
    assert "OUTPUT_MARKER_C1" in report


def test_e422_build_edits_a_locked_test(run_fig, live_board, git_repo):
    """E-422: changing a locked test file: LOCK_BROKEN naming the path."""
    live = start(live_board)
    repo = shop_repo(git_repo)
    verify_c1_test(run_fig, live, repo)
    repo.write("tests/spec/test_c_1.py", "# E-1 E-2\n\n\ndef test_fee():\n    assert True\n")
    commit = repo.commit("build")
    live.hand_in("oz", "C-1.build", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build FAIL LOCK_BROKEN" in lines(proc), proc.stdout + proc.stderr
    report = live.target("C-1.build")["last_report"]
    assert report is not None
    assert report.splitlines()[0].strip() == "LOCK_BROKEN"
    assert "tests/spec/test_c_1.py" in report


def test_e423_build_breaks_an_item_verified_earlier(run_fig, live_board, git_repo):
    """E-423: C-2's tests pass but C-1's regress: REGRESSION_FAILED."""
    live = start(live_board)
    repo = shop_repo(git_repo)
    repo.write("tests/spec/test_c_1.py", C1_TEST)
    repo.write("tests/spec/test_c_2.py", C2_TEST)
    c1 = repo.commit("tests")

    live.hand_in("ann", "C-1.test", c1)
    assert "C-1.test PASS" in lines(run_judge(run_fig, live, repo))
    live.hand_in("ann", "C-2.test", c1)
    assert "C-2.test PASS" in lines(run_judge(run_fig, live, repo))

    repo.write("shop/fee.py", CODE)
    c2 = repo.commit("fee")
    live.hand_in("oz", "C-1.build", c2)
    assert "C-1.build PASS" in lines(run_judge(run_fig, live, repo))
    assert live.target("C-1.build")["state"] == "verified"

    repo.remove("shop/fee.py")
    repo.write("shop/cancel.py", CODE)
    c3 = repo.commit("cancel")
    live.hand_in("oz", "C-2.build", c3)

    proc = run_judge(run_fig, live, repo)

    assert "C-2.build FAIL REGRESSION_FAILED" in lines(proc), proc.stdout + proc.stderr


def test_e424_a_project_check_that_fails(run_fig, live_board, git_repo):
    """E-424: the check `test -f LICENSE` fails: CHECK_FAILED."""
    live = start(live_board)
    repo = shop_repo(git_repo, TOML + 'checks = ["test -f LICENSE"]\n')
    verify_c1_test(run_fig, live, repo)
    repo.write("shop/fee.py", CODE)
    commit = repo.commit("build")
    live.hand_in("oz", "C-1.build", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build FAIL CHECK_FAILED" in lines(proc), proc.stdout + proc.stderr


def test_e425_unlocked_test_files_play_no_part(run_fig, live_board, git_repo):
    """E-425: a failing test_c_1_extra.py that is not locked does not matter."""
    live = start(live_board)
    repo = shop_repo(git_repo)
    verify_c1_test(run_fig, live, repo)
    repo.write("shop/fee.py", CODE)
    repo.write("tests/spec/test_c_1_extra.py", "def test_extra():\n    assert False\n")
    commit = repo.commit("build")
    live.hand_in("oz", "C-1.build", commit)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build PASS" in lines(proc), proc.stdout + proc.stderr
