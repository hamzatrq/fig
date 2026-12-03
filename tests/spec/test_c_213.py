"""C-213: command: start the board."""
import httpx

from conftest import free_port, wait_for_http

TOK = {
    "FIG_OWNER_TOKEN": "t-owner",
    "FIG_AUTHOR_TOKEN": "t-author",
    "FIG_WORKER_TOKEN": "t-worker",
    "FIG_RUNNER_TOKEN": "t-runner",
}


def stop(proc):
    proc.terminate()
    proc.wait(timeout=10)


def test_e305_starts_from_environment(start_fig, tmp_path):
    """E-305: the board starts from its environment."""
    db = tmp_path / "data" / "fig.db"
    db.parent.mkdir()
    port = free_port()
    proc = start_fig("board", "serve", "--port", port, env={**TOK, "FIG_DB": str(db)})
    url = f"http://127.0.0.1:{port}"
    wait_for_http(url + "/healthz")
    assert httpx.get(url + "/healthz").status_code == 200
    r = httpx.get(url + "/api/status", headers={"Authorization": "Bearer t-owner"})
    assert r.status_code == 200
    stop(proc)


def test_e306_missing_token_stops_start(run_fig, tmp_path):
    """E-306: a missing token stops the start."""
    env = {k: v for k, v in TOK.items() if k != "FIG_RUNNER_TOKEN"}
    env["FIG_DB"] = str(tmp_path / "fig.db")
    r = run_fig("board", "serve", "--port", free_port(), env=env, timeout=30)
    assert r.returncode == 2
    assert "FIG_RUNNER_TOKEN" in r.stderr


def test_c213_equal_tokens_stop_start(run_fig, tmp_path):
    """C-213: two equal tokens stop the start with exit code 2."""
    env = {**TOK, "FIG_RUNNER_TOKEN": TOK["FIG_WORKER_TOKEN"], "FIG_DB": str(tmp_path / "fig.db")}
    r = run_fig("board", "serve", "--port", free_port(), env=env, timeout=30)
    assert r.returncode == 2


def test_e307_state_survives_restart(start_fig, tmp_path, sample_files):
    """E-307: state survives a restart."""
    env = {**TOK, "FIG_DB": str(tmp_path / "fig.db")}
    port = free_port()
    proc = start_fig("board", "serve", "--port", port, env=env)
    url = f"http://127.0.0.1:{port}"
    wait_for_http(url + "/healthz")
    r = httpx.post(url + "/api/spec", headers={"Authorization": "Bearer t-author"},
                   json={"revision": "r1", "files": sample_files}, timeout=30)
    assert r.status_code == 200, r.text
    stop(proc)

    port2 = free_port()
    proc2 = start_fig("board", "serve", "--port", port2, env=env)
    url2 = f"http://127.0.0.1:{port2}"
    wait_for_http(url2 + "/healthz")
    hdr = {"Authorization": "Bearer t-owner"}
    s = httpx.get(url2 + "/api/status", headers=hdr).json()
    assert s["revision"] == "r1"
    t = httpx.get(url2 + "/api/targets", headers=hdr).json()["targets"]
    assert len(t) == 6
    stop(proc2)
