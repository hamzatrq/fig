"""C-222: start and end a session (E-725 .. E-729).

The board is given a `launcher` token next to the four of the board examples.
"The project `cafe`" is made by the owner with `repo` https://github.com/acme/cafe.
"""
import re
from datetime import datetime, timedelta

LAUNCHER = "tok-launcher"
TOKEN = re.compile(r"fig_[a-z0-9]{40}")


def launcher_board(board, tokens):
    tokens["launcher"] = LAUNCHER
    return board()


def make_cafe(api) -> dict:
    r = api.post("owner", "/api/projects", {"id": "cafe", "repo": "https://github.com/acme/cafe"})
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def cafe_with_spec(api) -> dict:
    cafe = make_cafe(api)
    assert api.publish(role=cafe["author"]).status_code == 200
    return cafe


def start(api, project="cafe", vendor="anthropic", hours=None, role=LAUNCHER):
    body = {"project": project, "vendor": vendor}
    if hours is not None:
        body["hours"] = hours
    return api.post(role, "/api/sessions", body)


def started(api, **kw):
    r = start(api, **kw)
    assert r.status_code == 201, r.text
    return r.json()["session"], r.json()["token"]


def end(api, session_id, exit_code=0, tail=None):
    return api.post(LAUNCHER, f"/api/sessions/{session_id}/end", {"exit_code": exit_code, "tail": tail})


def sessions(api, role=LAUNCHER, running=None) -> list:
    r = api.get(role, "/api/sessions", {"running": "true"} if running else None)
    assert r.status_code == 200, r.text
    return r.json()["sessions"]


def recent_kinds(api, project="cafe"):
    r = api.get("owner", "/api/status", {"project": project})
    assert r.status_code == 200, r.text
    return [e["kind"] for e in r.json()["recent"]]


