"""C-219: what the overseer did for the owner (E-717, E-718).

"The overseer" is a request made with the `overseer` token of `main`, which the
owner gets with `POST /api/projects/main/tokens`; `delegate` is switched with
`PATCH /api/projects/main`.
"""
from conftest import edit

NOTE = "Matches the fee table."


def overseer_token(api, project="main") -> str:
    r = api.post("owner", f"/api/projects/{project}/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def set_delegate(api, value=True) -> None:
    r = api.http.patch("/api/projects/main", headers=api.headers("owner"), json={"delegate": value})
    assert r.status_code == 200, r.text


def actions(api, role="owner", project=None) -> list:
    r = api.get(role, "/api/actions", {"project": project} if project else None)
    assert r.status_code == 200, r.text
    return r.json()["actions"]


def open_simple_question(api) -> int:
    r = api.claim("ann", "C-1.test")
    assert r.status_code == 200, r.text
    r = api.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    return r.json()["card"]["id"]


def test_e717_the_list_of_what_the_overseer_did(board, clock, sample_files):
    """E-717: an answer and a publish by the overseer are listed, the last first."""
    api = board()
    set_delegate(api)
    assert api.publish(revision="r1").status_code == 200
    card = open_simple_question(api)
    overseer = overseer_token(api)

    clock.advance(minutes=1)
    r = api.answer(card, "a", note=NOTE, role=overseer)
    assert r.status_code == 200, r.text
    answered_at = clock.iso()
    clock.advance(minutes=1)
    r = api.publish(files=sample_files, revision="r2", role=overseer)
    assert r.status_code == 200, r.text
    published_at = clock.iso()

    listed = actions(api)
    assert len(listed) == 2
    published, answered = listed
    assert published["kind"] == "published"
    assert published["text"] == "Published r2: 0 created, 0 changed, 0 removed"
    assert published["card"] is None
    assert published["at"] == published_at
    assert answered["kind"] == "answered"
    assert answered["card"] == card
    assert answered["text"] == f'Answered card {card} with "Standard fee": {NOTE}'
    assert answered["at"] == answered_at
    assert answered["id"] < published["id"]


def test_e718_what_is_not_an_action(board, sample_files):
    """E-718: owner answers, author publishes and a refused overseer publish record nothing."""
    api = board()
    assert api.publish().status_code == 200
    card = open_simple_question(api)
    overseer = overseer_token(api)

    assert api.answer(card, "a").status_code == 200
    assert api.publish(revision="r2").status_code == 200
    broken = dict(sample_files)
    edit(broken, "modules/orders/contracts.md", "Uses: EN-1, L-1, R-1, I-1", "Uses: EN-1, L-1, R-1, I-1, R-99")
    r = api.publish(files=broken, revision="r3", role=overseer)
    assert r.status_code == 422, r.text

    r = api.get("owner", "/api/actions")
    assert r.status_code == 200, r.text
    assert r.json() == {"actions": []}


def test_c219_counts_in_the_published_action(board, sample_files):
    """C-219 / EN-211: a published action names the counts of created, changed and removed targets."""
    api = board()
    overseer = overseer_token(api)
    r = api.publish(revision="r1", role=overseer)
    assert r.status_code == 200, r.text
    assert actions(api)[0]["text"] == "Published r1: 6 created, 0 changed, 0 removed"

    edited = dict(sample_files)
    edit(edited, "modules/orders/contracts.md", "fixes its fee", "sets its fee")
    r = api.publish(files=edited, revision="r2", role=overseer)
    assert r.status_code == 200, r.text
    body = r.json()
    expected = (f"Published r2: {len(body['created'])} created, {len(body['changed'])} changed, "
                f"{len(body['removed'])} removed")
    assert len(body["changed"]) > 0
    listed = actions(api)
    assert [a["kind"] for a in listed] == ["published", "published"]
    assert listed[0]["text"] == expected


def test_c219_who_may_read_the_actions(board):
    """C-219: every role that may read cards reads the actions; no token is 401."""
    api = board()
    overseer = overseer_token(api)
    for role in ("owner", "author", "worker", "runner", overseer):
        r = api.get(role, "/api/actions")
        assert r.status_code == 200, (role, r.text)
        assert r.json() == {"actions": []}
    r = api.get(None, "/api/actions")
    assert (r.status_code, r.json()["error"]) == (401, "UNAUTHORIZED")


def test_c219_each_project_has_its_own_actions(board):
    """C-219 / EN-211: actions belong to one project."""
    api = board()
    overseer = overseer_token(api)
    assert api.publish(revision="r1", role=overseer).status_code == 200
    r = api.post("owner", "/api/projects", {"id": "cafe"})
    assert r.status_code == 201, r.text
    cafe = r.json()["tokens"]

    assert len(actions(api)) == 1
    assert actions(api, project="cafe") == []
    assert actions(api, role=cafe["worker"]) == []
    r = api.get(cafe["worker"], "/api/actions", {"project": "main"})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
