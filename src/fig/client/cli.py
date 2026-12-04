"""`fig sync|claim|submit|ask|show|status`: the commands a session runs against the board."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

from fig.client import setup
from fig.client.api import Board, BoardError, ConfigError, Unreachable, setting
from fig.specs.packet import packet_text
from fig.specs.source import UsageError, read_directory, read_limits

ENV_BY_COMMAND = {
    "sync": ["FIG_BOARD_URL", "FIG_TOKEN"],
    "claim": ["FIG_BOARD_URL", "FIG_TOKEN", "FIG_WORKER", "FIG_VENDOR"],
    "submit": ["FIG_BOARD_URL", "FIG_TOKEN", "FIG_WORKER"],
    "ask": ["FIG_BOARD_URL", "FIG_TOKEN", "FIG_WORKER"],
    "show": ["FIG_BOARD_URL", "FIG_TOKEN"],
    "status": ["FIG_BOARD_URL", "FIG_TOKEN"],
    "inbox": ["FIG_BOARD_URL", "FIG_TOKEN"],
    "draft": ["FIG_BOARD_URL", "FIG_TOKEN"],
    "answer": ["FIG_BOARD_URL", "FIG_TOKEN"],
}
WHOAMI_ENV = ["FIG_BOARD_URL", "FIG_TOKEN", "FIG_WORKER", "FIG_VENDOR"]


class NoCommit(Exception):
    """No commit ID was given and git cannot supply one."""


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fig")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--json", action="store_true", help="print the board's answer unchanged")
        return command

    def add_wait(command: argparse.ArgumentParser) -> None:
        command.add_argument("--wait", type=float, default=0, metavar="SECONDS")
        command.add_argument("--interval", type=float, default=5, metavar="SECONDS")

    sync = add("sync", "publish the spec")
    sync.add_argument("--spec", default="spec", metavar="DIR")
    sync.add_argument("--config", metavar="FILE")
    sync.add_argument("--revision", metavar="LABEL")

    claim = add("claim", "claim work")
    claim.add_argument("--target", metavar="ID")
    add_wait(claim)

    submit = add("submit", "hand work in")
    submit.add_argument("--target", metavar="ID")
    submit.add_argument("--commit", metavar="ID")
    submit.add_argument("--note", metavar="TEXT")
    submit.add_argument("--dispute", metavar="TEXT")

    ask = add("ask", "ask the owner")
    ask.add_argument("--question", metavar="TEXT")
    ask.add_argument("--option", action="append", default=[], metavar="KEY=LABEL")
    ask.add_argument("--recommended", metavar="KEY")
    ask.add_argument("--flip", metavar="TEXT")
    ask.add_argument("--target", metavar="ID")
    ask.add_argument("--blocking", action="store_true")
    ask.add_argument("--card", type=int, metavar="ID")
    add_wait(ask)

    show = add("show", "read an item")
    show.add_argument("id")

    add("status", "project status")

    init = add("init", "save the board settings")
    init.add_argument("--url", required=True)
    init.add_argument("--token", required=True)
    init.add_argument("--worker")
    init.add_argument("--vendor")

    whoami = add("whoami", "who am I and what do I hold")
    whoami.add_argument("--packet", action="store_true")
    whoami.add_argument("--hook", action="store_true")

    skill = add("skill", "set a project up for agent sessions")
    skill.add_argument("action", choices=["install"])
    skill.add_argument("--dir", default=".", metavar="DIR")

    inbox_cmd = add("inbox", "open cards without a draft")
    add_wait(inbox_cmd)

    draft_cmd = add("draft", "draft an answer for a card")
    draft_cmd.add_argument("--card", type=int, required=True, metavar="ID")
    draft_cmd.add_argument("--option", required=True, metavar="KEY")
    draft_cmd.add_argument("--reasoning", required=True, metavar="TEXT")

    answer_cmd = add("answer", "answer a card")
    answer_cmd.add_argument("--card", type=int, required=True, metavar="ID")
    answer_cmd.add_argument("--option", required=True, metavar="KEY")
    answer_cmd.add_argument("--note", required=True, metavar="TEXT")
    return parser


def main(argv: list[str]) -> int:
    parser = _parser()
    try:
        args = parser.parse_args(argv)
        _check_arguments(parser, args)
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        board = Board.from_env(ENV_BY_COMMAND[args.command]) if args.command in ENV_BY_COMMAND else None
        return HANDLERS[args.command](board, args)
    except ConfigError as error:
        return _fail(f"CONFIG: {error}", 2)
    except Unreachable as error:
        return _fail(f"UNREACHABLE: {error.address}", 2)
    except BoardError as error:
        return _fail(f"{error.code}: {error.message}", 1)
    except NoCommit:
        return _fail("CONFIG: no commit", 2)
    except UsageError as error:
        return _fail(str(error), 2)


def _check_arguments(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.command == "ask":
        if args.card is None and not (args.question and args.option and args.recommended):
            parser.error("ask needs --question, --option and --recommended, or --card")
        for option in args.option:
            if "=" not in option:
                parser.error(f"--option {option!r} is not KEY=LABEL")


def _fail(message: str, code: int) -> int:
    sys.stderr.write(f"error: {message}\n")
    return code


def _emit(args: argparse.Namespace, body: dict, text: str) -> None:
    """Print the board's answer as JSON with --json, otherwise `text`."""
    if args.json:
        print(json.dumps(body))
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def _git_head() -> str | None:
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else None


