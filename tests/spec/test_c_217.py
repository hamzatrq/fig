"""C-217: projects are kept apart (E-709 .. E-712).

"The project `cafe`" is made by the owner with `repo` https://github.com/acme/cafe;
its tokens are the ones the board answers with when it is made.
"""
from conftest import GOOD_COMMIT, VENDORS

CAFE_REPO = "https://github.com/acme/cafe"


def make_cafe(api) -> dict:
    r = api.post("owner", "/api/projects", {"id": "cafe", "repo": CAFE_REPO})
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def published_in_both(api) -> dict:
    cafe = make_cafe(api)
    assert api.publish().status_code == 200
    assert api.publish(role=cafe["author"]).status_code == 200
    return cafe


def claim(api, token, worker, target=None):
    body = {"worker": worker, "vendor": VENDORS[worker]}
    if target is not None:
        body["target"] = target
    return api.post(token, "/api/claims", body)


def hand_in(api, token, worker, target) -> int:
    r = claim(api, token, worker, target)
    assert r.status_code == 200 and r.json()["target"]["id"] == target, r.text
    r = api.post(token, "/api/submissions", {"worker": worker, "target": target, "commit": GOOD_COMMIT})
    assert r.status_code == 200, r.text
    return r.json()["submission"]["id"]


def states(api, role, project=None) -> dict:
    r = api.get(role, "/api/targets", {"project": project} if project else None)
    assert r.status_code == 200, r.text
    return {t["id"]: t["state"] for t in r.json()["targets"]}


def status(api, role, project=None) -> dict:
    r = api.get(role, "/api/status", {"project": project} if project else None)
    assert r.status_code == 200, r.text
    return r.json()


def test_e709_two_projects_do_not_see_each_others_work(board):
    """E-709: the same worker claims C-1.test in each project; each status counts one claimed."""
    api = board()
    cafe = published_in_both(api)

    r = claim(api, "worker", "ann")
    assert r.status_code == 200, r.text
    assert r.json()["target"]["id"] == "C-1.test"
    r = claim(api, cafe["worker"], "ann")
    assert r.status_code == 200, r.text
    assert r.json()["target"]["id"] == "C-1.test"

    assert status(api, "owner")["counts"]["claimed"] == 1
    assert status(api, "owner", "cafe")["counts"]["claimed"] == 1
    assert states(api, "owner")["C-1.test"] == "claimed"
    assert states(api, "owner", "cafe")["C-1.test"] == "claimed"


def test_e710_the_owner_names_the_project(board):
    """E-710: the owner reads the first project by default, another by name, and an unknown one is 404."""
    api = board()
    make_cafe(api)
    assert api.publish().status_code == 200

    assert status(api, "owner")["items_total"] == 3
    assert status(api, "owner", "cafe")["revision"] is None
    r = api.get("owner", "/api/status", {"project": "tea"})
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_PROJECT")


def test_e711_a_project_token_cannot_name_another_project(board):
    """E-711: cafe's worker token is refused on main and reads cafe's six targets."""
    api = board()
    cafe = published_in_both(api)

    r = api.get(cafe["worker"], "/api/targets", {"project": "main"})
    assert (r.status_code, r.json()["error"]) == (403, "FORBIDDEN")
    r = api.get(cafe["worker"], "/api/targets", {"project": "cafe"})
    assert r.status_code == 200, r.text
    assert len(r.json()["targets"]) == 6


def test_r203_a_project_token_naming_no_project(board):
    """C-217 / R-203: a project token naming a project that does not exist is 404 UNKNOWN_PROJECT."""
    api = board()
    cafe = published_in_both(api)
    r = api.get(cafe["worker"], "/api/targets", {"project": "tea"})
    assert (r.status_code, r.json()["error"]) == (404, "UNKNOWN_PROJECT")
    r = api.get(cafe["worker"], "/api/targets")
    assert r.status_code == 200, r.text
    assert len(r.json()["targets"]) == 6


