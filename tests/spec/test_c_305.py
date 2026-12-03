"""C-305: fig show."""


def test_e350_reading_a_buildable_item(live_board, run_fig):
    """E-350: heading, body, Examples, Used by and Tests lines."""
    live = live_board()
    assert live.publish().status_code == 200
    body = live.get("owner", "/api/items/C-1").json()["item"]["body"]
    r = run_fig("show", "C-1", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0].startswith("## C-1")
    assert body.strip() in r.stdout
    i = lines.index("Examples:")
    assert lines[i + 1].startswith("  E-1")
    assert lines[i + 2].startswith("  E-2")
    assert "Used by: C-2, S-1, E-1, E-2" in lines
    assert "Tests: ready  Build: blocked" in lines


def test_e351_reading_an_item_without_targets_and_an_unknown_item(live_board, run_fig):
    """E-351: EN-1 has no Tests line; C-99 is UNKNOWN_ITEM."""
    live = live_board()
    assert live.publish().status_code == 200
    r = run_fig("show", "EN-1", env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    assert not any(line.startswith("Tests:") for line in r.stdout.splitlines())
    r = run_fig("show", "C-99", env=live.env("worker", "ann"))
    assert r.returncode == 1
    assert r.stderr.startswith("error: UNKNOWN_ITEM:")