def _poll(fetch, is_done, args: argparse.Namespace):
    """Call `fetch` until `is_done(answer)` or `--wait` seconds pass; return the last answer."""
    deadline = time.monotonic() + args.wait
    while True:
        answer = fetch()
        remaining = deadline - time.monotonic()
        if is_done(answer) or remaining <= 0:
            return answer
        time.sleep(min(args.interval, remaining))


def _held_target(board: Board) -> str | None:
    """The target this worker holds in `claimed`, or None."""
    listing = board.get("/api/targets", {"state": "claimed", "worker": setting("FIG_WORKER")})
    targets = listing["targets"]
    return targets[0]["id"] if targets else None


# fig sync

def sync(board: Board, args: argparse.Namespace) -> int:
    files = read_directory(args.spec)
    payload = {"revision": args.revision or _git_head() or "unversioned", "files": files}
    limits = read_limits(args.config)
    if limits:
        payload["limits"] = limits
    try:
        body = board.post("/api/spec", payload)
    except BoardError as error:
        if error.code != "SPEC_INVALID":
            raise
        for f in error.body.get("findings", []):
            print(f"{f['file']}:{f['line']} {f['code']} {f.get('item') or '-'} {f['message']}")
        print(f"findings: {len(error.body.get('findings', []))}")
        return 1
    _emit(args, body, f"synced {body['revision']}: {body['items']} items, {len(body['created'])} created, "
                      f"{len(body['changed'])} changed, {len(body['removed'])} removed, {body['unchanged']} unchanged")
    return 0


# fig claim

def claim(board: Board, args: argparse.Namespace) -> int:
    request = {"worker": setting("FIG_WORKER"), "vendor": setting("FIG_VENDOR")}
    if args.target:
        request["target"] = args.target
    body = _poll(lambda: board.post("/api/claims", request), lambda answer: answer.get("target"), args)
    if not body.get("target"):
        _emit(args, body, _nothing_to_claim_line(body))
        return 3
    _emit(args, body, _claim_text(body))
    return 0


def _nothing_to_claim_line(body: dict) -> str:
    in_progress = body.get("in_progress") or 0
    if in_progress <= 0:
        return "nothing to claim"
    if in_progress == 1:
        return "nothing to claim yet: 1 target in progress"
    return f"nothing to claim yet: {in_progress} targets in progress"


def _claim_text(body: dict, with_packet: bool = True) -> str:
    target = body["target"]
    lines = [f"# {target['id']} ({target['kind']}) attempt {target['attempts'] + 1} "
             f"of {target['attempt_budget']}, state {target['state']}",
             body["reminder"]]
    if body["feedback"]:
        lines.append("## Feedback from earlier attempts")
        lines += ["- " + " ".join(entry.splitlines()) for entry in body["feedback"]]
    text = "\n".join(lines) + "\n"
    return text + packet_text(body["packet"]) if with_packet else text


# fig submit

def submit(board: Board, args: argparse.Namespace) -> int:
    target = args.target or _held_target(board)
    if target is None:
        if not args.json:
            print("nothing to submit")
        return 3
    request = {"worker": setting("FIG_WORKER"), "target": target}
    if args.dispute:
        request["dispute"] = args.dispute
    else:
        commit = args.commit or _git_head()
        if commit is None:
            raise NoCommit
        request["commit"] = commit
    if args.note:
        request["note"] = args.note
    body = board.post("/api/submissions", request)
    if args.dispute:
        _emit(args, body, f"disputed {target}: card {body['card']['id']} opened")
    else:
        t = body["target"]
        _emit(args, body, f"submitted {target} at {request['commit'][:12]} "
                          f"(attempt {t['attempts']} of {t['attempt_budget']})")
    return 0


# fig ask

def ask(board: Board, args: argparse.Namespace) -> int:
    if args.card is not None:
        card_id = args.card
    else:
        options = [dict(zip(("key", "label"), option.split("=", 1))) for option in args.option]
        request = {"worker": setting("FIG_WORKER"), "question": args.question, "options": options,
                   "recommended": args.recommended, "blocking": args.blocking}
        if args.flip:
            request["flip"] = args.flip
        target = args.target or _held_target(board)
        if target:
            request["target"] = target
        card_id = board.post("/api/questions", request)["card"]["id"]
    body = _poll(lambda: board.get(f"/api/cards/{card_id}"), lambda answer: answer["card"]["status"] == "answered", args)
    card = body["card"]
    if card["status"] == "open":
        _emit(args, body, f"card {card['id']} open")
        return 0 if args.wait <= 0 else 3
    _emit(args, body, _answer_text(card))
    return 0