def test_e712_the_judges_queue_spans_projects(board):
    """E-712: the queue lists both projects' submissions in ID order; a verdict changes only its project."""
    api = board()
    cafe = published_in_both(api)
    first = hand_in(api, "worker", "ann", "C-1.test")
    second = hand_in(api, cafe["worker"], "oz", "C-1.test")
    assert first < second

    r = api.get("runner", "/api/judge/queue")
    assert r.status_code == 200, r.text
    queue = r.json()["queue"]
    assert [e["submission"] for e in queue] == [first, second]
    assert (queue[0]["project"], queue[0]["repo"]) == ("main", None)
    assert (queue[1]["project"], queue[1]["repo"]) == ("cafe", CAFE_REPO)
    assert queue[0]["target"] == queue[1]["target"] == "C-1.test"

    r = api.verdict(second, "pass", locks={"tests/spec/test_c_1.py": "f" * 40})
    assert r.status_code == 200, r.text
    assert states(api, "owner", "cafe")["C-1.test"] == "verified"
    assert states(api, "owner")["C-1.test"] == "submitted"

    r = api.get("runner", "/api/judge/queue")
    assert [e["submission"] for e in r.json()["queue"]] == [first]


def test_c217_ids_are_counted_across_the_board(board):
    """C-217 / EN-209: card and submission IDs are counted across projects, so none is shared."""
    api = board()
    cafe = published_in_both(api)
    s1 = hand_in(api, "worker", "ann", "C-1.test")
    s2 = hand_in(api, cafe["worker"], "ann", "C-1.test")
    assert s1 != s2

    assert claim(api, "worker", "oz", "C-2.test").status_code == 200
    assert claim(api, cafe["worker"], "oz", "C-2.test").status_code == 200
    q = {"worker": "oz", "target": "C-2.test", "question": "Which fee applies to gift orders?",
         "options": [{"key": "a", "label": "Standard fee"}, {"key": "b", "label": "No fee"}],
         "recommended": "a"}
    r1 = api.post("worker", "/api/questions", q)
    r2 = api.post(cafe["worker"], "/api/questions", q)
    assert r1.status_code == 201 and r2.status_code == 201, (r1.text, r2.text)
    c1, c2 = r1.json()["card"]["id"], r2.json()["card"]["id"]
    assert c1 != c2

    main_cards = api.get("owner", "/api/cards").json()["cards"]
    cafe_cards = api.get("owner", "/api/cards", {"project": "cafe"}).json()["cards"]
    assert [c["id"] for c in main_cards] == [c1]
    assert [c["id"] for c in cafe_cards] == [c2]
    assert [c["id"] for c in api.get(cafe["worker"], "/api/cards").json()["cards"]] == [c2]


def test_c217_publishing_one_project_leaves_the_other(board):
    """C-217: a spec published in cafe does not change main, and the owner can publish by naming the project."""
    api = board()
    make_cafe(api)
    assert api.publish().status_code == 200
    r = api.post("owner", "/api/spec?project=cafe", {"revision": "c1", "files": api._sample_files})
    assert r.status_code == 200, r.text
    assert status(api, "owner")["revision"] == "r1"
    assert status(api, "owner", "cafe")["revision"] == "c1"
    assert len(states(api, "owner", "cafe")) == 6


def test_c217_worker_names_belong_to_a_project(board):
    """C-217: holding a target in one project does not count against the same name in another."""
    api = board()
    cafe = published_in_both(api)
    assert claim(api, "worker", "ann", "C-1.test").status_code == 200
    r = claim(api, cafe["worker"], "ann", "C-2.test")
    assert r.status_code == 200, r.text
    assert r.json()["target"]["id"] == "C-2.test"
    # Within main, ann still holds C-1.test and may not take another.
    r = claim(api, "worker", "ann", "C-2.test")
    assert (r.status_code, r.json()["error"]) == (409, "ALREADY_HOLDING")
