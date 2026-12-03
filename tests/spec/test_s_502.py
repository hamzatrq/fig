"""Tests for S-502, the console's inbox view."""

import time

from playwright.sync_api import expect

WAIT = 15000
QUESTION = "Which fee applies to gift orders?"


def connect(page, live, token=None):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(token or live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_role("link", name="Coverage")).to_be_visible()


def poll(fn, timeout=10.0):
    deadline = time.time() + timeout
    while True:
        value = fn()
        if value or time.time() > deadline:
            return value
        time.sleep(0.2)


def test_e510_an_empty_inbox(page, live_board):
    """E-510: nothing open."""
    live = live_board()
    assert live.publish().status_code == 200
    connect(page, live)
    page.get_by_role("link", name="Inbox").click()
    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()


def test_e511_answering_a_question_with_one_press(page, live_board):
    """E-511: a blocking question answered with a note."""
    live = live_board()
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = live.ask("ann", target="C-1.test", blocking=True, question=QUESTION,
                 options=[{"key": "a", "label": "Standard fee"},
                          {"key": "b", "label": "No fee"}],
                 recommended="a", flip="gift orders become common")
    assert r.status_code == 201, r.text
    card_id = r.json()["card"]["id"]
    connect(page, live)

    link = page.get_by_role("link", name="Inbox (1)")
    expect(link).to_be_visible()
    link.click()

    expect(page.get_by_text("Question", exact=True)).to_be_visible()
    expect(page.get_by_text("C-1.test").first).to_be_visible()
    expect(page.get_by_text(QUESTION)).to_be_visible()
    expect(page.get_by_text("Would change if: gift orders become common")).to_be_visible()
    standard = page.get_by_role("button", name="Standard fee")
    nofee = page.get_by_role("button", name="No fee")
    expect(standard).to_be_visible()
    expect(nofee).to_be_visible()
    expect(standard).to_contain_text("Recommended")
    expect(nofee).not_to_contain_text("Recommended")

    page.get_by_label("Note (optional)").fill("gifts ship free")
    nofee.click()

    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()
    expect(page.get_by_text("Answered", exact=True)).to_be_visible()
    expect(page.get_by_text("You chose: No fee")).to_be_visible()

    def answered():
        cards = [c for c in live.cards() if c["id"] == card_id]
        return cards and cards[0]["status"] == "answered"

    assert poll(answered)
    card = [c for c in live.cards() if c["id"] == card_id][0]
    assert card["answer"] == "b"
    assert card["note"] == "gifts ship free"
    assert live.target("C-1.test")["state"] == "claimed"


def test_e512_a_stuck_target_shows_its_detail_only_on_request(page, live_board):
    """E-512: escalation card, Details, Rewrite the tests."""
    live = live_board()
    assert live.publish().status_code == 200
    live.verify("ann", "C-1.test")
    assert live.claim("oz", "C-1.build").status_code == 200
    r = live.submit("oz", "C-1.build", commit=None, dispute="test_place expects fee 7")
    assert r.status_code == 200, r.text
    connect(page, live)

    page.get_by_role("link", name="Inbox (1)").click()
    expect(page.get_by_text("Stuck", exact=True)).to_be_visible()
    expect(page.get_by_text("C-1.build").first).to_be_visible()
    expect(page.get_by_role("button", name="Try again")).to_be_visible()
    rewrite = page.get_by_role("button", name="Rewrite the tests")
    expect(rewrite).to_be_visible()
    assert "test_place expects fee 7" not in page.inner_text("body")

    page.get_by_text("Details", exact=True).click()
    expect(page.get_by_text("test_place expects fee 7")).to_be_visible()

    rewrite.click()

    def rewritten():
        return (live.target("C-1.test")["state"] == "ready"
                and live.target("C-1.build")["state"] == "blocked")

    assert poll(rewritten)


def test_e513_assumptions_are_listed_apart(page, live_board):
    """E-513: with a zero question budget the board assumes."""
    live = live_board({"question_budget": 0})
    assert live.publish().status_code == 200
    r = live.ask("ann", question=QUESTION,
                 options=[{"key": "a", "label": "Standard fee"},
                          {"key": "b", "label": "No fee"}],
                 recommended="a")
    assert r.status_code == 201, r.text
    connect(page, live)

    page.get_by_role("link", name="Inbox").click()
    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()
    expect(page.get_by_text("Assumptions made for you")).to_be_visible()
    expect(page.get_by_text(QUESTION)).to_be_visible()
    expect(page.get_by_text("Assumed: Standard fee")).to_be_visible()
    assert "Answered" not in page.inner_text("body")