def _answer_text(card: dict) -> str:
    label = next(option["label"] for option in card["options"] if option["key"] == card["answer"])
    lines = [f"answer: {card['answer']} ({label})"]
    if card["answered_by"] == "budget":
        lines.append("assumed: the question budget is used up")
    elif card["note"]:
        lines.append(f"note: {card['note']}")
    return "\n".join(lines)


# fig show

def show(board: Board, args: argparse.Namespace) -> int:
    body = board.get(f"/api/items/{args.id}")
    item = body["item"]
    lines = [f"## {item['id']}  {item['title']}", item["body"]]
    if body["examples"]:
        lines.append("Examples:")
        lines += [f"  {example['id']}  {example['title']}" for example in body["examples"]]
    if body["used_by"]:
        lines.append("Used by: " + ", ".join(body["used_by"]))
    if body["targets"]:
        lines.append(f"Tests: {body['targets']['test']}  Build: {body['targets']['build']}")
    _emit(args, body, "\n".join(lines))
    return 0


# fig status

def status(board: Board, args: argparse.Namespace) -> int:
    body = board.get("/api/status")
    if body["revision"] is None:
        _emit(args, body, "no spec published")
        return 0
    lines = [f"{body['revision']}: {body['items_verified']} of {body['items_total']} items verified, "
             f"{body['cards_open']} cards open, questions {body['questions_used']}/{body['question_budget']}"]
    for journey in body["journeys"]:
        if journey["status"] != "in":
            continue
        lines.append(f"{journey['id']} {journey['title']}: {journey['items_verified']}/{journey['items_total']}")
        lines += [f"  {item['id']} test={item['test']} build={item['build']}" for item in journey["items"]]
    _emit(args, body, "\n".join(lines))
    return 0


# fig whoami

def whoami(board: Board | None, args: argparse.Namespace) -> int:
    try:
        board = Board.from_env(WHOAMI_ENV)
        return _whoami(board, args)
    except ConfigError:
        if not args.hook:
            raise
    except Unreachable as error:
        if not args.hook:
            raise
        print(f"fig: cannot reach the board at {error.address}")
    except BoardError as error:
        if not args.hook:
            raise
        print(f"fig: the board refused: {error.code}")
    return 0


def _whoami(board: Board, args: argparse.Namespace) -> int:
    worker, vendor = setting("FIG_WORKER"), setting("FIG_VENDOR")
    print(f"worker {worker} ({vendor}) at {board.url}")
    held = [t for t in board.get("/api/targets", {"worker": worker})["targets"]
            if t["state"] in ("claimed", "waiting")]
    if not held:
        print("holding nothing: run fig claim")
        return 0
    body = board.post("/api/claims", {"worker": worker, "vendor": vendor, "target": held[0]["id"]})
    sys.stdout.write(_claim_text(body, args.packet))
    if body["target"]["state"] == "waiting":
        cards = board.get("/api/cards", {"status": "open"})["cards"]
        waiting_for = [c for c in cards if c["target"] == held[0]["id"] and c["blocking"] and c["kind"] == "question"]
        if waiting_for:
            print(f"waiting for the owner: fig ask --card {waiting_for[0]['id']} --wait 900")
    return 0


# fig inbox

def inbox(board: Board, args: argparse.Namespace) -> int:
    def undrafted(answer: dict) -> list[dict]:
        return sorted((c for c in answer["cards"] if c.get("draft") is None), key=lambda c: c["id"])

    body = _poll(lambda: board.get("/api/cards", {"status": "open"}),
                 lambda answer: bool(undrafted(answer)), args)
    cards = undrafted(body)
    if not cards:
        _emit(args, body, "nothing needs you")
        return 3
    lines = [f"card {c['id']} {c['kind']} {c.get('target') or '-'}: {c['question']}" for c in cards]
    _emit(args, body, "\n".join(lines))
    return 0


# fig draft / fig answer

def _option_label(card: dict, key: str) -> str:
    return next((o["label"] for o in card["options"] if o["key"] == key), key)


def draft(board: Board, args: argparse.Namespace) -> int:
    body = board.post(f"/api/cards/{args.card}/draft",
                      {"option": args.option, "reasoning": args.reasoning})
    card = body["card"]
    _emit(args, body, f"drafted card {card['id']}: {_option_label(card, args.option)}")
    return 0


def answer(board: Board, args: argparse.Namespace) -> int:
    body = board.post(f"/api/cards/{args.card}/answer",
                      {"option": args.option, "note": args.note})
    card = body["card"]
    _emit(args, body, f"answered card {card['id']}: {_option_label(card, args.option)}")
    return 0


HANDLERS = {"sync": sync, "claim": claim, "submit": submit, "ask": ask, "show": show, "status": status,
            "init": setup.init, "whoami": whoami, "skill": setup.skill_install,
            "inbox": inbox, "draft": draft, "answer": answer}
