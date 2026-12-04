"""C-206: ask the owner a question."""
from conftest import GOOD_COMMIT  # noqa: F401


def hold(api, worker="ann", target="C-1.test"):
    r = api.claim(worker, target)
    assert r.status_code == 200 and r.json()["target"]["id"] == target, r.text


def test_e260_blocking_question_parks_target(board):
    """E-260: a blocking question parks the target."""
    api = board()
    api.publish()
    hold(api)
    r = api.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["questions_used"] == 1
    assert body["question_budget"] == 20
    card = body["card"]
    assert card["kind"] == "question"
    assert card["status"] == "open"
    assert card["blocking"] is True
    assert card["worker"] == "ann"
    assert card["answer"] is None
    # EN-202: an open card has no answer yet, and no overseer has drafted one.
    assert card["answered_by"] is None
    assert card["draft"] is None
    assert api.target("C-1.test")["state"] == "waiting"


def test_e261_non_blocking_leaves_claimed(board):
    """E-261: a question that does not block leaves the target claimed."""
    api = board()
    api.publish()
    hold(api)
    r = api.ask("ann", "C-1.test")
    assert r.status_code == 201, r.text
    assert r.json()["card"]["status"] == "open"
    assert api.target("C-1.test")["state"] == "claimed"


def test_e262_past_budget_assumption(board):
    """E-262: past the budget the board answers with the recommendation."""
    api = board({"question_budget": 1})
    api.publish()
    hold(api)
    assert api.ask("ann", "C-1.test").status_code == 201
    r = api.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["questions_used"] == 1
    card = body["card"]
    assert card["kind"] == "assumption"
    assert card["status"] == "answered"
    assert card["answer"] == "a"
    assert card["answered_by"] == "budget"
    assert api.target("C-1.test")["state"] == "claimed"


def test_e263_malformed_questions_refused(board):
    """E-263: questions that are refused for their form."""
    api = board()
    api.publish()
    hold(api)
    one_option = api.ask("ann", "C-1.test", options=[{"key": "a", "label": "Only"}])
    bad_recommended = api.ask("ann", "C-1.test", recommended="zzz")
    too_long = api.ask("ann", "C-1.test", question="x" * 501)
    blocking_no_target = api.ask("ann", None, blocking=True)
    for r in (one_option, bad_recommended, too_long, blocking_no_target):
        assert r.status_code == 400, r.text
        assert r.json()["error"] == "BAD_QUESTION"
    assert api.cards() == []


def test_e264_not_your_claim_and_unknown_target(board):
    """E-264: questions about a target the worker does not hold."""
    api = board()
    api.publish()
    hold(api)
    r1 = api.ask("oz", "C-1.test")
    assert r1.status_code == 409
    assert r1.json()["error"] == "NOT_YOUR_CLAIM"
    r2 = api.ask("oz", "C-9.test")
    assert r2.status_code == 404
    assert r2.json()["error"] == "UNKNOWN_TARGET"


def test_e265_waiting_target_keeps_worker(board, clock):
    """E-265: a waiting target does not lose its worker."""
    api = board()
    api.publish()
    hold(api)
    assert api.ask("ann", "C-1.test", blocking=True).status_code == 201
    clock.advance(hours=3)
    r = api.claim("ann")
    assert r.status_code == 200, r.text
    t = r.json()["target"]
    assert t["id"] == "C-1.test"
    assert t["state"] == "waiting"
    assert t["worker"] == "ann"
    now = api.target("C-1.test")
    assert now["state"] == "waiting" and now["worker"] == "ann"
