"""S-503: the Projects view (E-519 .. E-523).

"The project `cafe`" is a project the owner made with `id` `cafe` and `repo`
`https://github.com/acme/cafe` (`POST /api/projects`). The view lists projects in
order of creation, so the first project `main` comes first and `cafe` second;
the form "New project" is under the list, so its fields come after theirs.
"""
import re

from playwright.sync_api import expect

LAUNCHER = "tok-launcher"
TOKEN = re.compile(r"fig_[a-z0-9]{40}")


def connect(page, live):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_role("link", name="Coverage")).to_be_visible()


def go_to_projects(page):
    page.get_by_role("link", name="Projects").click()
    expect(page.get_by_text("New project").first).to_be_visible()


def make_cafe(live) -> dict:
    r = live.post("owner", "/api/projects", {"id": "cafe", "repo": "https://github.com/acme/cafe"})
    assert r.status_code == 201, r.text
    return r.json()["tokens"]


def projects(live, role="owner") -> dict:
    r = live.get(role, "/api/projects")
    assert r.status_code == 200, r.text
    return {p["id"]: p for p in r.json()["projects"]}


def switch(page, name):
    return (page.get_by_role("switch", name=name)
            .or_(page.get_by_role("checkbox", name=name))
            .or_(page.get_by_role("button", name=name)))


def tokens_shown(page) -> list[str]:
    return TOKEN.findall(page.inner_text("body"))


def poll(fn, timeout=10.0):
    import time
    deadline = time.time() + timeout
    while True:
        value = fn()
        if value or time.time() > deadline:
            return value
        time.sleep(0.2)


def test_e519_making_a_project_in_the_console(page, live_board):
    """E-519: Create shows the three tokens once; after Done the list shows Cafe with cafe."""
    live = live_board()
    connect(page, live)
    go_to_projects(page)

    page.get_by_label("Project ID").fill("cafe")
    page.get_by_label("Name").last.fill("Cafe")
    page.get_by_label("Repository").last.fill("https://github.com/acme/cafe")
    page.get_by_role("button", name="Create").click()

    expect(page.get_by_text("Shown once. Copy it now.").first).to_be_visible()
    for label in ("Author token", "Worker token", "Overseer token"):
        expect(page.get_by_text(label, exact=True)).to_be_visible()
    shown = tokens_shown(page)
    assert len(set(shown)) == 3, shown
    for token in shown:  # the tokens shown are cafe's own
        assert list(projects(live, token)) == ["cafe"]

    page.get_by_role("button", name="Done").click()
    expect(page.get_by_text("Shown once. Copy it now.")).to_have_count(0)
    assert tokens_shown(page) == []
    expect(page.get_by_text("Cafe", exact=True).first).to_be_visible()
    expect(page.get_by_text(re.compile(r"\bcafe\b")).first).to_be_visible()
    assert projects(live)["cafe"]["repo"] == "https://github.com/acme/cafe"
    assert projects(live)["cafe"]["name"] == "Cafe"

    page.reload()
    page.get_by_role("link", name="Projects").click()
    expect(page.get_by_text("Cafe", exact=True).first).to_be_visible()
    assert tokens_shown(page) == []


def test_s503_every_project_in_order_with_its_fields(page, live_board):
    """S-503: each project shows name, ID, Repository and Branch, in order of creation."""
    live = live_board()
    make_cafe(live)
    connect(page, live)
    go_to_projects(page)

    repos = page.get_by_label("Repository")
    branches = page.get_by_label("Branch")
    expect(repos.nth(1)).to_have_value("https://github.com/acme/cafe")
    expect(branches.nth(0)).to_have_value("main")
    expect(branches.nth(1)).to_have_value("main")
    expect(repos.nth(0)).to_have_value("")
    text = page.inner_text("body")
    assert re.search(r"\bmain\b", text) and re.search(r"\bcafe\b", text)
    assert re.search(r"\bmain\b", text).start() < re.search(r"\bcafe\b", text).start()
    for name in ("New author token", "New worker token", "New overseer token"):
        expect(page.get_by_role("button", name=name)).to_have_count(2)


def test_e520_a_project_the_board_refuses(page, live_board):
    """E-520: a taken ID, then an ID of the wrong form."""
    live = live_board()
    make_cafe(live)
    connect(page, live)
    go_to_projects(page)

    page.get_by_label("Project ID").fill("cafe")
    page.get_by_role("button", name="Create").click()
    expect(page.get_by_text("That project ID is taken.")).to_be_visible()

    page.get_by_label("Project ID").fill("x")
    page.get_by_role("button", name="Create").click()
    expect(page.get_by_text("Check the fields.")).to_be_visible()
    assert sorted(projects(live)) == ["cafe", "main"]
    assert tokens_shown(page) == []


def test_e521_changing_a_project_in_the_console(page, live_board):
    """E-521: the two switches and Save change cafe's delegate, launch and repo."""
    live = live_board()
    make_cafe(live)
    connect(page, live)
    go_to_projects(page)

    switch(page, "Overseer may answer for me").nth(1).click()
    switch(page, "Start workers automatically").nth(1).click()
    repo = page.get_by_label("Repository").nth(1)
    repo.fill("https://github.com/acme/cafe2")
    page.get_by_role("button", name="Save").nth(1).click()

    assert poll(lambda: projects(live)["cafe"]["repo"] == "https://github.com/acme/cafe2")
    cafe = projects(live)["cafe"]
    assert cafe["delegate"] is True
    assert cafe["launch"] is True
    main = projects(live)["main"]
    assert main["delegate"] is False and main["launch"] is False


def test_s503_save_also_saves_the_branch(page, live_board):
    """S-503: "Save" saves both Repository and Branch."""
    live = live_board()
    make_cafe(live)
    connect(page, live)
    go_to_projects(page)

    page.get_by_label("Branch").nth(1).fill("dev")
    page.get_by_role("button", name="Save").nth(1).click()

    assert poll(lambda: projects(live)["cafe"]["branch"] == "dev")
    assert projects(live)["cafe"]["repo"] == "https://github.com/acme/cafe"


def test_e522_a_new_token_in_the_console(page, live_board):
    """E-522: "New worker token" shows a new token once; the old one is refused."""
    live = live_board()
    t1 = make_cafe(live)["worker"]
    assert live.get(t1, "/api/projects").status_code == 200
    connect(page, live)
    go_to_projects(page)

    page.get_by_role("button", name="New worker token").nth(1).click()

    expect(page.get_by_text("Worker token", exact=True)).to_be_visible()
    expect(page.get_by_text("Shown once. Copy it now.").first).to_be_visible()
    shown = tokens_shown(page)
    assert len(shown) == 1 and shown[0] != t1, shown
    assert live.get(t1, "/api/projects").status_code == 401
    assert list(projects(live, shown[0])) == ["cafe"]

    page.get_by_role("button", name="Done").click()
    assert tokens_shown(page) == []


def test_e523_workers_that_are_running(page, live_board, tokens):
    """E-523: cafe shows "Workers running: claude-1"; main shows no such line."""
    tokens["launcher"] = LAUNCHER
    live = live_board()
    make_cafe(live)
    r = live.post(LAUNCHER, "/api/sessions", {"project": "cafe", "vendor": "anthropic"})
    assert r.status_code == 201, r.text
    connect(page, live)
    go_to_projects(page)

    expect(page.get_by_text("Workers running: claude-1")).to_be_visible()
    expect(page.get_by_text(re.compile("Workers running"))).to_have_count(1)
