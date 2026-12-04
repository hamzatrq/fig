"""C-207: read cards."""

CARD_FIELDS = {"id", "kind", "status", "target", "worker", "question", "options", "recommended",
               "flip", "blocking", "detail", "answer", "note", "answered_by", "draft",
               "created_at", "answered_at"}


def setup_two_cards(api):
    api.publish()
    assert api.claim("ann", "C-1.test").status_code == 200
    ids = []
    for _ in range(2):
        r = api.ask("ann", "C-1.test")
        assert r.status_code == 201, r.text
        ids.append(r.json()["card"]["id"])
    return ids


def test_e270_listing_cards(board):
    """E-270: listing cards."""
    api = board()
    first, second = setup_two_cards(api)
    assert api.answer(first, "a").status_code == 200
    r = api.get("worker", "/api/cards")
    assert r.status_code == 200
    assert [c["id"] for c in r.json()["cards"]] == [first, second]
    r = api.get("worker", "/api/cards", {"status": "open"})
    assert r.status_code == 200
    assert [c["id"] for c in r.json()["cards"]] == [second]
    answered = api.get("worker", f"/api/cards/{first}").json()["card"]
    assert answered["status"] == "answered"
    assert answered["answered_by"] == "owner"
    assert answered["draft"] is None
    r = api.get("worker", "/api/cards", {"status": "bogus"})
    assert r.status_code == 400
    assert r.json()["error"] == "BAD_REQUEST"


def test_e271_reading_one_card(board):
    """E-271: reading one card."""
    api = board()
    api.publish()
    assert api.claim("ann", "C-1.test").status_code == 200
    card = api.ask("ann", "C-1.test").json()["card"]
    r = api.get("worker", f"/api/cards/{card['id']}")
    assert r.status_code == 200
    assert r.json()["card"]["id"] == card["id"]
    assert r.json()["card"]["question"] == card["question"]
    # EN-202: a card carries every field of the entity; nothing drafted yet.
    assert CARD_FIELDS <= set(r.json()["card"])
    assert r.json()["card"]["draft"] is None
    assert r.json()["card"]["answered_by"] is None
    r = api.get("worker", "/api/cards/999")
    assert r.status_code == 404
    assert r.json()["error"] == "UNKNOWN_CARD"
