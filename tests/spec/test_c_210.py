"""C-210: list targets."""


def ids(r):
    assert r.status_code == 200, r.text
    return [t["id"] for t in r.json()["targets"]]


def test_e295_listing_and_filtering_targets(board):
    """E-295: listing and filtering targets."""
    api = board()
    api.publish()
    assert api.claim("ann", "C-1.test").status_code == 200
    assert ids(api.get("worker", "/api/targets")) == [
        "C-1.test", "C-1.build", "C-2.test", "C-2.build", "S-1.test", "S-1.build"]
    assert ids(api.get("worker", "/api/targets", {"state": "ready"})) == ["C-2.test", "S-1.test"]
    assert ids(api.get("worker", "/api/targets", {"module": "other"})) == []
    assert ids(api.get("worker", "/api/targets", {"worker": "ann", "state": "claimed"})) == ["C-1.test"]
