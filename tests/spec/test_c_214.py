"""Tests for C-214, when the judge last checked in."""

import socket
import time

import httpx


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            httpx.get(url, timeout=2)
            return
        except Exception as exc:
            last = exc
            time.sleep(0.1)
    raise AssertionError(f"nothing answered at {url}: {last}")


def test_e285_before_the_judge_has_checked_in(board, clock):
    """E-285: before the judge checks in, seen_at is null and waiting_since matches the pending submission."""
    b = board()
    assert b.publish().status_code == 200
    clock.advance(minutes=5)
    b.hand_in("ann", "C-1.test")
    clock.advance(minutes=1)

    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "now": "2026-12-03T10:06:00Z",
        "seen_at": None,
        "waiting_since": "2026-12-03T10:05:00Z",
    }


def test_e286_reading_queue_and_recording_verdicts_count_as_checking_in(board, clock):
    """E-286: GET /api/judge/queue and POST /api/verdicts update seen_at; other requests do not."""
    b = board()
    assert b.publish().status_code == 200
    clock.advance(minutes=5)
    sub_id = b.hand_in("ann", "C-1.test")

    clock.advance(minutes=2)  # 10:07
    assert b.get("runner", "/api/judge/queue").status_code == 200
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "now": "2026-12-03T10:07:00Z",
        "seen_at": "2026-12-03T10:07:00Z",
        "waiting_since": "2026-12-03T10:05:00Z",
    }

    clock.advance(minutes=1)  # 10:08
    assert b.get("worker", "/api/status").status_code == 200
    r = b.get("runner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "now": "2026-12-03T10:08:00Z",
        "seen_at": "2026-12-03T10:07:00Z",
        "waiting_since": "2026-12-03T10:05:00Z",
    }

    clock.advance(minutes=1)  # 10:09
    r = b.verdict(sub_id, "pass", locks={"tests/spec/test_c_1.py": "f" * 40})
    assert r.status_code == 200, r.text
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "now": "2026-12-03T10:09:00Z",
        "seen_at": "2026-12-03T10:09:00Z",
        "waiting_since": None,
    }


def test_e287_who_may_ask(board):
    """E-287: all four roles may read /api/judge; missing or invalid tokens get 401 UNAUTHORIZED."""
    b = board()
    assert b.publish().status_code == 200

    for role in ("owner", "author", "worker", "runner"):
        r = b.get(role, "/api/judge")
        assert r.status_code == 200, (role, r.text)
        assert set(r.json().keys()) == {"now", "seen_at", "waiting_since"}

    for token in (None, "not-a-valid-token"):
        r = b.get(token, "/api/judge")
        assert r.status_code == 401, (token, r.text)
        body = r.json()
        assert body["error"] == "UNAUTHORIZED"
        assert isinstance(body.get("message"), str) and body["message"]


def test_e288_refused_verdict_still_counts_void_submission_does_not_wait(board, clock, sample_files):
    """E-288: a refused runner verdict updates seen_at, and a void submission is not waiting."""
    b = board()
    assert b.publish(revision="r1").status_code == 200
    clock.advance(minutes=5)  # 10:05
    sub_id = b.hand_in("ann", "C-1.test")

    clock.advance(minutes=1)  # 10:06
    edited = dict(sample_files)
    path = "modules/orders/contracts.md"
    assert "fixes its fee" in edited[path]
    edited[path] = edited[path].replace("fixes its fee", "sets its fee", 1)
    assert b.publish(files=edited, revision="r2").status_code == 200

    clock.advance(minutes=1)  # 10:07
    r = b.verdict(sub_id, "pass", locks={"tests/spec/test_c_1.py": "f" * 40})
    assert r.status_code == 409, r.text
    assert r.json()["error"] == "INVALID_STATE"

    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json() == {
        "now": "2026-12-03T10:07:00Z",
        "seen_at": "2026-12-03T10:07:00Z",
        "waiting_since": None,
    }


def test_c214_only_runner_judge_requests_change_seen_at(board, clock):
    """C-214: non-runner requests and other runner endpoints do not change seen_at; refused runner verdicts do."""
    b = board()
    assert b.publish().status_code == 200
    sub_id = b.hand_in("ann", "C-1.test")

    # Non-runner requests to queue/verdicts must not set seen_at.
    clock.advance(minutes=1)  # 10:01
    assert b.get("worker", "/api/judge/queue").status_code == 403
    assert b.get(None, "/api/judge/queue").status_code == 401
    assert b.verdict(sub_id, "pass", locks={"tests/spec/test_c_1.py": "f" * 40}, role="owner").status_code == 403
    assert b.verdict(sub_id, "pass", locks={"tests/spec/test_c_1.py": "f" * 40}, role=None).status_code == 401

    # Other requests must not set seen_at.
    assert b.get("worker", "/api/status").status_code == 200
    r = b.get("runner", "/api/judge")
    assert r.status_code == 200
    assert r.json()["seen_at"] is None

    # Refused runner verdict (404 UNKNOWN_SUBMISSION) still counts.
    clock.advance(minutes=1)  # 10:02
    r = b.verdict(999999, "pass", locks={"tests/spec/test_c_1.py": "f" * 40})
    assert r.status_code == 404
    assert r.json()["error"] == "UNKNOWN_SUBMISSION"
    assert b.get("owner", "/api/judge").json()["seen_at"] == "2026-12-03T10:02:00Z"

    # Refused runner verdict (400 LOCKS_REQUIRED) still counts.
    clock.advance(minutes=1)  # 10:03
    r = b.verdict(sub_id, "pass")
    assert r.status_code == 400
    assert r.json()["error"] == "LOCKS_REQUIRED"
    assert b.get("owner", "/api/judge").json()["seen_at"] == "2026-12-03T10:03:00Z"

    # Refused runner verdict (400 BAD_REQUEST) still counts.
    clock.advance(minutes=1)  # 10:04
    r = b.post("runner", "/api/verdicts", {})
    assert r.status_code == 400
    assert r.json()["error"] == "BAD_REQUEST"
    assert b.get("owner", "/api/judge").json()["seen_at"] == "2026-12-03T10:04:00Z"

    # Non-runner calls and other requests after seen_at is set leave seen_at unchanged.
    clock.advance(minutes=1)  # 10:05
    assert b.get("owner", "/api/judge/queue").status_code == 403
    assert b.get("worker", "/api/status").status_code == 200
    assert b.get("runner", "/api/judge").json()["seen_at"] == "2026-12-03T10:04:00Z"


