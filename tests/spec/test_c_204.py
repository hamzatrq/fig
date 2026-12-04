"""Acceptance tests for C-204: the judge's queue."""

A = "a" * 40
B = "b" * 40


def published(board):
    api = board()
    assert api.publish().status_code == 200
    return api


def queue(api, role="runner"):
    return api.get(role, "/api/judge/queue")


def test_e240_queue_lists_pending_oldest_first(board):
    """E-240: the queue lists pending submissions, oldest first."""
    api = published(board)
    s1 = api.hand_in("ann", "C-1.test", A)
    s2 = api.hand_in("oz", "C-2.test", B)
    r = queue(api)
    assert r.status_code == 200, r.text
    q = r.json()["queue"]
    assert [e["target"] for e in q] == ["C-1.test", "C-2.test"]
    assert [e["submission"] for e in q] == [s1, s2]
    first = q[0]
    assert first["project"] == "main"
    assert first["repo"] is None
    assert first["item"] == "C-1"
    assert first["kind"] == "test"
    assert first["module"] == "orders"
    assert first["commit"] == A
    assert first["examples"] == ["E-1", "E-2"]
    assert first["locked"] == {}
    assert first["regression"] == {}


def test_e241_build_entry_carries_locks(board):
    """E-241: a build entry carries the locks to respect."""
    api = published(board)
    api.verify("ann", "C-1.test", locks={"tests/spec/test_c_1.py": "aaa"})
    api.verify("ann", "C-2.test", locks={"tests/spec/test_c_2.py": "bbb"})
    api.verify("oz", "C-1.build")
    sub = api.hand_in("oz", "C-2.build")
    r = queue(api)
    assert r.status_code == 200, r.text
    q = r.json()["queue"]
    assert len(q) == 1
    assert q[0]["submission"] == sub
    assert q[0]["project"] == "main"
    assert q[0]["repo"] is None
    assert q[0]["locked"] == {"tests/spec/test_c_2.py": "bbb"}
    assert q[0]["regression"] == {"tests/spec/test_c_1.py": "aaa"}


def test_e242_queue_is_for_runner_and_empties(board):
    """E-242: the queue is for the runner only and empties as verdicts arrive."""
    api = published(board)
    assert queue(api).json() == {"queue": []}
    sub = api.hand_in("ann", "C-1.test")
    r = queue(api, "worker")
    assert r.status_code == 403
    assert r.json()["error"] == "FORBIDDEN"
    for role in ("owner", "author"):
        denied = queue(api, role)
        assert denied.status_code == 403
        assert denied.json()["error"] == "FORBIDDEN"
    unauth = queue(api, None)
    assert unauth.status_code == 401
    assert unauth.json()["error"] == "UNAUTHORIZED"
    assert api.verdict(sub, "fail").status_code == 200
    r = queue(api)
    assert r.status_code == 200
    assert r.json()["queue"] == []
