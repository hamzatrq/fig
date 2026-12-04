"""S-502: the inbox view and the overseer (E-517, E-518).

"An open simple question" is the question `ann` asks about `C-1.test`:
`Which fee applies to gift orders?` with options `a` "Standard fee" and `b`
"No fee", recommending `a`. The overseer token of `main` is made by the owner
with `POST /api/projects/main/tokens`; `delegate` is switched with
`PATCH /api/projects/main`.
"""
import re

from playwright.sync_api import expect

QUESTION = "Which fee applies to gift orders?"
REASONING = "Gift orders were free in the old shop."


def connect(page, live, token=None):
    page.goto(live.url + "/")
    page.get_by_label("Board token").fill(token or live.tokens["owner"])
    page.get_by_role("button", name="Connect").click()
    expect(page.get_by_role("link", name="Coverage")).to_be_visible()


def go_to_inbox(page):
    page.get_by_role("link", name=re.compile(r"^Inbox")).click()


def open_simple_question(live) -> int:
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = live.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    return r.json()["card"]["id"]


def overseer_token(live) -> str:
    r = live.post("owner", "/api/projects/main/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return r.json()["token"]


def set_delegate(live, value: bool):
    r = live.http.patch("/api/projects/main", headers=live.headers("owner"), json={"delegate": value})
    assert r.status_code == 200, r.text


def test_e517_a_card_the_overseer_drafted(page, live_board):
    """E-517: "Overseer suggests: No fee" with the reasoning; "Standard fee" stays Recommended."""
    live = live_board()
    card = open_simple_question(live)
    assert card == 1
    r = live.post(overseer_token(live), f"/api/cards/{card}/draft", {"option": "b", "reasoning": REASONING})
    assert r.status_code == 200, r.text

    connect(page, live)
    go_to_inbox(page)

    expect(page.get_by_text(QUESTION)).to_be_visible()
    expect(page.get_by_text("Overseer suggests: No fee")).to_be_visible()
    expect(page.get_by_text(REASONING)).to_be_visible()
    standard = page.get_by_role("button", name=re.compile("Standard fee"))
    nofee = page.get_by_role("button", name=re.compile("No fee"))
    expect(standard).to_contain_text("Recommended")
    expect(nofee).not_to_contain_text("Recommended")


def test_s502_no_draft_no_suggestion(page, live_board):
    """S-502: a card without a draft has no "Overseer suggests" line."""
    live = live_board()
    open_simple_question(live)
    connect(page, live)
    go_to_inbox(page)

    expect(page.get_by_text(QUESTION)).to_be_visible()
    assert "Overseer suggests" not in page.inner_text("body")


def test_e518_what_the_overseer_did_for_the_owner(page, live_board):
    """E-518: the overseer's answer is under "Done for you", not under "Answered"."""
    live = live_board()
    card = open_simple_question(live)
    assert card == 1
    overseer = overseer_token(live)
    set_delegate(live, True)
    r = live.answer(card, "a", note="Matches the fee table.", role=overseer)
    assert r.status_code == 200, r.text

    connect(page, live)
    go_to_inbox(page)

    expect(page.get_by_text("Nothing needs you right now.")).to_be_visible()
    expect(page.get_by_text("Done for you", exact=True)).to_be_visible()
    expect(page.get_by_text('Answered card 1 with "Standard fee": Matches the fee table.')).to_be_visible()
    expect(page.get_by_text("Answered", exact=True)).to_have_count(0)
    assert "You chose:" not in page.inner_text("body")


def test_s502_owner_answers_are_still_answered_and_actions_last_first(page, live_board):
    """S-502: the owner's answer is under "Answered"; actions are listed last recorded first."""
    live = live_board()
    first = open_simple_question(live)
    overseer = overseer_token(live)
    set_delegate(live, True)
    r = live.answer(first, "a", note="Matches the fee table.", role=overseer)
    assert r.status_code == 200, r.text
    r = live.ask("ann", "C-1.test", question="Do gift orders show a price?",
                 options=[{"key": "a", "label": "Show it"}, {"key": "b", "label": "Hide it"}])
    assert r.status_code == 201, r.text
    second = r.json()["card"]["id"]
    r = live.answer(second, "b", note="Gifts are a surprise.", role=overseer)
    assert r.status_code == 200, r.text
    r = live.ask("ann", "C-1.test", question="Can gift orders be cancelled?",
                 options=[{"key": "a", "label": "Yes"}, {"key": "b", "label": "No"}])
    assert r.status_code == 201, r.text
    third = r.json()["card"]["id"]
    assert live.answer(third, "a").status_code == 200

    connect(page, live)
    go_to_inbox(page)

    expect(page.get_by_text("Answered", exact=True)).to_be_visible()
    expect(page.get_by_text("You chose: Yes")).to_be_visible()
    assert page.get_by_text("You chose:").count() == 1
    text = page.inner_text("body")
    done = text[text.index("Done for you"):]
    later, earlier = "Gifts are a surprise.", "Matches the fee table."
    assert later in done and earlier in done, done
    assert done.index(later) < done.index(earlier)
