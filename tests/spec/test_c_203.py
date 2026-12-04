"""Acceptance tests for C-203: hand work in."""

from conftest import GOOD_COMMIT


def published(board):
    api = board()
    assert api.publish().status_code == 200
    return api


def test_e230_handing_in_a_claimed_target(board):
    """E-230: handing in a claimed target."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r = api.submit("ann", "C-1.test", GOOD_COMMIT)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"]["state"] == "submitted"
    assert body["target"]["attempts"] == 1
    assert body["target"]["commit"] == GOOD_COMMIT
    s = body["submission"]
    assert s["status"] == "pending"
    assert s["worker"] == "ann"
    assert s["target"] == "C-1.test"


def test_e231_bad_commit_refused(board):
    """E-231: a commit ID in the wrong form is refused."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r = api.submit("ann", "C-1.test", "abc123")
    assert r.status_code == 400
    assert r.json()["error"] == "BAD_COMMIT"
    t = api.target("C-1.test")
    assert t["state"] == "claimed"
    assert t["attempts"] == 0


def test_e232_handing_in_what_is_not_yours(board):
    """E-232: handing in what is not yours."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r1 = api.submit("oz", "C-1.test")
    r2 = api.submit("oz", "C-2.test")
    r3 = api.submit("oz", "C-9.test")
    assert (r1.status_code, r1.json()["error"]) == (409, "NOT_YOUR_CLAIM")
    assert (r2.status_code, r2.json()["error"]) == (409, "INVALID_STATE")
    assert (r3.status_code, r3.json()["error"]) == (404, "UNKNOWN_TARGET")


def test_e233_handing_in_after_lease_ran_out(board, clock):
    """E-233: handing in after the lease ran out is refused."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    clock.advance(minutes=61)
    r = api.submit("ann", "C-1.test")
    assert r.status_code == 409
    assert r.json()["error"] == "INVALID_STATE"
    t = api.target("C-1.test")
    assert t["state"] == "ready"
    assert t["worker"] is None


def test_e234_disputing_a_build_target(board):
    """E-234: disputing a build target opens a card with two options."""
    api = published(board)
    api.verify("ann", "C-1.test")
    assert api.claim("oz", "C-1.build").status_code == 200
    text = "test_place expects fee 7 but the fee table gives 5 for a standard order"
    r = api.submit("oz", "C-1.build", None, dispute=text)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"]["state"] == "escalated"
    assert body["target"]["attempts"] == 0
    card = body["card"]
    assert card["kind"] == "escalation"
    assert card["status"] == "open"
    assert card["target"] == "C-1.build"
    assert card["worker"] == "oz"
    assert card["recommended"] == "resume"
    assert {o["key"] for o in card["options"]} == {"resume", "reopen_tests"}
    assert len(card["options"]) == 2
    assert card["detail"] == text
    assert "C-1.build" in card["question"]
    # EN-202: an open card has no answer yet, and no overseer has drafted one.
    assert card["answered_by"] is None
    assert card["draft"] is None


def test_e235_disputing_a_test_target(board):
    """E-235: disputing a test target offers only a retry."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r = api.submit("ann", "C-1.test", None,
                   dispute="example E-1 contradicts the lifecycle: a draft order cannot be cancelled")
    assert r.status_code == 200, r.text
    assert [o["key"] for o in r.json()["card"]["options"]] == ["resume"]
