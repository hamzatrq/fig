"""Acceptance tests for C-216: change a project and rotate its tokens (E-707, E-708)."""

from __future__ import annotations

import re

TOKEN_RE = re.compile(r"^fig_[a-z0-9]{40}$")


def patch(api, role, path: str, json=None):
    return api.http.patch(path, headers=api.headers(role), json=json)


def make_project(api, project_id: str = "cafe", **extra) -> tuple[dict, dict]:
    body = {"id": project_id, **extra}
    r = api.post("owner", "/api/projects", body)
    assert r.status_code == 201, r.text
    data = r.json()
    return data["project"], data["tokens"]


def test_e707_changing_a_project(board):
    """E-707: PATCH /api/projects/<ID> updates given fields, keeps omitted ones, rejects bad values and unknown IDs."""
    api = board()
    created, _ = make_project(api, "cafe")

    r = patch(api, "owner", "/api/projects/cafe", {
        "repo": "https://github.com/acme/cafe2",
        "delegate": True,
        "launch": True,
    })
    assert r.status_code == 200, r.text
    proj = r.json()["project"]
    assert proj["id"] == "cafe"
    assert proj["name"] == "cafe"
    assert proj["repo"] == "https://github.com/acme/cafe2"
    assert proj["branch"] == "main"
    assert proj["delegate"] is True
    assert proj["launch"] is True
    assert proj["created_at"] == created["created_at"]

    # Bad field type -> 400 BAD_REQUEST.
    bad = patch(api, "owner", "/api/projects/cafe", {"delegate": "yes"})
    assert bad.status_code == 400, bad.text
    assert bad.json()["error"] == "BAD_REQUEST"

    # Unknown project -> 404 UNKNOWN_PROJECT.
    missing = patch(api, "owner", "/api/projects/tea", {"delegate": True})
    assert missing.status_code == 404, missing.text
    assert missing.json()["error"] == "UNKNOWN_PROJECT"


