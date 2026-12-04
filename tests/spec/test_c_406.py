"""C-406: one judge for every project (E-439 .. E-442, E-450).

"The project `cafe`" is made by the owner (`POST /api/projects`); a project's
`repo` is set with `PATCH /api/projects/<ID>`. "Two shop repositories" are two
shop repositories given to the board as `file://` addresses.
"""
from conftest import GOOD_COMMIT, VENDORS

PASSING_C1 = "# E-1 E-2\n\n\ndef test_c1():\n    assert True\n"
TOML = '[judge]\ntest_dir = "tests/spec"\n'


def shop_repo(git_repo, name):
    repo = git_repo(name)
    repo.write("fig.toml", TOML)
    repo.write("tests/spec/test_c_1.py", PASSING_C1)
    return repo, repo.commit("tests for C-1")


def file_url(repo) -> str:
    return repo.path.resolve().as_uri()


def make_cafe(live, repo_url):
    r = live.post("owner", "/api/projects", {"id": "cafe", "repo": repo_url})
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def set_repo(live, project, repo_url):
    r = live.http.patch(f"/api/projects/{project}", headers=live.headers("owner"), json={"repo": repo_url})
    assert r.status_code == 200, r.text


def hand_in(live, token, worker, target, commit) -> int:
    r = live.post(token, "/api/claims", {"worker": worker, "vendor": VENDORS[worker], "target": target})
    assert r.status_code == 200, r.text
    r = live.post(token, "/api/submissions", {"worker": worker, "target": target, "commit": commit})
    assert r.status_code == 200, r.text
    return r.json()["submission"]["id"]


def state(live, target, project=None):
    r = live.get("owner", "/api/targets", {"project": project} if project else None)
    assert r.status_code == 200, r.text
    return {t["id"]: t for t in r.json()["targets"]}[target]


def queue_ids(live):
    r = live.get("runner", "/api/judge/queue")
    assert r.status_code == 200, r.text
    return [e["submission"] for e in r.json()["queue"]]


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def test_e439_one_judge_for_two_projects(run_fig, live_board, git_repo, tmp_path):
    """E-439: each entry is judged in a clone W/<project> of its project's repo."""
    live = live_board()
    main_repo, main_commit = shop_repo(git_repo, "shop-main")
    cafe_repo, cafe_commit = shop_repo(git_repo, "shop-cafe")
    set_repo(live, "main", file_url(main_repo))
    cafe = make_cafe(live, file_url(cafe_repo))
    assert live.publish().status_code == 200
    assert live.publish(role=cafe["author"]).status_code == 200
    hand_in(live, "worker", "ann", "C-1.test", main_commit)
    hand_in(live, cafe["worker"], "oz", "C-1.test", cafe_commit)

    work = tmp_path / "W"
    work.mkdir()
    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-1.test PASS", "C-1.test PASS"]
    assert (work / "main" / ".git").exists()
    assert (work / "cafe" / ".git").exists()
    assert state(live, "C-1.test")["state"] == "verified"
    assert state(live, "C-1.test", "cafe")["state"] == "verified"
    assert queue_ids(live) == []


def test_c406_later_entries_reuse_the_clone(run_fig, live_board, git_repo, tmp_path):
    """C-406: a project's clone is reused for later entries, fetching commits it lacks."""
    live = live_board()
    repo, first = shop_repo(git_repo, "shop-main")
    set_repo(live, "main", file_url(repo))
    assert live.publish().status_code == 200
    hand_in(live, "worker", "ann", "C-1.test", first)
    work = tmp_path / "W"
    work.mkdir()
    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))
    assert lines(proc) == ["C-1.test PASS"], proc.stdout + proc.stderr
    marker = work / "main" / "kept-by-the-judge"
    marker.write_text("x", encoding="utf-8")

    repo.write("tests/spec/test_c_2.py", "# E-3\n\n\ndef test_c2():\n    assert True\n")
    second = repo.commit("tests for C-2")
    hand_in(live, "worker", "oz", "C-2.test", second)
    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))
    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-2.test PASS"]
    assert marker.exists()


