"""C-208: answer a card."""
from conftest import edit


def hold(api, worker, target):
    r = api.claim(worker, target)
    assert r.status_code == 200 and r.json()["target"]["id"] == target, r.text


def escalate_c1_test(api):
    api.publish()
    last = None
    for _ in range(3):
        last = api.fail("ann", "C-1.test")
    assert api.target("C-1.test")["state"] == "escalated"
    return last["card"]["id"]


def test_e280_answer_blocking_question_resumes(board, clock):
    """E-280: answering a blocking question lets the worker continue."""
    api = board()
    api.publish()
    hold(api, "ann", "C-1.test")
    card = api.ask("ann", "C-1.test", blocking=True).json()["card"]
    assert api.target("C-1.test")["state"] == "waiting"
    clock.advance(minutes=30)
    r = api.answer(card["id"], "b", note="gifts ship free")
    assert r.status_code == 200, r.text
    c = r.json()["card"]
    assert c["status"] == "answered"
    assert c["answer"] == "b"
    assert c["note"] == "gifts ship free"
    assert c["answered_by"] == "owner"
    assert c["answered_at"]
    t = api.target("C-1.test")
    assert t["state"] == "claimed"
    assert t["worker"] == "ann"
    assert t["lease_expires_at"] == clock.iso(minutes=60)


def test_e281_resume_after_escalation(board):
    """E-281: trying again after an escalation."""
    api = board()
    card = escalate_c1_test(api)
    r = api.answer(card, "resume", note="use the sample order")
    assert r.status_code == 200, r.text
    t = api.target("C-1.test")
    assert t["state"] == "ready"
    assert t["attempts"] == 0
    r = api.claim("ann", "C-1.test")
    assert r.status_code == 200
    assert any("use the sample order" in f for f in r.json()["feedback"])


def test_e282_reopen_tests(board):
    """E-282: having the tests rewritten."""
    api = board()
    api.publish()
    api.verify("ann", "C-1.test")
    hold(api, "oz", "C-1.build")
    r = api.submit("oz", "C-1.build", commit=None, dispute="C-1 locked test expects fee 5 but packet says otherwise, e.g. standard order")
    assert r.status_code == 200, r.text
    card = r.json()["card"]
    assert api.target("C-1.build")["state"] == "escalated"
    r = api.answer(card["id"], "reopen_tests", note="fee for standard is 5")
    assert r.status_code == 200, r.text
    b = api.target("C-1.build")
    assert b["state"] == "blocked"
    assert b["attempts"] == 0
    t = api.target("C-1.test")
    assert t["state"] == "ready"
    assert t["attempts"] == 0
    assert t["worker"] is None
    r = api.claim("amy", "C-1.test")
    assert r.status_code == 200, r.text
    assert any("fee for standard is 5" in f for f in r.json()["feedback"])


def test_e283_refused_answers(board):
    """E-283: answers that are refused."""
    api = board({"question_budget": 1})
    api.publish()
    hold(api, "ann", "C-1.test")
    q = api.ask("ann", "C-1.test").json()["card"]["id"]
    assumption = api.ask("ann", "C-1.test").json()["card"]
    assert assumption["kind"] == "assumption"
    a = assumption["id"]

    r = api.answer(999, "a")
    assert r.status_code == 404 and r.json()["error"] == "UNKNOWN_CARD"
    r = api.answer(q, "zzz")
    assert r.status_code == 400 and r.json()["error"] == "BAD_OPTION"
    r = api.answer(q, "a", role="worker")
    assert r.status_code == 403 and r.json()["error"] == "FORBIDDEN"
    r = api.answer(q, "a")
    assert r.status_code == 200
    r = api.answer(q, "a")
    assert r.status_code == 409 and r.json()["error"] == "ALREADY_ANSWERED"
    r = api.answer(a, "a")
    assert r.status_code == 409 and r.json()["error"] == "ALREADY_ANSWERED"


