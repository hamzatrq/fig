"""C-403: judging a build target, unreadable settings (example E-426)."""

from __future__ import annotations

TOML = '[judge]\ntest_dir = "tests/spec"\n'
C1_TEST = (
    "# E-1 E-2\n"
    "import pathlib\n\n\n"
    "def test_fee():\n"
    '    assert pathlib.Path("shop/fee.py").exists()\n'
)


def run_judge(run_fig, live, repo):
    return run_fig("judge", "--repo", repo.path, "--once", env=live.env("runner"))


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines()]


def test_e426_settings_that_cannot_be_read_fail_the_build_target(run_fig, live_board, git_repo):
    """E-426: `checks = 5` at the build commit: BAD_SETTINGS."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    repo.write("tests/spec/test_c_1.py", C1_TEST)
    tests = repo.commit("tests")
    live.hand_in("ann", "C-1.test", tests)
    proc = run_judge(run_fig, live, repo)
    assert "C-1.test PASS" in lines(proc), proc.stdout + proc.stderr
    assert live.target("C-1.test")["state"] == "verified"

    repo.write("fig.toml", TOML + "checks = 5\n")
    repo.write("shop/fee.py", "VALUE = 1\n")
    build = repo.commit("build")
    live.hand_in("oz", "C-1.build", build)

    proc = run_judge(run_fig, live, repo)

    assert "C-1.build FAIL BAD_SETTINGS" in lines(proc), proc.stdout + proc.stderr


def test_c403_a_setup_setting_of_the_wrong_type_is_bad_settings(run_fig, live_board, git_repo):
    """C-403 / EN-401: `setup = 5` at the build commit cannot be read as settings: BAD_SETTINGS.
    A list of setup commands is read and, with commands run on the judge's own machine, not run."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    repo.write("tests/spec/test_c_1.py", C1_TEST)
    tests = repo.commit("tests")
    live.hand_in("ann", "C-1.test", tests)
    proc = run_judge(run_fig, live, repo)
    assert "C-1.test PASS" in lines(proc), proc.stdout + proc.stderr

    repo.write("fig.toml", TOML + "setup = 5\n")
    repo.write("shop/fee.py", "VALUE = 1\n")
    build = repo.commit("build")
    live.hand_in("oz", "C-1.build", build)
    proc = run_judge(run_fig, live, repo)
    assert "C-1.build FAIL BAD_SETTINGS" in lines(proc), proc.stdout + proc.stderr

    repo.write("fig.toml", TOML + 'setup = ["exit 1"]\n')
    fixed = repo.commit("setup is a list")
    live.hand_in("oz", "C-1.build", fixed)
    proc = run_judge(run_fig, live, repo)
    assert "C-1.build PASS" in lines(proc), proc.stdout + proc.stderr
