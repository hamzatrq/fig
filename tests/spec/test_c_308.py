"""C-308: fig whoami."""
import re


def _cfg(tmp_path):
    return str(tmp_path / "no-such-settings.env")


def _env(live, tmp_path, **extra):
    return {**live.env("worker", "ann"), "FIG_CONFIG": _cfg(tmp_path), **extra}


def test_e380_a_session_holding_a_target_is_reminded_of_it(live_board, run_fig, tmp_path):
    """E-380: header lines, reminder, and the packet only with --packet."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = run_fig("whoami", env=_env(live, tmp_path))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == f"worker ann (anthropic) at {live.url}"
    assert lines[1] == "# C-1.test (test) attempt 1 of 3, state claimed"
    assert r.stdout.count("C-1.test") >= 2
    assert not any(line.startswith("# Packet") for line in lines)
    r = run_fig("whoami", "--packet", env=_env(live, tmp_path))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == f"worker ann (anthropic) at {live.url}"
    assert lines[1] == "# C-1.test (test) attempt 1 of 3, state claimed"
    assert any(re.fullmatch(r"# Packet C-1 \(\d+ words\)", line) for line in lines), r.stdout


def test_e381_a_session_holding_nothing_is_not_given_work(live_board, run_fig, tmp_path):
    """E-381: prints who and the reminder to claim; claims nothing."""
    live = live_board()
    assert live.publish().status_code == 200
    r = run_fig("whoami", env=_env(live, tmp_path))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert f"worker ann (anthropic) at {live.url}" in lines
    assert "holding nothing: run fig claim" in lines
    assert not [t for t in live.targets() if t["state"] == "claimed"]


def test_e382_a_session_waiting_for_the_owner_is_told_how_to_wait(live_board, run_fig, tmp_path):
    """E-382: waiting state line and the ask --card line with the card ID."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = live.ask("ann", target="C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    card = r.json()["card"]["id"]
    assert live.target("C-1.test")["state"] == "waiting"
    r = run_fig("whoami", env=_env(live, tmp_path))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert "# C-1.test (test) attempt 1 of 3, state waiting" in lines
    assert f"waiting for the owner: fig ask --card {card} --wait 900" in lines


def test_e383_as_a_hook_it_never_gets_in_the_way(live_board, run_fig, tmp_path):
    """E-383: --hook is silent without config, reports an unreachable board, exit 0; missing worker exits 2."""
    live = live_board()
    assert live.publish().status_code == 200
    r = run_fig("whoami", "--hook", env={"FIG_CONFIG": _cfg(tmp_path)})
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""

    env = _env(live, tmp_path)
    live.stop()
    r = run_fig("whoami", "--hook", env=env)
    assert r.returncode == 0, r.stderr
    assert f"fig: cannot reach the board at {live.url}" in r.stdout.splitlines()

    env = {"FIG_BOARD_URL": live.url, "FIG_TOKEN": live.tokens["worker"],
           "FIG_VENDOR": "anthropic", "FIG_CONFIG": _cfg(tmp_path)}
    r = run_fig("whoami", env=env)
    assert r.returncode == 2
    assert "error: CONFIG: FIG_WORKER is not set" in r.stderr