def test_c214_waiting_since_is_lowest_numbered_pending_submission(board, clock):
    """C-214: waiting_since tracks the created_at of the lowest-numbered pending submission."""
    b = board()
    assert b.publish().status_code == 200
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json()["waiting_since"] is None

    clock.advance(minutes=5)  # 10:05
    sub1 = b.hand_in("ann", "C-1.test")
    clock.advance(minutes=3)  # 10:08
    sub2 = b.hand_in("oz", "C-2.test")
    assert sub1 < sub2

    # First entry in queue is sub1 (10:05).
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json()["waiting_since"] == "2026-12-03T10:05:00Z"

    # Judging sub1 advances waiting_since to sub2 (10:08).
    clock.advance(minutes=2)  # 10:10
    assert b.verdict(sub1, "pass", locks={"tests/spec/test_c_1.py": "f" * 40}).status_code == 200
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json()["waiting_since"] == "2026-12-03T10:08:00Z"

    # Judging sub2 (fail) leaves no pending submissions.
    clock.advance(minutes=1)  # 10:11
    assert b.verdict(sub2, "fail", report="failed").status_code == 200
    r = b.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json()["waiting_since"] is None

    # Judging a higher-numbered pending submission first keeps waiting_since on the lower-numbered one.
    b2 = board()
    assert b2.publish().status_code == 200
    clock.advance(minutes=1)  # 10:12
    s_low = b2.hand_in("ann", "C-1.test")
    clock.advance(minutes=2)  # 10:14
    s_high = b2.hand_in("oz", "C-2.test")
    assert s_low < s_high

    clock.advance(minutes=1)  # 10:15
    assert b2.verdict(s_high, "pass", locks={"tests/spec/test_c_2.py": "f" * 40}).status_code == 200
    r = b2.get("owner", "/api/judge")
    assert r.status_code == 200, r.text
    assert r.json()["waiting_since"] == "2026-12-03T10:12:00Z"


def test_c214_seen_at_survives_restart(start_fig, tmp_path, tokens, sample_files):
    """C-214: seen_at persists across a restart of the board."""
    db_path = tmp_path / "judge_restart.db"
    env = {
        "FIG_DB": str(db_path),
        "FIG_OWNER_TOKEN": tokens["owner"],
        "FIG_AUTHOR_TOKEN": tokens["author"],
        "FIG_WORKER_TOKEN": tokens["worker"],
        "FIG_RUNNER_TOKEN": tokens["runner"],
    }
    owner_headers = {"Authorization": f"Bearer {tokens['owner']}"}
    author_headers = {"Authorization": f"Bearer {tokens['author']}"}
    runner_headers = {"Authorization": f"Bearer {tokens['runner']}"}

    port1 = _free_port()
    proc1 = start_fig("board", "serve", "--port", port1, env=env)
    url1 = f"http://127.0.0.1:{port1}"
    _wait_for_http(url1 + "/healthz")

    r = httpx.post(url1 + "/api/spec", headers=author_headers, json={"revision": "r1", "files": sample_files}, timeout=10)
    assert r.status_code == 200, r.text

    r = httpx.get(url1 + "/api/judge", headers=owner_headers, timeout=10)
    assert r.status_code == 200, r.text
    assert r.json()["seen_at"] is None

    r = httpx.get(url1 + "/api/judge/queue", headers=runner_headers, timeout=10)
    assert r.status_code == 200, r.text

    r = httpx.get(url1 + "/api/judge", headers=owner_headers, timeout=10)
    assert r.status_code == 200, r.text
    seen_before = r.json()["seen_at"]
    assert isinstance(seen_before, str) and seen_before.endswith("Z")

    proc1.terminate()
    try:
        proc1.wait(timeout=10)
    except Exception:
        proc1.kill()
        proc1.wait(timeout=5)

    port2 = _free_port()
    start_fig("board", "serve", "--port", port2, env=env)
    url2 = f"http://127.0.0.1:{port2}"
    _wait_for_http(url2 + "/healthz")

    r = httpx.get(url2 + "/api/judge", headers=owner_headers, timeout=10)
    assert r.status_code == 200, r.text
    assert r.json()["seen_at"] == seen_before
