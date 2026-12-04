"""C-213: command: start the board."""
import shutil
from pathlib import Path

import httpx

from conftest import TOKENS, free_port, wait_for_http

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


# ---- projects (E-704, E-705) and the launcher token (E-706) -----------------

FIXTURE_DB = Path(__file__).resolve().parents[1] / "fixtures" / "before-projects.db"


def serve(start_fig, env):
    port = free_port()
    proc = start_fig("board", "serve", "--port", port, env=env)
    url = f"http://127.0.0.1:{port}"
    wait_for_http(url + "/healthz")
    return proc, url


def test_e704_the_board_makes_its_first_project(start_fig, tmp_path):
    """E-704: on an empty database the board makes the project named by FIG_PROJECT."""
    db = tmp_path / "empty" / "fig.db"
    db.parent.mkdir()
    proc, url = serve(start_fig, {**TOK, "FIG_DB": str(db), "FIG_PROJECT": "shop"})
    r = httpx.get(url + "/api/projects", headers={"Authorization": "Bearer t-owner"}, timeout=30)
    assert r.status_code == 200, r.text
    projects = r.json()["projects"]
    assert len(projects) == 1
    assert projects[0]["id"] == "shop"
    assert projects[0]["name"] == "shop"
    assert projects[0]["repo"] is None
    worker = {"Authorization": "Bearer t-worker"}
    assert httpx.get(url + "/api/status", headers=worker, timeout=30).status_code == 200
    r = httpx.get(url + "/api/status", headers=worker, params={"project": "shop"}, timeout=30)
    assert r.status_code == 200, r.text
    stop(proc)


def test_c213_first_project_defaults_to_main(start_fig, tmp_path):
    """C-213: without FIG_PROJECT the first project is `main`."""
    proc, url = serve(start_fig, {**TOK, "FIG_DB": str(tmp_path / "fig.db")})
    r = httpx.get(url + "/api/projects", headers={"Authorization": "Bearer t-owner"}, timeout=30)
    assert r.status_code == 200, r.text
    assert [p["id"] for p in r.json()["projects"]] == ["main"]
    stop(proc)


def test_e705_a_board_from_before_projects_keeps_its_work(start_fig, tmp_path):
    """E-705: a database written before projects existed becomes the project `main`."""
    db = tmp_path / "old" / "fig.db"
    db.parent.mkdir()
    shutil.copyfile(FIXTURE_DB, db)
    env = {
        "FIG_OWNER_TOKEN": TOKENS["owner"],
        "FIG_AUTHOR_TOKEN": TOKENS["author"],
        "FIG_WORKER_TOKEN": TOKENS["worker"],
        "FIG_RUNNER_TOKEN": TOKENS["runner"],
        "FIG_DB": str(db),
    }
    proc, url = serve(start_fig, env)
    owner = {"Authorization": f"Bearer {TOKENS['owner']}"}
    r = httpx.get(url + "/api/projects", headers=owner, timeout=30)
    assert r.status_code == 200, r.text
    assert [p["id"] for p in r.json()["projects"]] == ["main"]
    s = httpx.get(url + "/api/status", headers=owner, timeout=30).json()
    assert s["revision"] == "r1"
    targets = httpx.get(url + "/api/targets", headers=owner, timeout=30).json()["targets"]
    states = {t["id"]: t["state"] for t in targets}
    assert states["C-1.test"] == "verified"
    stop(proc)


def test_e706_a_launcher_token_that_equals_another_stops_the_start(run_fig, tmp_path):
    """E-706: FIG_LAUNCHER_TOKEN equal to another token stops the start."""
    for other in TOK:
        env = {**TOK, "FIG_LAUNCHER_TOKEN": TOK[other], "FIG_DB": str(tmp_path / "fig.db")}
        r = run_fig("board", "serve", "--port", free_port(), env=env, timeout=30)
        assert r.returncode == 2, (other, r.stderr)
        assert "FIG_LAUNCHER_TOKEN" in r.stderr, (other, r.stderr)


def test_c213_a_distinct_launcher_token_is_accepted(start_fig, tmp_path):
    """C-213: a launcher token different from the other four lets the board start."""
    env = {**TOK, "FIG_LAUNCHER_TOKEN": "t-launcher", "FIG_DB": str(tmp_path / "fig.db")}
    proc, url = serve(start_fig, env)
    assert httpx.get(url + "/healthz", timeout=30).status_code == 200
    stop(proc)
