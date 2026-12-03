"""Acceptance tests for C-202: claim a target."""


def published(board, config=None):
    api = board(config)
    assert api.publish().status_code == 200
    return api


def test_e210_claim_returns_target_packet_reminder(board, clock):
    """E-210: a claim returns a target, its packet and a reminder."""
    api = published(board)
    r = api.claim("ann")
    assert r.status_code == 200, r.text
    body = r.json()
    t = body["target"]
    assert t["id"] == "C-1.test"
    assert t["state"] == "claimed"
    assert t["worker"] == "ann"
    assert t["vendor"] == "anthropic"
    assert t["attempts"] == 0
    assert t["lease_expires_at"] == clock.iso(minutes=60)
    assert body["packet"]["item"] == "C-1"
    assert body["packet"]["hash"] == t["input_hash"]
    assert "C-1.test" in body["reminder"]
    assert body["feedback"] == []


def test_e211_asking_again_renews_lease(board, clock):
    """E-211: asking again returns the same target and renews the lease."""
    api = published(board)
    assert api.claim("ann").status_code == 200
    clock.advance(minutes=10)
    r = api.claim("ann")
    assert r.status_code == 200
    t = r.json()["target"]
    assert t["id"] == "C-1.test"
    assert t["lease_expires_at"] == clock.iso(minutes=60)


def test_e212_holding_worker_cannot_take_another(board):
    """E-212: a worker holding a target cannot take another."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r = api.claim("ann", "C-2.test")
    assert r.status_code == 409
    assert r.json()["error"] == "ALREADY_HOLDING"
    assert api.target("C-2.test")["state"] == "ready"


def test_e213_naming_target_that_cannot_be_claimed(board):
    """E-213: naming a target that cannot be claimed."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    r1 = api.claim("oz", "C-9.test")
    r2 = api.claim("oz", "C-1.build")
    r3 = api.claim("oz", "C-1.test")
    assert (r1.status_code, r1.json()["error"]) == (404, "UNKNOWN_TARGET")
    assert (r2.status_code, r2.json()["error"]) == (409, "NOT_READY")
    assert (r3.status_code, r3.json()["error"]) == (409, "NOT_READY")


def test_e214_builds_before_tests(board):
    """E-214: build targets are handed out before test targets."""
    api = published(board)
    api.verify("ann", "C-1.test")
    r = api.claim("oz")
    assert r.status_code == 200
    assert r.json()["target"]["id"] == "C-1.build"


def test_e215_build_refused_to_test_vendor(board):
    """E-215: a build is refused to the vendor that wrote its tests."""
    api = published(board)
    api.verify("ann", "C-1.test")
    r = api.claim("amy", "C-1.build")
    assert r.status_code == 409
    assert r.json()["error"] == "VENDOR_CONFLICT"
    r = api.claim("amy")
    assert r.status_code == 200
    assert r.json()["target"]["id"] == "C-2.test"


def test_e216_vendor_rule_can_be_switched_off(board):
    """E-216: the vendor rule can be switched off."""
    api = published(board, {"require_different_vendor": False})
    api.verify("ann", "C-1.test")
    r = api.claim("amy")
    assert r.status_code == 200
    assert r.json()["target"]["id"] == "C-1.build"


def test_e217_one_build_per_module(board):
    """E-217: only one build per module is in flight."""
    api = published(board)
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        api.verify("ann", t)
    api.verify("oz", "C-1.build")
    assert api.claim("oz", "C-2.build").status_code == 200
    r = api.claim("gem", "S-1.build")
    assert r.status_code == 409
    assert r.json()["error"] == "MODULE_BUSY"
    r = api.claim("gem")
    assert r.status_code == 200
    assert r.json()["target"] is None


def test_e218_expired_lease_frees_target(board, clock):
    """E-218: an expired lease frees the target."""
    api = published(board)
    assert api.claim("ann").status_code == 200
    clock.advance(minutes=61)
    r = api.claim("oz")
    assert r.status_code == 200
    t = r.json()["target"]
    assert t["id"] == "C-1.test"
    assert t["worker"] == "oz"


def test_e219_nothing_to_claim(board):
    """E-219: nothing to claim."""
    api = board()
    r = api.claim("ann")
    assert r.status_code == 200
    assert r.json()["target"] is None


def test_e220_feedback_comes_with_next_claim(board):
    """E-220: feedback from a failed attempt comes with the next claim."""
    api = published(board)
    api.fail("ann", "C-1.test", report="COLLECT_FAILED: syntax error")
    r = api.claim("oz", "C-1.test")
    assert r.status_code == 200, r.text
    body = r.json()
    assert len(body["feedback"]) == 1
    assert "COLLECT_FAILED: syntax error" in body["feedback"][0]
    assert body["target"]["attempts"] == 1
