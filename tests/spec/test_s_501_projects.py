"""S-501: the coverage view with projects (E-515, E-516).

"The project `cafe`" is a project the owner made with `id` `cafe` and `repo`
`https://github.com/acme/cafe` (`POST /api/projects`); its name is then `cafe`.
"""
import re

from playwright.sync_api import expect


def connect(page, live, token=None):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(token or live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()


def make_cafe(live) -> dict:
    r = live.post("owner", "/api/projects", {"id": "cafe", "repo": "https://github.com/acme/cafe"})
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def project_list(page):
    return page.get_by_label("Project", exact=True)


def chosen_name(select) -> str:
    return select.evaluate("el => el.options[el.selectedIndex].text").strip()


def test_e515_choosing_a_project(page, live_board):
    """E-515: a "Project" list with main chosen; choosing cafe shows its (empty) coverage and is remembered."""
    live = live_board()
    assert live.publish().status_code == 200
    make_cafe(live)
    connect(page, live)

    expect(page.get_by_text("0 of 3 items verified")).to_be_visible()
    select = project_list(page)
    expect(select).to_be_visible()
    names = [t.strip() for t in select.locator("option").all_inner_texts()]
    assert names == ["main", "cafe"]
    assert chosen_name(select) == "main"

    select.select_option(label="cafe")
    expect(page.get_by_text("No spec has been published yet.")).to_be_visible()
    expect(page.get_by_text("0 of 3 items verified")).to_have_count(0)

    page.reload()
    expect(page.get_by_text("No spec has been published yet.")).to_be_visible()
    assert chosen_name(project_list(page)) == "cafe"


def test_s501_the_chosen_project_is_named_in_every_request(page, live_board):
    """S-501 / EN-501: requests for Coverage and Inbox name the chosen project with `project`."""
    live = live_board()
    assert live.publish().status_code == 200
    make_cafe(live)
    requests: list[str] = []
    page.on("request", lambda req: requests.append(req.url))
    connect(page, live)
    expect(page.get_by_text("0 of 3 items verified")).to_be_visible()

    requests.clear()
    project_list(page).select_option(label="cafe")
    expect(page.get_by_text("No spec has been published yet.")).to_be_visible()
    page.get_by_role("link", name=re.compile(r"^Inbox")).click()
    page.wait_for_timeout(1500)

    api = [u for u in requests if "/api/" in u and re.search(r"/api/(status|coverage|cards|items)", u)]
    assert api, requests
    assert all(re.search(r"[?&]project=cafe(&|$)", u) for u in api), api


def test_s501_coverage_follows_the_chosen_project(page, live_board):
    """S-501: with cafe chosen, the view shows cafe's spec and states, not main's."""
    live = live_board()
    assert live.publish().status_code == 200
    cafe = make_cafe(live)
    assert live.publish(role=cafe["author"]).status_code == 200
    live.verify("ann", "C-1.test")  # in main
    connect(page, live)

    c1 = page.get_by_role("button").filter(has_text=re.compile(r"\bC-1\b"))
    expect(c1).to_contain_text("Tests: verified")
    project_list(page).select_option(label="cafe")
    expect(c1).to_contain_text("Tests: ready")
    assert "Tests: verified" not in page.inner_text("body")


def test_e516_one_project_needs_no_choosing(page, live_board):
    """E-516: with only the first project there is no "Project" list; the four links are shown."""
    live = live_board()
    assert live.publish().status_code == 200
    connect(page, live)

    expect(page.get_by_text("0 of 3 items verified")).to_be_visible()
    assert project_list(page).count() == 0
    for name in ("Coverage", "Inbox", "Projects", "Connections"):
        expect(page.get_by_role("link", name=re.compile(rf"^{name}"))).to_be_visible()
