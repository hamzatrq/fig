"""C-211: read one item."""


def test_e297_reading_buildable_item(board):
    """E-297: reading a buildable item."""
    api = board()
    api.publish()
    r = api.get("owner", "/api/items/C-1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["item"]["id"] == "C-1"
    assert body["item"]["kind"] == "contract"
    assert body["item"]["module"] == "orders"
    assert [e["id"] for e in body["examples"]] == ["E-1", "E-2"]
    for e in body["examples"]:
        assert e["title"]
        assert e["body"]
    assert body["used_by"] == ["C-2", "S-1", "E-1", "E-2"]
    assert body["targets"] == {"test": "ready", "build": "blocked"}


def test_e298_reading_other_items(board):
    """E-298: reading other items."""
    api = board()
    api.publish()
    r = api.get("owner", "/api/items/EN-1")
    assert r.status_code == 200, r.text
    assert r.json()["targets"] is None
    assert r.json()["used_by"] == ["L-1", "R-1", "C-1", "C-3"]
    r = api.get("owner", "/api/items/C-3")
    assert r.status_code == 200, r.text
    assert r.json()["targets"] is None
    r = api.get("owner", "/api/items/C-99")
    assert r.status_code == 404
    assert r.json()["error"] == "UNKNOWN_ITEM"
