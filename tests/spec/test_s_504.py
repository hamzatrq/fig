"""S-504: the Connections view (E-524, E-525).

The view shows three rows, "Claude", "Codex" and "GitHub", in that order, each
with one hidden-text (password) field. A row here is the outermost element
around its field that holds no other row's field.
"""
import re

from playwright.sync_api import expect

LAUNCHER = "tok-launcher"
ROWS = {"Claude": 0, "Codex": 1, "GitHub": 2}
NAMES = {"Claude": "claude", "Codex": "codex", "GitHub": "github"}


def connect(page, live):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_role("link", name="Coverage")).to_be_visible()


def go_to_connections(page):
    page.get_by_role("link", name="Connections").click()
    expect(page.locator("input[type=password]")).to_have_count(3)


def row(page, label):
    field = page.locator("input[type=password]").nth(ROWS[label])
    return field.locator("xpath=ancestor::*[count(.//input[@type='password'])=1][last()]")


def field(page, label):
    return page.locator("input[type=password]").nth(ROWS[label])


def connections(live) -> dict:
    r = live.get("owner", "/api/connections")
    assert r.status_code == 200, r.text
    return {c["name"]: c for c in r.json()["connections"]}


def assert_value_nowhere(page, value):
    assert value not in page.inner_text("body")
    assert value not in page.content()
    values = page.locator("input, textarea").evaluate_all("els => els.map(e => e.value)")
    assert all(value not in v for v in values), values


def test_e524_connecting_claude(page, live_board):
    """E-524: Save connects Claude without ever showing the value; Remove forgets it."""
    live = live_board()
    connect(page, live)
    go_to_connections(page)

    for label in ROWS:
        expect(row(page, label)).to_contain_text(label)
        expect(row(page, label)).to_contain_text("Not connected")
    expect(page.get_by_role("button", name="Remove")).to_have_count(0)

    field(page, "Claude").fill("sk-ant-oat01-e524")
    row(page, "Claude").get_by_role("button", name="Save").click()

    expect(row(page, "Claude")).to_contain_text(re.compile(r"Connected, updated .*\d"))
    expect(row(page, "Codex")).to_contain_text("Not connected")
    expect(row(page, "GitHub")).to_contain_text("Not connected")
    assert connections(live)["claude"]["set"] is True
    assert_value_nowhere(page, "sk-ant-oat01-e524")

    page.reload()
    go_to_connections(page)
    expect(row(page, "Claude")).to_contain_text(re.compile(r"Connected, updated .*\d"))
    assert_value_nowhere(page, "sk-ant-oat01-e524")

    row(page, "Claude").get_by_role("button", name="Remove").click()
    expect(row(page, "Claude")).to_contain_text("Not connected")
    assert connections(live)["claude"]["set"] is False
    expect(page.get_by_role("button", name="Remove")).to_have_count(0)


def test_s504_each_row_saves_its_own_connection(page, live_board, tokens):
    """S-504: "Save" in a row saves what was typed as that row's connection."""
    tokens["launcher"] = LAUNCHER
    live = live_board()
    connect(page, live)
    go_to_connections(page)

    field(page, "Codex").fill('{"tokens": "codex-s504-secret"}')
    row(page, "Codex").get_by_role("button", name="Save").click()
    expect(row(page, "Codex")).to_contain_text("Connected, updated")
    field(page, "GitHub").fill("ghp-s504")
    row(page, "GitHub").get_by_role("button", name="Save").click()
    expect(row(page, "GitHub")).to_contain_text("Connected, updated")
    expect(row(page, "Claude")).to_contain_text("Not connected")

    r = live.get(LAUNCHER, "/api/connections")
    assert r.status_code == 200, r.text
    values = {c["name"]: c.get("value") for c in r.json()["connections"]}
    assert values == {"claude": None, "codex": '{"tokens": "codex-s504-secret"}', "github": "ghp-s504"}
    expect(row(page, "Codex").get_by_role("button", name="Remove")).to_have_count(1)
    expect(row(page, "Claude").get_by_role("button", name="Remove")).to_have_count(0)
    assert_value_nowhere(page, "ghp-s504")
    assert_value_nowhere(page, "codex-s504-secret")


def test_s504_a_connection_set_elsewhere_shows_as_connected(page, live_board):
    """S-504: a row reflects the board's connection, without its value."""
    live = live_board()
    r = live.http.put("/api/connections/github", headers=live.headers("owner"), json={"value": "gh-elsewhere"})
    assert r.status_code == 200, r.text
    connect(page, live)
    go_to_connections(page)

    expect(row(page, "GitHub")).to_contain_text(re.compile(r"Connected, updated .*\d"))
    expect(row(page, "Claude")).to_contain_text("Not connected")
    assert_value_nowhere(page, "gh-elsewhere")


def test_e525_help_for_each_connection(page, live_board):
    """E-525: one line of help per row."""
    live = live_board()
    connect(page, live)
    go_to_connections(page)

    expect(row(page, "Claude")).to_contain_text("claude setup-token")
    expect(row(page, "Codex")).to_contain_text("codex login --device-auth")
    expect(row(page, "Codex")).to_contain_text("~/.codex/auth.json")
    expect(row(page, "GitHub")).to_contain_text("read and push")
    expect(row(page, "Claude")).to_contain_text("on your computer and paste the token.")
    expect(row(page, "GitHub")).to_contain_text(
        "Paste a token that can read and push your projects' repositories.")
