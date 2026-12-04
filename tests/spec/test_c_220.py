"""C-220: connections (E-719 .. E-721).

The board is given a `launcher` token next to the four of the board examples:
the `tokens` map handed to the board names each role's secret.
"""
import json

LAUNCHER = "tok-launcher"
NAMES = ["claude", "codex", "github"]


def board_with_launcher(board, tokens):
    tokens["launcher"] = LAUNCHER
    return board()


def put(api, role, name, value):
    return api.http.put(f"/api/connections/{name}", headers=api.headers(role), json={"value": value})


def delete(api, role, name):
    return api.http.delete(f"/api/connections/{name}", headers=api.headers(role))


def listed(api, role) -> list:
    r = api.get(role, "/api/connections")
    assert r.status_code == 200, r.text
    return r.json()["connections"]


def test_e719_a_connection_is_never_shown_to_the_owner(board, tokens, clock):
    """E-719: the owner sees set/updated_at only; the launcher sees the values."""
    api = board_with_launcher(board, tokens)
    secret = "sk-ant-oat01-abc"
    owner_answers = []

    r = put(api, "owner", "claude", secret)
    assert r.status_code == 200, r.text
    owner_answers.append(r.text)
    assert r.json()["connection"] == {"name": "claude", "set": True, "updated_at": clock.iso()}

    r = api.get("owner", "/api/connections")
    owner_answers.append(r.text)
    conns = r.json()["connections"]
    assert [c["name"] for c in conns] == NAMES
    assert conns[0]["set"] is True and conns[0]["updated_at"] == clock.iso()
    for c in conns[1:]:
        assert c["set"] is False and c["updated_at"] is None
    for c in conns:
        assert "value" not in c

    for path in ("/api/status", "/api/cards", "/api/targets", "/api/projects"):
        owner_answers.append(api.get("owner", path).text)
    for text in owner_answers:
        assert secret not in text

    by_name = {c["name"]: c for c in listed(api, LAUNCHER)}
    assert list(by_name) == NAMES
    assert by_name["claude"]["value"] == secret
    assert by_name["codex"]["value"] is None
    assert by_name["github"]["value"] is None


def test_e720_removing_a_connection_and_refusals(board, tokens, clock):
    """E-720: the owner removes; the launcher may not; unknown names, empty values and project tokens are refused."""
    api = board_with_launcher(board, tokens)
    assert put(api, "owner", "claude", "sk-ant-oat01-abc").status_code == 200
    clock.advance(minutes=5)

    r = delete(api, "owner", "claude")
    assert r.status_code == 200, r.text
    assert r.json()["connection"] == {"name": "claude", "set": False, "updated_at": clock.iso()}

    answers = [
        delete(api, LAUNCHER, "codex"),
        put(api, "owner", "gitlab", "x"),
        put(api, "owner", "github", ""),
        api.get("worker", "/api/connections"),
    ]
    got = [(r.status_code, r.json()["error"]) for r in answers]
    assert got == [(403, "FORBIDDEN"), (404, "UNKNOWN_CONNECTION"), (400, "BAD_REQUEST"), (403, "FORBIDDEN")]

    by_name = {c["name"]: c for c in listed(api, LAUNCHER)}
    assert by_name["claude"]["set"] is False
    assert by_name["claude"]["value"] is None
    assert by_name["github"]["set"] is False


def test_e721_the_launcher_saves_a_refreshed_login(board, tokens, clock):
    """E-721: the launcher replaces a value and updated_at moves to the time of saving."""
    api = board_with_launcher(board, tokens)
    first = json.dumps({"tokens": 1})
    second = json.dumps({"tokens": 2})
    assert put(api, "owner", "codex", first).status_code == 200
    before = {c["name"]: c for c in listed(api, "owner")}["codex"]["updated_at"]

    clock.advance(minutes=10)
    r = put(api, LAUNCHER, "codex", second)
    assert r.status_code == 200, r.text
    assert r.json()["connection"]["value"] == second

    assert {c["name"]: c for c in listed(api, LAUNCHER)}["codex"]["value"] == second
    after = {c["name"]: c for c in listed(api, "owner")}["codex"]["updated_at"]
    assert before == "2026-12-03T10:00:00Z"
    assert after == "2026-12-03T10:10:00Z"


def test_c220_value_is_1_to_20000_characters(board, tokens):
    """C-220 / EN-212: a value longer than 20000 characters, or none, is 400 BAD_REQUEST."""
    api = board_with_launcher(board, tokens)
    r = put(api, "owner", "github", "g" * 20001)
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    r = api.http.put("/api/connections/github", headers=api.headers("owner"), json={})
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    assert {c["name"]: c for c in listed(api, "owner")}["github"]["set"] is False

    r = put(api, "owner", "github", "g" * 20000)
    assert r.status_code == 200, r.text
    assert {c["name"]: c for c in listed(api, LAUNCHER)}["github"]["value"] == "g" * 20000


def test_c220_only_owner_and_launcher(board, tokens):
    """C-220: other roles are refused with 403; no token is 401; unknown names are 404 on delete."""
    api = board_with_launcher(board, tokens)
    for role in ("author", "worker", "runner"):
        r = api.get(role, "/api/connections")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
        r = put(api, role, "claude", "x")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
        r = delete(api, role, "claude")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
    r = api.get(None, "/api/connections")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")
    r = delete(api, "owner", "gitlab")
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_CONNECTION")
    assert [c["set"] for c in listed(api, "owner")] == [False, False, False]