def test_e514_no_developer_text(page, live_board):
    """E-514: when the board stops answering the page stays in plain words."""
    live = live_board()
    assert live.publish().status_code == 200
    connect(page, live)
    page.get_by_role("link", name="Inbox").click()
    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()

    live.stop()
    expect(page.get_by_text("Cannot reach the board. Trying again.")).to_be_visible(timeout=WAIT)
    text = page.inner_text("body")
    for bad in ("{", "Traceback", "undefined", "null", "NetworkError"):
        assert bad not in text, bad


def test_s502_detail_hides_when_pressed_again(page, live_board):
    """S-502: pressing Details a second time hides the detail text again."""
    live = live_board()
    assert live.publish().status_code == 200
    live.verify("ann", "C-1.test")
    assert live.claim("oz", "C-1.build").status_code == 200
    r = live.submit("oz", "C-1.build", commit=None, dispute="test_place expects fee 7")
    assert r.status_code == 200, r.text
    connect(page, live)

    page.get_by_role("link", name="Inbox (1)").click()
    detail = page.get_by_text("test_place expects fee 7")
    assert "test_place expects fee 7" not in page.inner_text("body")

    toggle = page.get_by_text("Details", exact=True)
    toggle.click()
    expect(detail).to_be_visible()

    toggle.click()
    expect(detail).to_be_hidden()


def test_s502_open_and_answered_order_and_empty_sections(page, live_board):
    """S-502: open cards are lowest ID first, answered cards highest ID first, empty sections omitted."""
    live = live_board()
    assert live.publish().status_code == 200
    r1 = live.ask("ann", question="First open question?",
                  options=[{"key": "a", "label": "Alpha"},
                           {"key": "b", "label": "Beta"}],
                  recommended="a")
    assert r1.status_code == 201, r1.text
    r2 = live.ask("oz", question="Second open question?",
                  options=[{"key": "a", "label": "Gamma"},
                           {"key": "b", "label": "Delta"}],
                  recommended="b")
    assert r2.status_code == 201, r2.text
    connect(page, live)

    page.get_by_role("link", name="Inbox (2)").click()
    expect(page.get_by_text("First open question?")).to_be_visible()
    expect(page.get_by_text("Second open question?")).to_be_visible()

    body = page.inner_text("body")
    assert body.index("First open question?") < body.index("Second open question?")
    assert "Answered" not in body
    assert "Assumptions made for you" not in body

    page.get_by_role("button", name="Alpha").click()
    expect(page.get_by_text("You chose: Alpha")).to_be_visible()

    page.get_by_role("button", name="Delta").click()
    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()
    expect(page.get_by_text("You chose: Delta")).to_be_visible()

    body = page.inner_text("body")
    assert "Answered" in body
    assert "Assumptions made for you" not in body
    assert body.index("Second open question?") < body.index("First open question?")


def test_s502_assumptions_highest_id_first(page, live_board):
    """S-502: assumptions are listed highest card ID first."""
    live = live_board({"question_budget": 0})
    assert live.publish().status_code == 200
    r1 = live.ask("ann", question="First assumed question?",
                  options=[{"key": "a", "label": "Alpha"},
                           {"key": "b", "label": "Beta"}],
                  recommended="a")
    assert r1.status_code == 201, r1.text
    r2 = live.ask("oz", question="Second assumed question?",
                  options=[{"key": "a", "label": "Gamma"},
                           {"key": "b", "label": "Delta"}],
                  recommended="b")
    assert r2.status_code == 201, r2.text
    connect(page, live)

    page.get_by_role("link", name="Inbox").click()
    expect(page.get_by_text("Assumptions made for you")).to_be_visible()
    expect(page.get_by_text("Assumed: Alpha")).to_be_visible()
    expect(page.get_by_text("Assumed: Delta")).to_be_visible()

    body = page.inner_text("body")
    assert "Answered" not in body
    assert body.index("Second assumed question?") < body.index("First assumed question?")
