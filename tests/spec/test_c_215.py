"""C-215: make and list projects (E-701 .. E-703)."""
import json
import re

TOKEN = re.compile(r"fig_[a-z0-9]{40}")


def make(api, role="owner", **fields):
    return api.post(role, "/api/projects", fields)


def project_ids(api, role="owner"):
    r = api.get(role, "/api/projects")
    assert r.status_code == 200, r.text
    return [p["id"] for p in r.json()["projects"]]


def test_e701_making_a_project_gives_its_tokens_once(board, clock):
    """E-701: making a project answers 201 with the project and its three tokens."""
    api = board()
    r = make(api, id="cafe", repo="https://github.com/acme/cafe")
    assert r.status_code == 201, r.text
    body = r.json()
    p = body["project"]
    assert p["id"] == "cafe"
    assert p["name"] == "cafe"
    assert p["repo"] == "https://github.com/acme/cafe"
    assert p["branch"] == "main"
    assert p["delegate"] is False
    assert p["launch"] is False
    assert p["created_at"] == clock.iso()

    tokens = body["tokens"]
    assert set(tokens) == {"author", "worker", "overseer"}
    for role, token in tokens.items():
        assert TOKEN.fullmatch(token), (role, token)
    assert len(set(tokens.values())) == 3

    assert project_ids(api) == ["main", "cafe"]


def test_c215_tokens_are_shown_only_when_made(board):
    """C-215 / EN-210: the tokens appear in the answer that made them and nowhere in the list."""
    api = board()
    r = make(api, id="cafe", repo="https://github.com/acme/cafe")
    assert r.status_code == 201, r.text
    tokens = r.json()["tokens"].values()
    listing = api.get("owner", "/api/projects")
    assert listing.status_code == 200
    text = json.dumps(listing.json())
    for token in tokens:
        assert token not in text


def test_e702_projects_that_are_refused(board):
    """E-702: a taken ID is 409 PROJECT_EXISTS; IDs and repos of the wrong form are 400."""
    api = board()
    assert make(api, id="cafe", repo="https://github.com/acme/cafe").status_code == 201

    r = make(api, id="cafe")
    assert (r.status_code, r.json()["error"]) == (409, "PROJECT_EXISTS")
    for fields in ({"id": "Cafe"}, {"id": "x"}, {"id": "shop", "repo": "git@github.com:acme/shop.git"}):
        r = make(api, **fields)
        assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST"), (fields, r.text)

    assert project_ids(api) == ["main", "cafe"]


def test_e703_a_project_token_sees_its_own_project_only(board):
    """E-703: cafe's worker token lists only cafe and may not make a project."""
    api = board()
    r = make(api, id="cafe", repo="https://github.com/acme/cafe")
    assert r.status_code == 201, r.text
    cafe_worker = r.json()["tokens"]["worker"]

    assert project_ids(api, role=cafe_worker) == ["cafe"]
    r = make(api, role=cafe_worker, id="tea")
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    assert project_ids(api) == ["main", "cafe"]


def test_c215_fields_given_are_kept(board):
    """C-215: name, repo and branch given in the request are the project's."""
    api = board()
    r = make(api, id="tea-2", name="Tea shop", repo="file:///srv/tea", branch="build/v1")
    assert r.status_code == 201, r.text
    p = r.json()["project"]
    assert (p["id"], p["name"], p["repo"], p["branch"]) == ("tea-2", "Tea shop", "file:///srv/tea", "build/v1")

    r = make(api, id="juice")
    assert r.status_code == 201, r.text
    p = r.json()["project"]
    assert p["name"] == "juice"
    assert p["repo"] is None
    assert p["branch"] == "main"

    r = make(api, id="soda", repo="http://git.example.com/soda")
    assert r.status_code == 201, r.text
    assert project_ids(api) == ["main", "tea-2", "juice", "soda"]


def test_c215_id_and_name_limits(board):
    """C-215 / EN-209: id is 2-40 of a-z, 0-9 and '-', starting with a letter; name is 1-80 characters."""
    api = board()
    assert make(api, id="ab").status_code == 201
    assert make(api, id="a" * 40).status_code == 201
    assert make(api, id="n", name="x" * 80).status_code == 400  # id too short
    assert make(api, id="named", name="x" * 80).status_code == 201
    for fields in (
        {"id": "a" * 41},
        {"id": "1cafe"},
        {"id": "-cafe"},
        {"id": "ca_fe"},
        {"id": "ca fe"},
        {"id": "longname", "name": "x" * 81},
        {"id": "emptyname", "name": ""},
        {"id": "badrepo", "repo": "ftp://example.com/x"},
        {"name": "no id"},
    ):
        r = make(api, **fields)
        assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST"), (fields, r.text)
    assert project_ids(api) == ["main", "ab", "a" * 40, "named"]


def test_c215_only_the_owner_makes_projects(board):
    """C-215: making a project is for the owner role only; no token is 401."""
    api = board()
    for role in ("author", "worker", "runner"):
        r = make(api, role=role, id=f"by-{role}")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
    r = make(api, role=None, id="anon")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")
    assert project_ids(api) == ["main"]


def test_c215_every_role_lists_projects(board):
    """C-215: board-wide tokens list every project in order of creation; project tokens their own."""
    api = board()
    r = make(api, id="cafe")
    assert r.status_code == 201, r.text
    cafe = r.json()["tokens"]
    assert make(api, id="tea").status_code == 201

    assert project_ids(api, "owner") == ["main", "cafe", "tea"]
    assert project_ids(api, "runner") == ["main", "cafe", "tea"]
    # The author and worker tokens set in the board's environment belong to the first project.
    assert project_ids(api, "author") == ["main"]
    assert project_ids(api, "worker") == ["main"]
    for role in ("author", "worker", "overseer"):
        assert project_ids(api, cafe[role]) == ["cafe"], role
    r = api.get(None, "/api/projects")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")


def test_c215_body_must_be_a_json_object(board):
    """C-215 / EN-205: a body that is not a JSON object is 400 BAD_REQUEST."""
    api = board()
    r = api.post("owner", "/api/projects", content=b'["cafe"]')
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    r = api.post("owner", "/api/projects", {"id": 7})
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    assert project_ids(api) == ["main"]
