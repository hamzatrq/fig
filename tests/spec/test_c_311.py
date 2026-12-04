"""C-311: fig draft and fig answer (E-798, E-799).

"An overseer session" has FIG_BOARD_URL set to a running board and FIG_TOKEN set
to the overseer token of the board's first project, which the owner gets with
`POST /api/projects/main/tokens`; `delegate` is switched with `PATCH /api/projects/main`.
"""
import json


def overseer_env(live) -> dict:
    r = live.post("owner", "/api/projects/main/tokens", {"role": "overseer"})
    assert r.status_code == 201, r.text
    return {"FIG_BOARD_URL": live.url, "FIG_TOKEN": r.json()["token"]}


def set_delegate(live, value: bool) -> None:
    r = live.http.patch("/api/projects/main", headers=live.headers("owner"), json={"delegate": value})
    assert r.status_code == 200, r.text


def open_simple_question(live) -> int:
    assert live.publish().status_code == 200
    assert live.claim("ann", "C-1.test").status_code == 200
    r = live.ask("ann", "C-1.test", blocking=True)
    assert r.status_code == 201, r.text
    assert r.json()["card"]["id"] == 1
    return 1


def card(live, card_id=1) -> dict:
    r = live.get("owner", f"/api/cards/{card_id}")
    assert r.status_code == 200, r.text
    return r.json()["card"]


def test_e798_drafting_and_answering_from_the_command_line(live_board, run_fig):
    """E-798: the draft is made; the answer is refused with NOT_DELEGATED."""
    live = live_board()
    open_simple_question(live)
    env = overseer_env(live)

    r = run_fig("draft", "--card", "1", "--option", "b", "--reasoning", "Gifts were free before.", env=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "drafted card 1: No fee"
    c = card(live)
    assert c["draft"]["option"] == "b"
    assert c["draft"]["reasoning"] == "Gifts were free before."
    assert c["status"] == "open"

    r = run_fig("answer", "--card", "1", "--option", "a", "--note", "Fee table says so.", env=env)
    assert r.returncode == 1
    assert r.stderr.startswith("error: NOT_DELEGATED:"), r.stderr
    assert card(live)["status"] == "open"


def test_e799_answering_for_the_owner_when_allowed(live_board, run_fig):
    """E-799: with delegate true the overseer's answer is recorded as the overseer's."""
    live = live_board()
    open_simple_question(live)
    env = overseer_env(live)
    set_delegate(live, True)

    r = run_fig("answer", "--card", "1", "--option", "a", "--note", "Fee table says so.", env=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "answered card 1: Standard fee"
    c = card(live)
    assert c["status"] == "answered"
    assert c["answer"] == "a"
    assert c["answered_by"] == "overseer"
    assert c["note"] == "Fee table says so."


def test_c311_refusals_are_reported_as_en301_says(live_board, run_fig):
    """C-311 / EN-301: a refused draft exits 1 with `error: <CODE>: <message>`."""
    live = live_board()
    open_simple_question(live)
    env = overseer_env(live)

    r = run_fig("draft", "--card", "1", "--option", "z", "--reasoning", "No such option.", env=env)
    assert r.returncode == 1
    assert r.stderr.startswith("error: BAD_OPTION:"), r.stderr
    r = run_fig("draft", "--card", "9", "--option", "a", "--reasoning", "No such card.", env=env)
    assert r.returncode == 1
    assert r.stderr.startswith("error: UNKNOWN_CARD:"), r.stderr
    assert card(live)["draft"] is None


def test_c311_json_prints_the_boards_answer(live_board, run_fig):
    """C-311 / EN-301: with --json each command prints the board's answer unchanged."""
    live = live_board()
    open_simple_question(live)
    env = overseer_env(live)
    set_delegate(live, True)

    r = run_fig("draft", "--card", "1", "--option", "b", "--reasoning", "Gifts were free before.", "--json", env=env)
    assert r.returncode == 0, r.stderr
    body = json.loads(r.stdout)
    assert body["card"]["id"] == 1
    assert body["card"]["draft"]["option"] == "b"

    r = run_fig("answer", "--card", "1", "--option", "a", "--note", "Fee table says so.", "--json", env=env)
    assert r.returncode == 0, r.stderr
    body = json.loads(r.stdout)
    assert body["card"]["answered_by"] == "overseer"


def test_c311_configuration_and_unreachable_board(live_board, run_fig):
    """C-311 / EN-301: a missing variable and an unreachable board exit 2."""
    live = live_board()
    open_simple_question(live)
    env = overseer_env(live)

    r = run_fig("draft", "--card", "1", "--option", "a", "--reasoning", "x", env={"FIG_BOARD_URL": live.url})
    assert r.returncode == 2
    assert "error: CONFIG: FIG_TOKEN is not set" in r.stderr

    live.stop()
    r = run_fig("answer", "--card", "1", "--option", "a", "--note", "x", env=env)
    assert r.returncode == 2
    assert r.stderr.startswith("error: UNREACHABLE:"), r.stderr
