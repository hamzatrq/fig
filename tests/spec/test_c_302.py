"""C-302: fig claim."""
import json
import re
import threading
import time

FIRST = "# C-1.test (test) attempt 1 of 3, state claimed"


def test_e320_claiming_prints_the_reminder_and_the_packet(live_board, run_fig):
    """E-320: first line, packet header and C-1 heading, board shows the claim."""
    live = live_board()
    assert live.publish().status_code == 200
    r = run_fig("claim", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == FIRST
    assert any(re.fullmatch(r"# Packet C-1 \(\d+ words\)", line) for line in lines), r.stdout
    assert "## C-1  Place an order" in lines
    t = live.target("C-1.test")
    assert t["state"] == "claimed" and t["worker"] == "ann"


def test_e321_feedback_is_shown_on_a_later_attempt(live_board, run_fig):
    """E-321: attempt 2 header and the feedback section."""
    live = live_board()
    assert live.publish().status_code == 200
    live.fail("ann", "C-1.test", report="NO_TESTS")
    r = run_fig("claim", "--target", "C-1.test", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "# C-1.test (test) attempt 2 of 3, state claimed"
    i = lines.index("## Feedback from earlier attempts")
    assert lines[i + 1] == "- NO_TESTS"


def test_e322_nothing_to_claim(live_board, run_fig):
    """E-322: nothing to claim, exit 3."""
    live = live_board()
    r = run_fig("claim", env=live.env("worker", "ann"))
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim"


def test_e323_waiting_for_work(live_board, run_fig):
    """E-323: --wait picks up a spec published later; without one it exits 3 after the wait."""
    live = live_board()
    timer = threading.Timer(2, lambda: live.publish())
    timer.start()
    try:
        r = run_fig("claim", "--wait", "20", "--interval", "1", env=live.env("worker", "ann"))
    finally:
        timer.join()
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == FIRST

    empty = live_board()
    start = time.time()
    r = run_fig("claim", "--wait", "2", "--interval", "1", env=empty.env("worker", "ann"))
    elapsed = time.time() - start
    assert r.returncode == 3
    assert 1.5 <= elapsed < 15


def test_e324_the_raw_answer(live_board, run_fig):
    """E-324: --json prints the board's answer; {"target": null, "in_progress": 0} and exit 3 when nothing."""
    live = live_board()
    assert live.publish().status_code == 200
    r = run_fig("claim", "--json", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    body = json.loads(r.stdout)
    assert isinstance(body, dict)
    assert {"target", "packet", "reminder", "feedback"} <= set(body)

    fresh = live_board()
    r = run_fig("claim", "--json", env=fresh.env("worker", "ann"))
    assert r.returncode == 3
    assert json.loads(r.stdout) == {"target": None, "in_progress": 0}


def _tests_verified_and_c1_build_claimed(live):
    assert live.publish().status_code == 200
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        live.verify("ann", t)
    r = live.claim("oz", "C-1.build")
    assert r.status_code == 200 and r.json()["target"]["id"] == "C-1.build", r.text


def test_e325_nothing_yet_or_nothing_at_all(live_board, run_fig):
    """E-325: one target in progress, then nothing at all once it is verified."""
    live = live_board()
    _tests_verified_and_c1_build_claimed(live)

    r = run_fig("claim", env=live.env("worker", "amy"))
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim yet: 1 target in progress"

    r = live.submit("oz", "C-1.build")
    assert r.status_code == 200, r.text
    assert live.verdict(r.json()["submission"]["id"], "pass").status_code == 200

    r = run_fig("claim", env=live.env("worker", "amy"))
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim"


def test_c302_several_targets_in_progress(live_board, run_fig):
    """C-302: with N > 1 targets in progress the line is plural."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    live.hand_in("oz", "C-2.test")
    assert live.claim("gem", "S-1.test").status_code == 200

    r = run_fig("claim", env=live.env("worker", "amy"))
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim yet: 3 targets in progress"


def test_c302_json_when_nothing_is_claimable_yet(live_board, run_fig):
    """C-302: with --json the board's answer is printed unchanged instead of the line."""
    live = live_board()
    _tests_verified_and_c1_build_claimed(live)
    r = run_fig("claim", "--json", env=live.env("worker", "amy"))
    assert r.returncode == 3
    assert json.loads(r.stdout) == {"target": None, "in_progress": 1}


def test_c302_wait_line_follows_the_last_answer(live_board, run_fig):
    """C-302: after --wait runs out, the line follows the board's last answer."""
    live = live_board()
    _tests_verified_and_c1_build_claimed(live)

    r = run_fig("claim", "--wait", "2", "--interval", "1", env=live.env("worker", "amy"))
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim yet: 1 target in progress"

    def finish_c1_build():
        r = live.submit("oz", "C-1.build")
        assert r.status_code == 200, r.text
        assert live.verdict(r.json()["submission"]["id"], "pass").status_code == 200

    timer = threading.Timer(1, finish_c1_build)
    timer.start()
    try:
        r = run_fig("claim", "--wait", "5", "--interval", "1", env=live.env("worker", "amy"))
    finally:
        timer.join()
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing to claim"