def test_e440_a_project_without_a_repository(run_fig, live_board, tmp_path):
    """E-440: an entry whose project has no repo fails with NO_REPO."""
    live = live_board()
    assert live.publish().status_code == 200
    live.hand_in("ann", "C-1.test")
    work = tmp_path / "W"
    work.mkdir()
    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))
    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-1.test FAIL NO_REPO"]
    assert state(live, "C-1.test")["last_report"].startswith("NO_REPO")


def test_e441_a_repository_that_cannot_be_cloned_is_tried_again_later(run_fig, live_board, tmp_path):
    """E-441: a failed clone is reported on stderr, leaves nothing behind and keeps the entry queued."""
    live = live_board()
    cafe = make_cafe(live, "file:///nowhere/cafe")
    assert live.publish(role=cafe["author"]).status_code == 200
    sub = hand_in(live, cafe["worker"], "oz", "C-1.test", GOOD_COMMIT)
    work = tmp_path / "W"
    work.mkdir()

    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))

    assert "clone failed: file:///nowhere/cafe, retrying" in proc.stderr
    assert not (work / "cafe").exists()
    assert queue_ids(live) == [sub]
    assert state(live, "C-1.test", "cafe")["state"] == "submitted"
    assert "C-1.test" not in proc.stdout


def test_c406_a_failed_clone_does_not_stop_the_next_entry(run_fig, live_board, git_repo, tmp_path):
    """C-406: after a failed clone the judge goes on with the next entry."""
    live = live_board()
    main_repo, main_commit = shop_repo(git_repo, "shop-main")
    cafe = make_cafe(live, "file:///nowhere/cafe")
    set_repo(live, "main", file_url(main_repo))
    assert live.publish().status_code == 200
    assert live.publish(role=cafe["author"]).status_code == 200
    stuck = hand_in(live, cafe["worker"], "oz", "C-1.test", GOOD_COMMIT)
    hand_in(live, "worker", "ann", "C-1.test", main_commit)
    work = tmp_path / "W"
    work.mkdir()

    proc = run_fig("judge", "--workdir", work, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-1.test PASS"]
    assert state(live, "C-1.test")["state"] == "verified"
    assert queue_ids(live) == [stuck]


def test_e442_one_way_to_say_where_the_repository_is(run_fig, live_board, git_repo, tmp_path):
    """E-442: --workdir with --repo, or with --source, is a usage error."""
    live = live_board()
    repo, _ = shop_repo(git_repo, "shop")
    work = tmp_path / "W"
    work.mkdir()
    proc = run_fig("judge", "--workdir", work, "--repo", repo.path, "--once", env=live.env("runner"))
    assert proc.returncode == 2
    assert proc.stderr.strip()
    proc = run_fig("judge", "--workdir", work, "--source", repo.path, "--once", env=live.env("runner"))
    assert proc.returncode == 2
    assert proc.stderr.strip()


def test_e450_a_judge_for_one_repository_judges_the_first_project_only(run_fig, live_board, git_repo):
    """E-450: `--repo` judges only the first project's entries and leaves the others queued."""
    live = live_board()
    repo, commit = shop_repo(git_repo, "shop")
    cafe = make_cafe(live, "https://github.com/acme/cafe")
    assert live.publish().status_code == 200
    assert live.publish(role=cafe["author"]).status_code == 200
    hand_in(live, "worker", "ann", "C-1.test", commit)
    cafe_sub = hand_in(live, cafe["worker"], "oz", "C-1.test", commit)

    proc = run_fig("judge", "--repo", repo.path, "--once", env=live.env("runner"))

    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["C-1.test PASS"]
    assert state(live, "C-1.test")["state"] == "verified"
    assert state(live, "C-1.test", "cafe")["state"] == "submitted"
    assert queue_ids(live) == [cafe_sub]
