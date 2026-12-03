"""C-303: fig submit."""
import re

from conftest import GOOD_COMMIT


def test_e330_handing_in_the_current_commit_of_the_held_target(live_board, run_fig, git_repo):
    """E-330: submit uses HEAD and the held target."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    repo = git_repo()
    repo.write("a.txt", "x")
    commit = repo.commit()
    r = run_fig("submit", env=live.env("worker", "ann"), cwd=repo.path)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == f"submitted C-1.test at {commit[:12]} (attempt 1 of 3)"
    t = live.target("C-1.test")
    assert t["state"] == "submitted" and t["commit"] == commit


def test_e331_nothing_held_and_no_commit(live_board, run_fig, tmp_path):
    """E-331: `nothing to submit` exit 3; without a commit, CONFIG: no commit exit 2."""
    live = live_board()
    assert live.publish().status_code == 200
    nogit = tmp_path / "nogit"
    nogit.mkdir()
    env = {**live.env("worker", "ann"), "GIT_CEILING_DIRECTORIES": str(tmp_path)}
    r = run_fig("submit", env=env, cwd=nogit)
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to submit"

    assert live.claim("ann", "C-1.test").status_code == 200
    r = run_fig("submit", env=env, cwd=nogit)
    assert r.returncode == 2
    assert "error: CONFIG: no commit" in r.stderr.splitlines()


def test_e332_a_dispute(live_board, run_fig):
    """E-332: --dispute opens a card and escalates the build target."""
    live = live_board()
    assert live.publish().status_code == 200
    live.verify("ann", "C-1.test")
    assert live.claim("oz", "C-1.build").status_code == 200
    r = run_fig("submit", "--dispute", "test_place expects fee 7 but the fee table gives 5",
                env=live.env("worker", "oz"))
    assert r.returncode == 0, r.stderr
    m = re.fullmatch(r"disputed C-1\.build: card (\d+) opened", r.stdout.strip())
    assert m, r.stdout
    assert int(m.group(1)) in [c["id"] for c in live.cards()]
    assert live.target("C-1.build")["state"] == "escalated"


def test_e333_a_refusal_from_the_board(live_board, run_fig):
    """E-333: submitting another worker's claim exits 1 with NOT_YOUR_CLAIM."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = run_fig("submit", "--target", "C-1.test", "--commit", GOOD_COMMIT, env=live.env("worker", "oz"))
    assert r.returncode == 1
    assert r.stderr.startswith("error: NOT_YOUR_CLAIM:")
