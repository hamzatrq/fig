"""C-304: fig ask."""
import re
import threading
import time

Q = ["--question", "Which fee applies to gift orders?", "--option", "a=Standard fee",
     "--option", "b=No fee", "--recommended", "a"]


def _held(live):
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200


def test_e340_asking_without_waiting(live_board, run_fig):
    """E-340: prints `card <ID> open`, exit 0, an open non-blocking question card."""
    live = live_board()
    _held(live)
    r = run_fig("ask", *Q, env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    m = re.fullmatch(r"card (\d+) open", r.stdout.strip())
    assert m, r.stdout
    cards = [c for c in live.cards() if c["id"] == int(m.group(1))]
    assert len(cards) == 1
    c = cards[0]
    assert c["kind"] == "question" and c["status"] == "open"
    assert c["target"] == "C-1.test"
    assert c["options"] == [{"key": "a", "label": "Standard fee"}, {"key": "b", "label": "No fee"}]
    assert c["blocking"] is False


def _answer_later(live, option, note=None):
    def run():
        deadline = time.time() + 15
        while time.time() < deadline:
            open_cards = live.cards("open")
            if open_cards:
                live.answer(open_cards[0]["id"], option, note)
                return
            time.sleep(0.1)

    return threading.Timer(2, run)


def test_e341_waiting_for_the_owners_answer(live_board, run_fig):
    """E-341: blocking ask waits and prints the answer and note."""
    live = live_board()
    _held(live)
    timer = _answer_later(live, "b", "gifts ship free")
    timer.start()
    try:
        r = run_fig("ask", *Q, "--blocking", "--wait", "20", "--interval", "1", env=live.env("worker", "ann"))
    finally:
        timer.join()
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert "answer: b (No fee)" in lines
    assert "note: gifts ship free" in lines


def test_e342_the_wait_runs_out_and_the_card_is_read_again(live_board, run_fig):
    """E-342: exit 3 with `card <ID> open`, then --card shows the answer."""
    live = live_board()
    _held(live)
    r = run_fig("ask", *Q, "--blocking", "--wait", "2", "--interval", "1", env=live.env("worker", "ann"))
    assert r.returncode == 3
    m = re.fullmatch(r"card (\d+) open", r.stdout.strip())
    assert m, r.stdout
    card = int(m.group(1))
    assert live.answer(card, "a").status_code == 200
    r = run_fig("ask", "--card", card, env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    assert "answer: a (Standard fee)" in r.stdout.splitlines()


def test_e343_an_assumption_is_reported_as_one(live_board, run_fig):
    """E-343: budget 0 answers with the recommendation and says so."""
    live = live_board({"question_budget": 0})
    _held(live)
    r = run_fig("ask", *Q, env=live.env("worker", "ann"))
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert "answer: a (Standard fee)" in lines
    assert "assumed: the question budget is used up" in lines


def test_e344_a_question_the_board_refuses(live_board, run_fig):
    """E-344: one option is a BAD_QUESTION, exit 1."""
    live = live_board()
    _held(live)
    r = run_fig("ask", "--question", "Pick", "--option", "a=Only one", "--recommended", "a",
                env=live.env("worker", "ann"))
    assert r.returncode == 1
    assert r.stderr.startswith("error: BAD_QUESTION:")