def at(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


def test_e725_a_session_has_a_worker_of_its_own(board, tokens, clock):
    """E-725: session 1 is claude-1, runs 3 hours, and its token claims in cafe as claude-1."""
    api = launcher_board(board, tokens)
    cafe_with_spec(api)

    r = start(api)
    assert r.status_code == 201, r.text
    s, token = r.json()["session"], r.json()["token"]
    assert s["id"] == 1
    assert s["project"] == "cafe"
    assert s["vendor"] == "anthropic"
    assert s["worker"] == "claude-1"
    assert s["ended_at"] is None
    assert s["started_at"] == clock.iso()
    assert at(s["ends_at"]) - at(s["started_at"]) == timedelta(hours=3)
    assert TOKEN.fullmatch(token)
    assert recent_kinds(api)[0] == "started"

    r = api.post(token, "/api/claims", {"worker": "claude-1", "vendor": "anthropic"})
    assert r.status_code == 200, r.text
    assert r.json()["target"]["id"] == "C-1.test"
    t = {x["id"]: x for x in api.get("owner", "/api/targets", {"project": "cafe"}).json()["targets"]}
    assert t["C-1.test"]["state"] == "claimed"
    assert t["C-1.test"]["worker"] == "claude-1"


def test_e726_a_session_token_acts_only_as_its_worker(board, tokens):
    """E-726: the session token may not name another worker or another vendor."""
    api = launcher_board(board, tokens)
    cafe_with_spec(api)
    s, token = started(api)
    assert s["worker"] == "claude-1"

    r = api.post(token, "/api/claims", {"worker": "ann", "vendor": "anthropic"})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    r = api.post(token, "/api/claims", {"worker": "claude-1", "vendor": "openai"})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    t = {x["id"]: x["state"] for x in api.get("owner", "/api/targets", {"project": "cafe"}).json()["targets"]}
    assert "claimed" not in t.values()


def test_e727_ending_a_session(board, tokens, clock):
    """E-727: the end keeps sandbox, exit code and the last 4000 characters of tail; the token stops."""
    api = launcher_board(board, tokens)
    cafe_with_spec(api)
    s, token = started(api, vendor="openai")
    assert s["worker"] == f"codex-{s['id']}"

    r = api.http.patch(f"/api/sessions/{s['id']}", headers=api.headers(LAUNCHER), json={"sandbox": "sb-1"})
    assert r.status_code == 200, r.text
    assert r.json()["session"]["sandbox"] == "sb-1"

    clock.advance(minutes=30)
    tail = "".join(chr(ord("a") + i % 26) for i in range(5000))
    r = end(api, s["id"], exit_code=0, tail=tail)
    assert r.status_code == 200, r.text
    e = r.json()["session"]
    assert e["sandbox"] == "sb-1"
    assert e["exit_code"] == 0
    assert e["ended_at"] == clock.iso()
    assert e["tail"] == tail[-4000:]

    r = api.get(token, "/api/status")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")
    r = end(api, s["id"])
    assert (r.status_code, r.json()["error"]) == (409, "INVALID_STATE")
    assert recent_kinds(api)[0] == "ended"


def test_e728_a_sessions_time_runs_out(board, tokens, clock):
    """E-728: after its hours the token is refused and the session is no longer running, though not ended."""
    api = launcher_board(board, tokens)
    cafe_with_spec(api)
    s, token = started(api, hours=1)
    assert api.get(token, "/api/status").status_code == 200
    assert [x["id"] for x in sessions(api, running=True)] == [s["id"]]

    clock.advance(minutes=61)
    r = api.get(token, "/api/status")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")
    assert sessions(api, running=True) == []
    listed = sessions(api)
    assert [x["id"] for x in listed] == [s["id"]]
    assert listed[0]["ended_at"] is None


def test_e729_sessions_that_are_refused(board, tokens):
    """E-729: bad vendor, bad hours, unknown project, wrong role and unknown session are refused."""
    api = launcher_board(board, tokens)
    make_cafe(api)
    answers = [
        start(api, vendor="google"),
        start(api, hours=13),
        start(api, project="tea"),
        start(api, role="owner"),
        api.http.patch("/api/sessions/9", headers=api.headers(LAUNCHER), json={"sandbox": "sb-9"}),
    ]
    got = [(r.status_code, r.json()["error"]) for r in answers]
    assert got == [
        (400, "BAD_REQUEST"),
        (400, "BAD_REQUEST"),
        (404, "UNKNOWN_PROJECT"),
        (403, "FORBIDDEN"),
        (404, "UNKNOWN_SESSION"),
    ]
    assert sessions(api) == []


def test_c222_hours_are_a_whole_number_from_1_to_12(board, tokens):
    """C-222: hours default to 3; 1 and 12 are accepted; 0 and 2.5 are refused."""
    api = launcher_board(board, tokens)
    make_cafe(api)
    for hours in (0, 2.5, "3"):
        r = start(api, hours=hours)
        assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST"), hours
    for hours in (1, 12):
        s, _ = started(api, hours=hours)
        assert at(s["ends_at"]) - at(s["started_at"]) == timedelta(hours=hours)


def test_c222_ids_count_across_the_board_and_name_the_worker(board, tokens):
    """C-222 / EN-213: session IDs increase across projects; workers are claude-<id> and codex-<id>."""
    api = launcher_board(board, tokens)
    make_cafe(api)
    a, _ = started(api, project="cafe", vendor="anthropic")
    b, _ = started(api, project="main", vendor="openai")
    c, _ = started(api, project="cafe", vendor="openai")
    assert a["id"] < b["id"] < c["id"]
    assert (a["worker"], b["worker"], c["worker"]) == (f"claude-{a['id']}", f"codex-{b['id']}", f"codex-{c['id']}")
    assert b["project"] == "main"
    assert [s["id"] for s in sessions(api)] == [a["id"], b["id"], c["id"]]
    assert [s["id"] for s in sessions(api, role="owner")] == [a["id"], b["id"], c["id"]]


def test_c222_a_session_token_belongs_to_its_project(board, tokens):
    """C-222 / EN-210: a session token is a worker token of its project only."""
    api = launcher_board(board, tokens)
    cafe_with_spec(api)
    assert api.publish().status_code == 200  # main too
    _, token = started(api)
    r = api.get(token, "/api/targets", {"project": "main"})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    r = api.get(token, "/api/targets")
    assert r.status_code == 200 and len(r.json()["targets"]) == 6


def test_c222_who_may_list_and_end(board, tokens):
    """C-222: owner and launcher list sessions; only the launcher ends one; unknown IDs are 404."""
    api = launcher_board(board, tokens)
    make_cafe(api)
    s, _ = started(api)
    for role in ("author", "worker", "runner"):
        r = api.get(role, "/api/sessions")
        assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN"), role
    r = api.post("owner", f"/api/sessions/{s['id']}/end", {"exit_code": 0, "tail": None})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    r = end(api, 99)
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_SESSION")

    r = end(api, s["id"], exit_code=None, tail=None)
    assert r.status_code == 200, r.text
    assert r.json()["session"]["exit_code"] is None
    assert r.json()["session"]["tail"] is None
