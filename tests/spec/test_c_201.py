"""Acceptance tests for C-201: publish a spec."""

from conftest import edit

SIX = ["C-1.test", "C-1.build", "C-2.test", "C-2.build", "S-1.test", "S-1.build"]
ORDERS = "modules/orders/"


def test_e201_first_publish_creates_targets(board):
    """E-201: the first publish creates the targets."""
    api = board()
    r = api.publish(revision="r1")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["items"] == 16
    assert body["unchanged"] == 0
    assert body["changed"] == []
    assert body["removed"] == []
    assert body["created"] == SIX
    states = {t["id"]: t["state"] for t in api.targets()}
    for t in ("C-1.test", "C-2.test", "S-1.test"):
        assert states[t] == "ready"
    for t in ("C-1.build", "C-2.build", "S-1.build"):
        assert states[t] == "blocked"


def test_e202_spec_with_findings_refused(board, sample_files):
    """E-202: a spec with findings is refused and changes nothing."""
    api = board()
    assert api.publish(revision="r1").status_code == 200
    files = dict(sample_files)
    edit(files, ORDERS + "contracts.md", "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, EN-9")
    r = api.publish(files, revision="r2")
    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "SPEC_INVALID"
    assert any(f["code"] == "DANGLING_LINK" for f in body["findings"])
    assert api.status()["revision"] == "r1"


def test_e203_same_spec_again_touches_nothing(board):
    """E-203: publishing the same spec again touches nothing."""
    api = board()
    assert api.publish(revision="r1").status_code == 200
    assert api.claim("ann", "C-1.test").status_code == 200
    r = api.publish(revision="r2")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["unchanged"] == 6
    assert body["created"] == []
    assert body["changed"] == []
    assert body["removed"] == []
    t = api.target("C-1.test")
    assert t["state"] == "claimed"
    assert t["worker"] == "ann"
    assert api.status()["revision"] == "r2"


def test_e204_edit_resets_only_changed_packets(board, sample_files):
    """E-204: an edit resets only the targets whose packet changed."""
    api = board()
    assert api.publish(revision="r1").status_code == 200
    api.verify("ann", "C-1.test")
    api.verify("ann", "C-2.test")
    files = dict(sample_files)
    edit(files, ORDERS + "contracts.md", "and returns the payment", "and refunds the payment")
    r = api.publish(files, revision="r2")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["changed"] == ["C-2.test", "C-2.build"]
    assert body["unchanged"] == 4
    assert api.target("C-1.test")["state"] == "verified"
    t = api.target("C-2.test")
    assert t["state"] == "ready"
    assert t["attempts"] == 0
    assert t["worker"] is None


def test_e205_removing_an_item_removes_its_targets(board, sample_files):
    """E-205: removing an item removes its targets."""
    api = board()
    assert api.publish(revision="r1").status_code == 200
    files = dict(sample_files)
    del files[ORDERS + "screens.md"]
    text = files[ORDERS + "examples.md"]
    idx = text.index("## E-4")
    files[ORDERS + "examples.md"] = text[:idx].rstrip() + "\n"
    r = api.publish(files, revision="r2")
    assert r.status_code == 200, r.text
    assert r.json()["removed"] == ["S-1.test", "S-1.build"]
    assert len(api.targets()) == 4


def test_e206_only_author_and_owner_may_publish(board):
    """E-206: only the author and the owner may publish."""
    api = board()
    r1 = api.publish(role="worker")
    r2 = api.publish(role=None)
    assert r1.status_code == 403
    assert r1.json()["error"] == "FORBIDDEN"
    assert r2.status_code == 401
    assert r2.json()["error"] == "UNAUTHORIZED"
    assert api.publish(role="owner").status_code == 200


def test_e207_limits_are_applied(board):
    """E-207: limits sent with the spec are applied."""
    api = board()
    r = api.publish(limits={"item_words": 5})
    assert r.status_code == 422
    assert any(f["code"] == "ITEM_TOO_LONG" for f in r.json()["findings"])
