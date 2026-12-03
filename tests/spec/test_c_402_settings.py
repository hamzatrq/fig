"""C-402: judging a test target, unreadable settings (example E-414)."""

from __future__ import annotations

TOML = '[judge]\ntest_dir = "tests/spec"\ncollect_cmd = "python -m pytest --collect-only -q {files}"\n'
TEST_FILE = "# E-1 E-2\n\n\ndef test_it():\n    assert True\n"


def run_judge(run_fig, live, repo):
    return run_fig("judge", "--repo", repo.path, "--once", env=live.env("runner"))


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines()]


def test_e414_settings_that_cannot_be_read_fail_the_test_target(run_fig, live_board, git_repo):
    """E-414: fig.toml is `[judge` and nothing else: BAD_SETTINGS; a repairing commit passes."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = git_repo("shop")
    repo.write("fig.toml", "[judge")
    repo.write("tests/spec/test_c_1.py", TEST_FILE)
    bad = repo.commit("broken settings")
    live.hand_in("ann", "C-1.test", bad)

    proc = run_judge(run_fig, live, repo)

    assert proc.returncode == 0, proc.stderr
    assert "C-1.test FAIL BAD_SETTINGS" in lines(proc), proc.stdout + proc.stderr
    report = live.target("C-1.test")["last_report"]
    assert report is not None
    assert report.splitlines()[0].strip() == "BAD_SETTINGS"

    repo.write("fig.toml", TOML)
    good = repo.commit("repair settings")
    live.hand_in("oz", "C-1.test", good)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.test PASS" in lines(proc), proc.stdout + proc.stderr
