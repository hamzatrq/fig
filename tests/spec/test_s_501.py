"""Tests for S-501, the console's coverage view."""

import re

from playwright.sync_api import expect

WAIT = 15000


def connect(page, live, token=None):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(token or live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()


def row(page, item_id):
    return page.get_by_role("button").filter(has_text=re.compile(rf"\b{re.escape(item_id)}\b"))


def test_e501_connecting(page, live_board):
    """E-501: connecting with a wrong and then the right token."""
    live = live_board()
    assert live.publish().status_code == 200
    page.goto(live.url + "/")
    expect(page).to_have_title("fig")
    expect(page.get_by_label("Board token")).to_be_visible()
    expect(page.get_by_role("button", name="Connect")).to_be_visible()
    assert "Shopper places an order" not in page.inner_text("body")

    page.get_by_label("Board token").fill("wrong")
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_text("That token was not accepted.")).to_be_visible()

    page.get_by_label("Board token").fill(live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_text("0 of 3 items verified")).to_be_visible()

    page.reload()
    expect(page.get_by_text("0 of 3 items verified")).to_be_visible()
    assert page.get_by_label("Board token").count() == 0


def test_e502_journeys_items_and_states_in_plain_words(page, live_board):
    """E-502: sections, per-journey counts, item rows, Later section."""
    live = live_board()
    assert live.publish().status_code == 200
    live.verify("ann", "C-1.test")
    r = live.claim("oz", "C-1.build")
    assert r.status_code == 200 and r.json()["target"]
    connect(page, live)

    expect(page.get_by_text("Shopper places an order")).to_be_visible()
    expect(page.get_by_text("Shopper cancels an order")).to_be_visible()
    expect(page.get_by_text("0 of 2 verified")).to_have_count(2)

    c1 = row(page, "C-1")
    expect(c1).to_be_visible()
    expect(c1).to_contain_text("Place an order")
    expect(c1).to_contain_text("Tests: verified")
    expect(c1).to_contain_text("Build: in progress")

    c2 = row(page, "C-2")
    expect(c2).to_contain_text("Tests: ready")
    expect(c2).to_contain_text("Build: waiting on other items")

    expect(page.get_by_text("Later", exact=True)).to_be_visible()
    expect(page.get_by_text("Shopper earns loyalty points")).to_be_visible()
    assert "Not building" not in page.inner_text("body")


def test_e503_opening_an_item_to_know_more(page, live_board):
    """E-503: the detail panel and Close."""
    live = live_board()
    assert live.publish().status_code == 200
    connect(page, live)
    row(page, "C-1").click()

    body_phrase = "places a draft order and fixes its fee"
    expect(page.get_by_text(body_phrase)).to_be_visible()
    text = page.inner_text("body")
    assert "Place an order" in text
    assert "Examples" in text
    assert "A standard order from a non-member costs 5 to deliver" in text
    assert "An express order from a member costs 10 to deliver" in text
    assert "Given a draft order with standard delivery" in text
    assert "Given a draft order with express delivery from a member" in text
    assert "Used by: C-2, S-1, E-1, E-2" in text

    page.get_by_role("button", name="Close").click()
    expect(page.get_by_text(body_phrase)).to_have_count(0)
    text = page.inner_text("body")
    assert "Used by:" not in text
    assert "Given a draft order with standard delivery" not in text


def test_e504_before_any_spec(page, live_board):
    """E-504: a fresh board."""
    live = live_board()
    connect(page, live)
    expect(page.get_by_text("No spec has been published yet.")).to_be_visible()


def test_e505_the_view_follows_the_board_without_a_reload(page, live_board):
    """E-505: a claim shows up within 15 seconds."""
    live = live_board()
    assert live.publish().status_code == 200
    connect(page, live)
    expect(row(page, "C-1")).to_contain_text("Tests: ready")
    r = live.claim("ann", "C-1.test")
    assert r.status_code == 200 and r.json()["target"]
    expect(row(page, "C-1")).to_contain_text("Tests: in progress", timeout=WAIT)