def test_e284_card_about_moved_on_target(board, sample_files):
    """E-284: a card about a target that has moved on."""
    api = board()
    card = escalate_c1_test(api)
    files = dict(sample_files)
    edit(files, "modules/orders/contracts.md", "places a draft order", "places a drafted order")
    r = api.publish(files=files, revision="r2")
    assert r.status_code == 200, r.text
    r = api.answer(card, "resume")
    assert r.status_code == 200, r.text
    assert r.json()["card"]["status"] == "answered"
    assert api.target("C-1.test")["state"] == "ready"


# ---- the overseer (E-715, E-716) ------------------------------------------
# The overseer's token and the project's `delegate` switch come from the owner's
# project endpoints (`POST /api/projects/main/tokens`, `PATCH /api/projects/main`).

def overseer_token(api) -> str:
    r = api.post("owner", "/api/projects/main/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def set_delegate(api, value: bool) -> None:
    r = api.http.patch("/api/projects/main", headers=api.headers("owner"), json={"delegate": value})
    assert r.status_code == 200, r.text
    assert r.json()["project"]["delegate"] is value


def simple_blocking_question(api) -> int:
    api.publish()
    hold(api, "ann", "C-1.test")
    r = api.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    assert api.target("C-1.test")["state"] == "waiting"
    return r.json()["card"]["id"]


def card_status(api, card_id):
    r = api.get("owner", f"/api/cards/{card_id}")
    assert r.status_code == 200, r.text
    return r.json()["card"]["status"]


def test_e715_overseer_answers_only_when_delegated(board, clock):
    """E-715: the overseer answers only when the owner allows it."""
    api = board()
    card = simple_blocking_question(api)
    overseer = overseer_token(api)

    r = api.answer(card, "a", note="Matches the fee table.", role=overseer)
    assert r.status_code == 403, r.text
    assert r.json()["error"] == "NOT_DELEGATED"
    assert card_status(api, card) == "open"
    assert api.target("C-1.test")["state"] == "waiting"

    set_delegate(api, True)
    r = api.answer(card, "a", note="Matches the fee table.", role=overseer)
    assert r.status_code == 200, r.text
    c = r.json()["card"]
    assert c["status"] == "answered"
    assert c["answer"] == "a"
    assert c["answered_by"] == "overseer"
    assert c["note"] == "Matches the fee table."
    t = api.target("C-1.test")
    assert t["state"] == "claimed"
    assert t["worker"] == "ann"


def test_e716_overseer_must_say_why(board):
    """E-716: an overseer answer without a note is refused and the card stays open."""
    api = board()
    card = simple_blocking_question(api)
    overseer = overseer_token(api)
    set_delegate(api, True)

    r = api.answer(card, "a", role=overseer)
    assert r.status_code == 400, r.text
    assert r.json()["error"] == "BAD_REQUEST"
    assert card_status(api, card) == "open"


def test_c208_overseer_note_is_1_to_2000_characters(board):
    """C-208: the overseer's note must be 1 to 2000 characters."""
    api = board()
    card = simple_blocking_question(api)
    overseer = overseer_token(api)
    set_delegate(api, True)

    for bad in ("", "x" * 2001):
        r = api.answer(card, "a", note=bad, role=overseer)
        assert r.status_code == 400, (len(bad), r.text)
        assert r.json()["error"] == "BAD_REQUEST"
        assert card_status(api, card) == "open"

    r = api.answer(card, "a", note="y" * 2000, role=overseer)
    assert r.status_code == 200, r.text
    assert r.json()["card"]["note"] == "y" * 2000
    assert r.json()["card"]["answered_by"] == "overseer"


def test_c208_owner_may_still_answer_without_a_note(board):
    """C-208: the note stays optional for the owner, whatever `delegate` is."""
    api = board()
    card = simple_blocking_question(api)
    set_delegate(api, True)
    r = api.answer(card, "b")
    assert r.status_code == 200, r.text
    assert r.json()["card"]["answered_by"] == "owner"
    assert r.json()["card"]["note"] is None
