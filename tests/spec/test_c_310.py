"""C-310: fig inbox, what needs the overseer (E-795 .. E-797).

"An overseer session" has FIG_BOARD_URL set to a running board and FIG_TOKEN set
to the overseer token of the board's first project, which the owner gets with
`POST /api/projects/main/tokens`. Drafts are made with `POST /api/cards/<id>/draft`.
"""
import json
import threading
import time

LINE2 = "card 2 question C-1.test: Which fee applies to gift orders?"


def overseer_env(live) -> dict:
    r = live.post("owner", "/api/projects/main/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return {"FIG_BOARD_URL": live.url, "FIG_TOKEN": r.json()["token"]}


def ask(live, worker, target, blocking):
    r = live.ask(worker, target, blocking=blocking)
    assert r.status_code == 201, r.text
    return r.json()["card"]["id"]


def draft(live, env, card):
    r = live.post(env["FIG_TOKEN"], f"/api/cards/{card}/draft",
                  {"option": "a", "reasoning": "The fee table has no gift row."})
    assert r.status_code == 200, r.text


def three_cards(live, env):
    """Card 1 drafted, card 2 open and blocking from ann about C-1.test, card 3 answered."""
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    assert live.claim("oz", "C-2.test").status_code == 200
    c1 = ask(live, "oz", "C-2.test", blocking=False)
    c2 = ask(live, "ann", "C-1.test", blocking=True)
    c3 = ask(live, "oz", "C-2.test", blocking=False)
    assert (c1, c2, c3) == (1, 2, 3)
    draft(live, env, c1)
    assert live.answer(c3, "a").status_code == 200


def test_e795_the_overseers_inbox_lists_cards_without_a_draft(live_board, run_fig):
    """E-795: only the open card without a draft is listed."""
    live = live_board()
    env = overseer_env(live)
    three_cards(live, env)
    r = run_fig("inbox", env=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [LINE2]


def test_c310_lists_lowest_id_first(live_board, run_fig):
    """C-310: several open cards without a draft are listed lowest ID first, one line each."""
    live = live_board()
    env = overseer_env(live)
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    assert live.claim("oz", "C-2.test").status_code == 200
    ask(live, "oz", "C-2.test", blocking=False)
    ask(live, "ann", "C-1.test", blocking=False)
    r = run_fig("inbox", env=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        "card 1 question C-2.test: Which fee applies to gift orders?",
        "card 2 question C-1.test: Which fee applies to gift orders?",
    ]


def test_e796_nothing_needs_the_overseer(live_board, run_fig):
    """E-796: with every open card drafted, inbox prints `nothing needs you` and exits 3, also after a wait."""
    live = live_board()
    env = overseer_env(live)
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    draft(live, env, ask(live, "ann", "C-1.test", blocking=True))

    r = run_fig("inbox", env=env)
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing needs you"

    start = time.time()
    r = run_fig("inbox", "--wait", "2", "--interval", "1", env=env)
    elapsed = time.time() - start
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing needs you"
    assert 1.5 <= elapsed < 15


def test_c310_no_card_open(live_board, run_fig):
    """C-310: with no open card at all, inbox prints `nothing needs you` and exits 3."""
    live = live_board()
    env = overseer_env(live)
    r = run_fig("inbox", env=env)
    assert r.returncode == 3
    assert r.stdout.strip() == "nothing needs you"


def test_e797_waiting_until_a_card_opens(live_board, run_fig):
    """E-797: inbox --wait picks up a card asked two seconds later."""
    live = live_board()
    env = overseer_env(live)
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200

    timer = threading.Timer(2, lambda: live.ask("ann", "C-1.test"))
    timer.start()
    start = time.time()
    try:
        r = run_fig("inbox", "--wait", "30", "--interval", "1", env=env)
    finally:
        timer.join()
    elapsed = time.time() - start
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["card 1 question C-1.test: Which fee applies to gift orders?"]
    assert elapsed < 30


def test_c310_json_prints_the_boards_answer(live_board, run_fig):
    """C-310: with --json the board's last answer is printed unchanged instead of the lines."""
    live = live_board()
    env = overseer_env(live)
    three_cards(live, env)
    r = run_fig("inbox", "--json", env=env)
    assert r.returncode == 0, r.stderr
    body = json.loads(r.stdout)
    assert isinstance(body, dict) and "cards" in body
    ids = [c["id"] for c in body["cards"]]
    assert 2 in ids

    assert live.answer(2, "a").status_code == 200
    draft_free = run_fig("inbox", "--json", env=env)
    assert draft_free.returncode == 3
    assert "cards" in json.loads(draft_free.stdout)
