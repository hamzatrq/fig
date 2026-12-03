"""C-209: coverage and status."""

STATES = ["blocked", "ready", "claimed", "submitted", "waiting", "verified", "escalated"]


def test_e290_status_before_any_spec(board):
    """E-290: status before any spec."""
    api = board()
    s = api.status()
    assert s["revision"] is None
    assert s["journeys"] == []
    assert s["recent"] == []
    assert s["items_total"] == 0
    for state in STATES:
        assert s["counts"][state] == 0


def test_e291_status_of_fresh_publish(board):
    """E-291: status of a freshly published spec."""
    api = board()
    assert api.publish(revision="r1").status_code == 200
    s = api.status()
    assert s["revision"] == "r1"
    assert s["counts"]["ready"] == 3
    assert s["counts"]["blocked"] == 3
    assert s["items_total"] == 3
    assert s["items_verified"] == 0
    assert [j["id"] for j in s["journeys"]] == ["J-1", "J-2", "J-3"]
    j1, j2, j3 = s["journeys"]
    assert [i["id"] for i in j1["items"]] == ["C-1", "S-1"]
    assert [i["id"] for i in j2["items"]] == ["C-2", "S-1"]
    assert j3["status"] == "later"
    assert len(j3["items"]) == 1
    c3 = j3["items"][0]
    assert c3["id"] == "C-3"
    assert c3["test"] is None
    assert c3["build"] is None
    assert s["cards_open"] == 0
    assert s["question_budget"] == 20


def test_e292_verified_counted_recent_newest_first(board):
    """E-292: verified items are counted and recent activity is newest first."""
    api = board()
    api.publish()
    api.verify("ann", "C-1.test")
    api.verify("oz", "C-1.build")
    s = api.status()
    assert s["items_verified"] == 1
    j1 = next(j for j in s["journeys"] if j["id"] == "J-1")
    assert j1["items_verified"] == 1
    assert j1["items_total"] == 2
    first = s["recent"][0]
    assert first["kind"] == "passed"
    assert first["target"] == "C-1.build"