def test_e708_a_new_token_replaces_the_old_one(board):
    """E-708: rotating a project's worker token invalidates only the old one; env tokens and other roles still work."""
    api = board()
    _, cafe_tokens = make_project(api, "cafe")
    t1 = cafe_tokens["worker"]

    r = api.post("owner", "/api/projects/cafe/tokens", {"role": "worker"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["role"] == "worker"
    t2 = body["token"]
    assert t2 != t1
    assert TOKEN_RE.fullmatch(t2), t2

    # T2 works for cafe; T1 is now 401 UNAUTHORIZED.
    assert api.get(t2, "/api/status").status_code == 200
    r_old = api.get(t1, "/api/status")
    assert r_old.status_code == 401, r_old.text
    assert r_old.json()["error"] == "UNAUTHORIZED"

    # T2 is still scoped to cafe only.
    r_projs = api.get(t2, "/api/projects")
    assert r_projs.status_code == 200, r_projs.text
    assert [p["id"] for p in r_projs.json()["projects"]] == ["cafe"]

    # cafe's author and overseer tokens still work, and env worker token still works for main.
    assert api.get(cafe_tokens["author"], "/api/status").status_code == 200
    assert api.get(cafe_tokens["overseer"], "/api/status").status_code == 200
    assert api.get("worker", "/api/status").status_code == 200
    assert [p["id"] for p in api.get("worker", "/api/projects").json()["projects"]] == ["main"]

    # Asking for a non-project role such as runner is 400 BAD_REQUEST.
    bad = api.post("owner", "/api/projects/cafe/tokens", {"role": "runner"})
    assert bad.status_code == 400, bad.text
    assert bad.json()["error"] == "BAD_REQUEST"


def test_c216_patch_all_fields_null_repo_and_validation(board):
    """C-216: name, repo (including null and http/file schemes), branch, delegate, and launch update and validate."""
    api = board()
    make_project(api, "cafe", repo="https://github.com/acme/cafe")

    # Update name and branch, clear repo to null.
    r = patch(api, "owner", "/api/projects/cafe", {
        "name": "Cafe App",
        "repo": None,
        "branch": "build/v1",
    })
    assert r.status_code == 200, r.text
    proj = r.json()["project"]
    assert proj["name"] == "Cafe App"
    assert proj["repo"] is None
    assert proj["branch"] == "build/v1"
    assert proj["delegate"] is False
    assert proj["launch"] is False

    # Omitted fields stay as updated when setting repo with file:// and toggling launch.
    r = patch(api, "owner", "/api/projects/cafe", {"repo": "file:///repos/cafe.git", "launch": True})
    assert r.status_code == 200, r.text
    proj = r.json()["project"]
    assert proj["name"] == "Cafe App"
    assert proj["repo"] == "file:///repos/cafe.git"
    assert proj["branch"] == "build/v1"
    assert proj["launch"] is True

    # Persisted when listed via GET /api/projects.
    listed = {p["id"]: p for p in api.get("owner", "/api/projects").json()["projects"]}
    assert listed["cafe"] == proj

    # Invalid field forms are refused with 400 BAD_REQUEST and leave project unchanged.
    invalid_payloads = [
        {"name": ""},
        {"name": "x" * 81},
        {"name": 123},
        {"repo": "git@github.com:acme/cafe.git"},
        {"repo": "ftp://example.com/cafe.git"},
        {"repo": ""},
        {"branch": 123},
        {"launch": "true"},
        {"delegate": 1},
    ]
    for payload in invalid_payloads:
        bad = patch(api, "owner", "/api/projects/cafe", payload)
        assert bad.status_code == 400, (payload, bad.status_code, bad.text)
        assert bad.json()["error"] == "BAD_REQUEST"

    after = {p["id"]: p for p in api.get("owner", "/api/projects").json()["projects"]}
    assert after["cafe"] == proj


def test_c216_rotate_author_overseer_env_tokens_and_unknown_project(board):
    """C-216: rotating author/overseer replaces only that role; rotating main keeps env tokens working; unknown project is 404."""
    api = board()
    _, cafe_tokens = make_project(api, "cafe")

    # Rotate author token.
    r_auth = api.post("owner", "/api/projects/cafe/tokens", {"role": "author"})
    assert r_auth.status_code == 201, r_auth.text
    new_author = r_auth.json()["token"]
    assert TOKEN_RE.fullmatch(new_author)
    assert api.get(cafe_tokens["author"], "/api/status").status_code == 401
    assert api.get(new_author, "/api/status").status_code == 200
    assert api.get(cafe_tokens["worker"], "/api/status").status_code == 200
    assert api.get(cafe_tokens["overseer"], "/api/status").status_code == 200

    # Rotate overseer token.
    r_over = api.post("owner", "/api/projects/cafe/tokens", {"role": "overseer"})
    assert r_over.status_code == 201, r_over.text
    new_overseer = r_over.json()["token"]
    assert TOKEN_RE.fullmatch(new_overseer)
    assert api.get(cafe_tokens["overseer"], "/api/status").status_code == 401
    assert api.get(new_overseer, "/api/status").status_code == 200
    assert api.get(new_author, "/api/status").status_code == 200
    assert api.get(cafe_tokens["worker"], "/api/status").status_code == 200

    # Rotating main's worker token does not affect the environment worker token.
    r_m1 = api.post("owner", "/api/projects/main/tokens", {"role": "worker"})
    assert r_m1.status_code == 201, r_m1.text
    m1 = r_m1.json()["token"]
    assert TOKEN_RE.fullmatch(m1)
    assert api.get(m1, "/api/status").status_code == 200
    assert api.get("worker", "/api/status").status_code == 200

    r_m2 = api.post("owner", "/api/projects/main/tokens", {"role": "worker"})
    assert r_m2.status_code == 201, r_m2.text
    m2 = r_m2.json()["token"]
    assert api.get(m1, "/api/status").status_code == 401
    assert api.get(m2, "/api/status").status_code == 200
    assert api.get("worker", "/api/status").status_code == 200

    # Unknown project -> 404 UNKNOWN_PROJECT; bad roles -> 400 BAD_REQUEST.
    r_missing = api.post("owner", "/api/projects/tea/tokens", {"role": "worker"})
    assert r_missing.status_code == 404, r_missing.text
    assert r_missing.json()["error"] == "UNKNOWN_PROJECT"

    for bad_role in ("owner", "launcher", ""):
        r_bad = api.post("owner", "/api/projects/cafe/tokens", {"role": bad_role})
        assert r_bad.status_code == 400, (bad_role, r_bad.text)
        assert r_bad.json()["error"] == "BAD_REQUEST"


def test_c216_owner_only_access_control(board):
    """C-216: both PATCH /api/projects/<ID> and POST /api/projects/<ID>/tokens allow only the owner role."""
    api = board()
    _, cafe_tokens = make_project(api, "cafe")

    assert patch(api, None, "/api/projects/cafe", {"delegate": True}).status_code == 401
    assert api.post(None, "/api/projects/cafe/tokens", {"role": "worker"}).status_code == 401

    for non_owner in ("author", "worker", "runner",
                      cafe_tokens["author"], cafe_tokens["worker"], cafe_tokens["overseer"]):
        r_patch = patch(api, non_owner, "/api/projects/cafe", {"delegate": True})
        assert r_patch.status_code == 403, (non_owner, r_patch.text)
        assert r_patch.json()["error"] == "FORBIDDEN"

        r_tok = api.post(non_owner, "/api/projects/cafe/tokens", {"role": "worker"})
        assert r_tok.status_code == 403, (non_owner, r_tok.text)
        assert r_tok.json()["error"] == "FORBIDDEN"
