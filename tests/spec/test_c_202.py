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
    assert r.json() == {"target": None, "in_progress": 0}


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


def _nothing(r, in_progress):
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["target"] is None
    assert body["in_progress"] == in_progress


def test_e221_nothing_yet_while_others_work_then_nothing_for_this_vendor(board):
    """E-221: nothing yet while others work, then nothing for this vendor."""
    api = published(board)
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        api.verify("ann", t)
    assert api.claim("oz", "C-1.build").status_code == 200

    _nothing(api.claim("amy"), 1)

    r = api.submit("oz", "C-1.build")
    assert r.status_code == 200, r.text
    submission = r.json()["submission"]["id"]
    _nothing(api.claim("amy"), 1)

    assert api.verdict(submission, "pass").status_code == 200
    _nothing(api.claim("amy"), 0)
    assert api.target("C-2.build")["state"] == "ready"
    assert api.target("S-1.build")["state"] == "ready"


def test_e222_lapsed_claim_is_not_in_progress(board, clock):
    """E-222: a lapsed claim is not in progress; the target counts as ready."""
    api = published(board)
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        api.verify("ann", t)
    assert api.claim("oz", "C-1.build").status_code == 200  # 10:00
    clock.advance(minutes=61)  # 11:01
    _nothing(api.claim("amy"), 0)
    assert api.target("C-1.build")["state"] == "ready"


def test_e222_question_to_the_owner_is_not_in_progress(board, clock):
    """E-222: a target waiting on a blocking question to the owner is not in progress."""
    api = published(board)
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        api.verify("ann", t)
    assert api.claim("oz", "C-1.build").status_code == 200  # 10:00
    clock.advance(minutes=5)  # 10:05
    r = api.ask("oz", "C-1.build", blocking=True)
    assert r.status_code == 201, r.text
    clock.advance(minutes=1)  # 10:06
    _nothing(api.claim("amy"), 0)


def test_c202_in_progress_counts_claimed_and_submitted_targets(board):
    """C-202: in_progress is the number of targets in claimed or submitted."""
    api = published(board)
    assert api.claim("ann", "C-1.test").status_code == 200
    api.hand_in("oz", "C-2.test")
    assert api.claim("gem", "S-1.test").status_code == 200
    assert api.target("C-1.test")["state"] == "claimed"
    assert api.target("C-2.test")["state"] == "submitted"
    assert api.target("S-1.test")["state"] == "claimed"
    _nothing(api.claim("amy"), 3)


def test_c202_nothing_to_claim_answer_with_a_spec_published(board):
    """C-202: with a spec published and nothing claimable, the answer is exactly target null and in_progress."""
    api = published(board)
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        api.verify("ann", t)
    r = api.claim("amy")
    assert r.status_code == 200, r.text
    assert r.json() == {"target": None, "in_progress": 0}
