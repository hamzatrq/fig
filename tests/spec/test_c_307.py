"""C-307: fig init."""
import os
import stat

from conftest import free_port


def _cfg(tmp_path, name="settings.env"):
    return tmp_path / "cfgdir" / name


def _mode(path):
    return stat.S_IMODE(os.stat(path).st_mode)


def _lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def test_e370_saving_the_settings_once(live_board, run_fig, tmp_path):
    """E-370: init prints saved <path>, file is 0600, claim with only FIG_CONFIG works."""
    live = live_board()
    assert live.publish().status_code == 200
    cfg = _cfg(tmp_path)
    cfg.parent.mkdir()
    assert not cfg.exists()
    r = run_fig("init", "--url", live.url, "--token", live.tokens["worker"],
                "--worker", "ann", "--vendor", "anthropic", env={"FIG_CONFIG": str(cfg)})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == f"saved {cfg}"
    assert cfg.exists()
    assert _mode(cfg) == 0o600
    r = run_fig("claim", env={"FIG_CONFIG": str(cfg)})
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0].startswith("# C-1.test")
    t = live.target("C-1.test")
    assert t["state"] == "claimed" and t["worker"] == "ann"


def test_e371_the_environment_wins_over_the_file(live_board, run_fig, tmp_path):
    """E-371: FIG_WORKER and FIG_VENDOR in the environment beat the saved file."""
    live = live_board()
    assert live.publish().status_code == 200
    cfg = _cfg(tmp_path)
    cfg.parent.mkdir()
    r = run_fig("init", "--url", live.url, "--token", live.tokens["worker"],
                "--worker", "ann", "--vendor", "anthropic", env={"FIG_CONFIG": str(cfg)})
    assert r.returncode == 0, r.stderr
    r = run_fig("claim", env={"FIG_CONFIG": str(cfg), "FIG_WORKER": "oz", "FIG_VENDOR": "openai"})
    assert r.returncode == 0, r.stderr
    t = live.target("C-1.test")
    assert t["state"] == "claimed" and t["worker"] == "oz"


def test_e372_nothing_is_saved_when_the_board_says_no(live_board, run_fig, tmp_path):
    """E-372: wrong token exits 1, unreachable address exits 2, no file written."""
    live = live_board()
    cfg = _cfg(tmp_path)
    cfg.parent.mkdir()
    env = {"FIG_CONFIG": str(cfg)}
    r = run_fig("init", "--url", live.url, "--token", "wrong", env=env)
    assert r.returncode == 1
    assert r.stderr.startswith("error: UNAUTHORIZED:"), r.stderr
    assert not cfg.exists()
    dead = f"http://127.0.0.1:{free_port()}"
    r = run_fig("init", "--url", dead, "--token", live.tokens["worker"], env=env)
    assert r.returncode == 2
    assert not cfg.exists()


def test_e373_the_default_settings_file_is_in_the_home_directory(live_board, run_fig, tmp_path):
    """E-373: without FIG_CONFIG the file is <HOME>/.fig.env."""
    live = live_board()
    home = tmp_path / "home"
    home.mkdir()
    r = run_fig("init", "--url", live.url, "--token", live.tokens["worker"], env={"HOME": str(home)})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == f"saved {home}/.fig.env"
    assert (home / ".fig.env").is_file()


def test_c307_file_has_name_value_lines_and_replaces_the_whole_file(live_board, run_fig, tmp_path):
    """C-307: one NAME=value line per given value; the whole file is replaced."""
    live = live_board()
    cfg = _cfg(tmp_path)
    cfg.parent.mkdir()
    env = {"FIG_CONFIG": str(cfg)}
    r = run_fig("init", "--url", live.url, "--token", live.tokens["worker"],
                "--worker", "ann", "--vendor", "anthropic", env=env)
    assert r.returncode == 0, r.stderr
    lines = _lines(cfg)
    assert f"FIG_BOARD_URL={live.url}" in lines
    assert f"FIG_TOKEN={live.tokens['worker']}" in lines
    assert "FIG_WORKER=ann" in lines
    assert "FIG_VENDOR=anthropic" in lines
    r = run_fig("init", "--url", live.url, "--token", live.tokens["worker"], env=env)
    assert r.returncode == 0, r.stderr
    lines = _lines(cfg)
    assert f"FIG_BOARD_URL={live.url}" in lines
    assert not any(line.startswith(("FIG_WORKER", "FIG_VENDOR")) for line in lines)
    assert _mode(cfg) == 0o600
