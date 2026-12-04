"""C-221: what the launcher should start (E-722 .. E-724).

The board is given a `launcher` token next to the four of the board examples.
"The project `cafe`" is made by the owner with `repo` https://github.com/acme/cafe;
`launch` and `repo` are changed with `PATCH /api/projects/<ID>`.
"""
from conftest import GOOD_COMMIT, VENDORS

LAUNCHER = "tok-launcher"
CAFE_REPO = "https://github.com/acme/cafe"


def launcher_board(board, tokens):
    tokens["launcher"] = LAUNCHER
    return board()


def make_cafe(api, repo=CAFE_REPO) -> dict:
    body = {"id": "cafe"}
    if repo is not None:
        body["repo"] = repo
    r = api.post("owner", "/api/projects", body)
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def change(api, project, **fields):
    r = api.http.patch(f"/api/projects/{project}", headers=api.headers("owner"), json=fields)
    assert r.status_code == 200, r.text


def connect(api, *names):
    for name in names:
        r = api.http.put(f"/api/connections/{name}", headers=api.headers("owner"), json={"value": f"secret-{name}"})
        assert r.status_code == 200, r.text


def launch(api) -> dict:
    r = api.get(LAUNCHER, "/api/launch")
    assert r.status_code == 200, r.text
    return r.json()


def vendors(answer, project) -> dict:
    for p in answer["projects"]:
        if p["project"] == project:
            return {v["vendor"]: v for v in p["vendors"]}
    raise AssertionError(f"{project} is not listed: {answer}")


def start_session(api, project, vendor, hours=None):
    body = {"project": project, "vendor": vendor}
    if hours is not None:
        body["hours"] = hours
    r = api.post(LAUNCHER, "/api/sessions", body)
    assert r.status_code == 201, r.text
    return r.json()["session"]


def verify_in(api, token, worker, target):
    r = api.post(token, "/api/claims", {"worker": worker, "vendor": VENDORS[worker], "target": target})
    assert r.status_code == 200, r.text
    r = api.post(token, "/api/submissions", {"worker": worker, "target": target, "commit": GOOD_COMMIT})
    assert r.status_code == 200, r.text
    slug = target.split(".")[0].lower().replace("-", "_")
    r = api.verdict(r.json()["submission"]["id"], "pass", locks={f"tests/spec/test_{slug}.py": "f" * 40})
    assert r.status_code == 200, r.text


def test_e722_what_there_is_to_start(board, tokens):
    """E-722: only projects with launch true are listed, with the vendors whose connection is set."""
    api = launcher_board(board, tokens)
    cafe = make_cafe(api)
    assert api.publish().status_code == 200
    assert api.publish(role=cafe["author"]).status_code == 200
    change(api, "cafe", launch=True)
    connect(api, "claude")

    answer = launch(api)
    assert [p["project"] for p in answer["projects"]] == ["cafe"]
    p = answer["projects"][0]
    assert p["repo"] == CAFE_REPO
    assert p["branch"] == "main"
    assert p["vendors"] == [{"vendor": "anthropic", "claimable": 3, "running": 0}]


def test_e723_what_a_vendor_could_claim_follows_the_claim_rule(board, tokens):
    """E-723: the vendor that wrote C-1's tests cannot claim C-1.build; a started session is running."""
    api = launcher_board(board, tokens)
    cafe = make_cafe(api)
    change(api, "cafe", launch=True)
    assert api.publish(role=cafe["author"]).status_code == 200
    verify_in(api, cafe["worker"], "ann", "C-1.test")
    connect(api, "claude", "codex")

    answer = launch(api)
    p = answer["projects"][0]
    assert [v["vendor"] for v in p["vendors"]] == ["anthropic", "openai"]
    v = vendors(answer, "cafe")
    assert (v["anthropic"]["claimable"], v["openai"]["claimable"]) == (2, 3)
    assert (v["anthropic"]["running"], v["openai"]["running"]) == (0, 0)

    start_session(api, "cafe", "anthropic")
    v = vendors(launch(api), "cafe")
    assert v["anthropic"]["running"] == 1
    assert v["openai"]["running"] == 0


def test_e724_a_project_without_a_repository_is_not_listed(board, tokens):
    """E-724: launch true but repo null is not listed."""
    api = launcher_board(board, tokens)
    make_cafe(api, repo=None)
    change(api, "cafe", launch=True)
    connect(api, "claude")
    assert launch(api) == {"projects": []}


def test_c221_projects_in_order_of_creation_and_no_vendors(board, tokens):
    """C-221: listed projects come in order of creation; with no connection set, vendors is empty."""
    api = launcher_board(board, tokens)
    make_cafe(api)
    change(api, "cafe", launch=True)
    change(api, "main", launch=True, repo="https://github.com/acme/shop")

    answer = launch(api)
    assert [p["project"] for p in answer["projects"]] == ["main", "cafe"]
    assert all(p["vendors"] == [] for p in answer["projects"])

    connect(api, "codex")
    answer = launch(api)
    for p in answer["projects"]:
        assert [v["vendor"] for v in p["vendors"]] == ["openai"]
        # No spec is published: nothing is claimable.
        assert p["vendors"][0]["claimable"] == 0


def test_c221_running_counts_only_sessions_still_running(board, tokens, clock):
    """C-221 / EN-213: an ended session and one whose time is up are not running."""
    api = launcher_board(board, tokens)
    cafe = make_cafe(api)
    change(api, "cafe", launch=True)
    assert api.publish(role=cafe["author"]).status_code == 200
    connect(api, "claude")

    short = start_session(api, "cafe", "anthropic", hours=1)
    ended = start_session(api, "cafe", "anthropic", hours=3)
    start_session(api, "cafe", "anthropic", hours=3)
    assert vendors(launch(api), "cafe")["anthropic"]["running"] == 3

    r = api.post(LAUNCHER, f"/api/sessions/{ended['id']}/end", {"exit_code": 0, "tail": None})
    assert r.status_code == 200, r.text
    assert vendors(launch(api), "cafe")["anthropic"]["running"] == 2

    clock.advance(minutes=61)
    assert short["id"] != ended["id"]
    assert vendors(launch(api), "cafe")["anthropic"]["running"] == 1


def test_c221_claimable_counts_what_a_new_worker_could_claim(board, tokens):
    """C-221: claimable counts ready targets only; claimed ones are not counted."""
    api = launcher_board(board, tokens)
    cafe = make_cafe(api)
    change(api, "cafe", launch=True)
    assert api.publish(role=cafe["author"]).status_code == 200
    connect(api, "claude", "codex")

    r = api.post(cafe["worker"], "/api/claims", {"worker": "gem", "vendor": "google", "target": "C-1.test"})
    assert r.status_code == 200, r.text
    v = vendors(launch(api), "cafe")
    assert (v["anthropic"]["claimable"], v["openai"]["claimable"]) == (2, 2)


def test_c221_only_the_launcher_reads_it(board, tokens):
    """C-221: the role is launcher only."""
    api = launcher_board(board, tokens)
    for role in ("owner", "author", "worker", "runner"):
        r = api.get(role, "/api/launch")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
    r = api.get(None, "/api/launch")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")
