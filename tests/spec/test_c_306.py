"""C-306: fig status."""
import json


def test_e360_the_status_of_a_published_spec(live_board, run_fig):
    """E-360: summary line, journey line, item line, no J-3."""
    live = live_board()
    assert live.publish(revision="r1").status_code == 200
    r = run_fig("status", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "r1: 0 of 3 items verified, 0 cards open, questions 0/20"
    assert "J-1 Shopper places an order: 0/2" in lines
    assert "  C-1 test=ready build=blocked" in lines
    assert not any(line.startswith("J-3") for line in lines)


def test_e361_status_before_a_spec_and_as_json(live_board, run_fig):
    """E-361: `no spec published`, and JSON with revision null."""
    live = live_board()
    r = run_fig("status", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "no spec published"
    r = run_fig("status", "--json", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["revision"] is None
