"""Acceptance tests for C-205: record a verdict."""

from conftest import edit

LOCKS = {"tests/spec/test_c_1.py": "aaa"}


def published(board):
    api = board()
    assert api.publish().status_code == 200
    return api


def test_e250_pass_verifies_and_unblocks(board):
    """E-250: a pass on a test target verifies it and unblocks the build."""
    api = published(board)
    sub = api.hand_in("ann", "C-1.test")
    r = api.verdict(sub, "pass", locks=LOCKS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"]["state"] == "verified"
    assert body["target"]["worker"] == "ann"
    assert body["unblocked"] == ["C-1.build"]
    assert body["card"] is None
    assert api.target("C-1.build")["state"] == "ready"


def test_e251_fail_below_budget_puts_target_back(board):
    """E-251: a fail below the budget puts the target back."""
    api = published(board)
    sub = api.hand_in("ann", "C-1.test")
    r = api.verdict(sub, "fail", report="NO_TESTS")
    assert r.status_code == 200, r.text
    body = r.json()
    t = body["target"]
    assert t["state"] == "ready"
    assert t["attempts"] == 1
    assert t["worker"] is None
    assert t["last_report"] == "NO_TESTS"
    assert body["unblocked"] == []
    assert body["card"] is None


def test_e252_third_fail_escalates(board):
    """E-252: the third fail escalates."""
    api = published(board)
    api.fail("ann", "C-1.test")
    api.fail("ann", "C-1.test")
    sub = api.hand_in("ann", "C-1.test")
    r = api.verdict(sub, "fail", report="third report")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"]["state"] == "escalated"
    assert body["target"]["attempts"] == 3
    card = body["card"]
    assert card["kind"] == "escalation"
    assert card["status"] == "open"
    assert card["detail"] == "third report"
    assert "C-1.test" in card["question"]
    assert [o["key"] for o in card["options"]] == ["resume"]
    # EN-202: an open card has no answer yet, and no overseer has drafted one.
    assert card["answered_by"] is None
    assert card["draft"] is None
    r = api.claim("oz", "C-1.test")
    assert r.status_code == 409
    assert r.json()["error"] == "NOT_READY"


def test_e253_refused_verdicts(board):
    """E-253: verdicts that are refused."""
    api = published(board)
    sub = api.hand_in("ann", "C-1.test")

    r = api.verdict(sub, "pass")
    assert (r.status_code, r.json()["error"]) == (400, "LOCKS_REQUIRED")
    assert api.target("C-1.test")["state"] != "verified"

    r = api.verdict(sub, "pass", locks=LOCKS, role="worker")
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    assert api.target("C-1.test")["state"] != "verified"

    r = api.verdict(999, "pass", locks=LOCKS)
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_SUBMISSION")
    assert api.target("C-1.test")["state"] != "verified"

    assert api.verdict(sub, "fail").status_code == 200
    r = api.verdict(sub, "fail")
    assert (r.status_code, r.json()["error"]) == (409, "INVALID_STATE")
    assert api.target("C-1.test")["state"] != "verified"


def test_e254_build_ready_only_when_all_deps_verified(board):
    """E-254: a build becomes ready only when all it depends on is verified."""
    api = published(board)
    api.verify("ann", "C-1.test")
    api.verify("ann", "S-1.test")
    sub = api.hand_in("oz", "C-1.build")
    r = api.verdict(sub, "pass")
    assert r.status_code == 200, r.text
    assert r.json()["unblocked"] == ["S-1.build"]
    assert api.target("C-2.build")["state"] == "blocked"


def test_e255_spec_change_voids_waiting_submission(board, sample_files):
    """E-255: a spec change voids a submission that was waiting."""
    api = published(board)
    sub = api.hand_in("ann", "C-1.test")
    files = dict(sample_files)
    edit(files, "modules/orders/contracts.md", "and fixes its fee", "and sets its fee")
    assert api.publish(files, revision="r2").status_code == 200
    r = api.verdict(sub, "pass", locks=LOCKS)
    assert r.status_code == 409
    assert r.json()["error"] == "INVALID_STATE"
    t = api.target("C-1.test")
    assert t["state"] == "ready"
    assert t["attempts"] == 0


def test_e256_only_end_of_long_report_kept(board):
    """E-256: only the end of a long report is kept."""
    api = published(board)
    sub = api.hand_in("ann", "C-1.test")
    report = "".join(chr(97 + (i * 7 + i // 26) % 26) for i in range(25000))
    r = api.verdict(sub, "fail", report=report)
    assert r.status_code == 200, r.text
    assert r.json()["target"]["last_report"] == report[-20000:]
    assert api.target("C-1.test")["last_report"] == report[-20000:]
