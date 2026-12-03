"""C-212: public endpoints and access control."""


def test_e300_public_endpoints(board):
    """E-300: the public endpoints need no token."""
    api = board()
    r = api.get(None, "/healthz")
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    r = api.get(None, "/")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")


def test_e301_unknown_token(board):
    """E-301: everything else needs a known token."""
    api = board()
    for role in (None, "wrong"):
        r = api.get(role, "/api/status")
        assert r.status_code == 401
        body = r.json()
        assert body["error"] == "UNAUTHORIZED"
        assert body["message"]


def test_e302_requests_in_wrong_form(board):
    """E-302: requests in the wrong form."""
    api = board()
    api.publish()
    bodies = [
        api.post("worker", "/api/claims", json=["ann"]),
        api.post("worker", "/api/claims", json={"vendor": "anthropic"}),
        api.post("worker", "/api/claims", json={"worker": "ann smith", "vendor": "anthropic"}),
    ]
    for r in bodies:
        assert r.status_code == 400, r.text
        assert r.json()["error"] == "BAD_REQUEST"
