"""C-218: the overseer drafts an answer (E-713, E-714).

"The overseer" is a request made with the `overseer` token of `main`, which the
owner gets from the board with `POST /api/projects/main/tokens`.
"""

REASON = "Gift orders were free in the old shop."


def overseer_token(api, project="main") -> str:
    r = api.post("owner", f"/api/projects/{project}/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def draft(api, token, card_id, option, reasoning=REASON):
    return api.post(token, f"/api/cards/{card_id}/draft", {"option": option, "reasoning": reasoning})


def read_card(api, card_id) -> dict:
    r = api.get("owner", f"/api/cards/{card_id}")
    assert r.status_code == 200, r.text
    return r.json()["card"]


def ask(api, blocking):
    r = api.ask("ann", "C-1.test", blocking=blocking)
    assert r.status_code == 201, r.text
    return r.json()["card"]["id"]


def held(api):
    assert api.publish().status_code == 200
    r = api.claim("ann", "C-1.test")
    assert r.status_code == 200, r.text


def test_e713_the_overseer_drafts_an_answer(board, clock):
    """E-713: a draft is attached to the open card, recorded as activity, and replaced by a later one."""
    api = board()
    held(api)
    card = ask(api, blocking=True)
    overseer = overseer_token(api)

    clock.advance(minutes=3)
    r = draft(api, overseer, card, "b")
    assert r.status_code == 200, r.text
    c = r.json()["card"]
    assert c["id"] == card
    assert c["status"] == "open"
    assert c["draft"] == {"option": "b", "reasoning": REASON, "at": clock.iso()}
    assert c["answer"] is None
    assert read_card(api, card)["draft"] == {"option": "b", "reasoning": REASON, "at": clock.iso()}
    assert api.target("C-1.test")["state"] == "waiting"

    recent = api.status()["recent"]
    assert recent[0]["kind"] == "drafted"

    clock.advance(minutes=1)
    r = draft(api, overseer, card, "a", "Standard fee is what the fee table says.")
    assert r.status_code == 200, r.text
    d = read_card(api, card)["draft"]
    assert d == {"option": "a", "reasoning": "Standard fee is what the fee table says.", "at": clock.iso()}


def test_e714_drafts_that_are_refused(board):
    """E-714: answered card, unknown option, empty reasoning, unknown card and other roles are refused."""
    api = board()
    held(api)
    card1 = ask(api, blocking=False)
    card2 = ask(api, blocking=False)
    assert api.answer(card2, "a").status_code == 200
    overseer = overseer_token(api)

    answers = [
        draft(api, overseer, card2, "a"),
        draft(api, overseer, card1, "z"),
        draft(api, overseer, card1, "a", ""),
        draft(api, overseer, 9, "a"),
        draft(api, "owner", card1, "a"),
        draft(api, "worker", card1, "a"),
    ]
    got = [(r.status_code, r.json()["error"]) for r in answers]
    assert got == [
        (409, "ALREADY_ANSWERED"),
        (400, "BAD_OPTION"),
        (400, "BAD_REQUEST"),
        (404, "UNKNOWN_CARD"),
        (403, "FORBIDDEN"),
        (403, "FORBIDDEN"),
    ]
    assert read_card(api, card1)["draft"] is None
    assert read_card(api, card1)["status"] == "open"


def test_c218_reasoning_is_1_to_2000_characters(board):
    """C-218: reasoning of 2001 characters or a missing reasoning is 400; 2000 is accepted."""
    api = board()
    held(api)
    card = ask(api, blocking=False)
    overseer = overseer_token(api)

    r = draft(api, overseer, card, "a", "x" * 2001)
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    r = api.post(overseer, f"/api/cards/{card}/draft", {"option": "a"})
    assert (r.status_code, r.json()["error"]) == (400, "BAD_REQUEST")
    assert read_card(api, card)["draft"] is None

    r = draft(api, overseer, card, "a", "y" * 2000)
    assert r.status_code == 200, r.text
    assert read_card(api, card)["draft"]["reasoning"] == "y" * 2000


def test_c218_drafting_leaves_the_card_open_for_the_owner(board):
    """C-218 / L-202: a drafted card stays open and the owner still answers it as the owner."""
    api = board()
    held(api)
    card = ask(api, blocking=True)
    overseer = overseer_token(api)
    assert draft(api, overseer, card, "b").status_code == 200
    assert [c["id"] for c in api.cards("open")] == [card]

    r = api.answer(card, "a")
    assert r.status_code == 200, r.text
    c = r.json()["card"]
    assert c["status"] == "answered"
    assert c["answer"] == "a"
    assert c["answered_by"] == "owner"
    assert api.target("C-1.test")["state"] == "claimed"


def test_c218_a_card_of_another_project_is_unknown(board):
    """C-218 / R-203: the overseer of another project gets 404 UNKNOWN_CARD for main's card."""
    api = board()
    held(api)
    card = ask(api, blocking=False)
    r = api.post("owner", "/api/projects", {"id": "cafe", "repo": "https://github.com/acme/cafe"})
    assert r.status_code == 201, r.text
    cafe_overseer = r.json()["tokens"]["overseer"]

    r = draft(api, cafe_overseer, card, "a")
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_CARD")
    assert read_card(api, card)["draft"] is None
