"""The board's operations: one method per contract, each atomic and checked against the lifecycle."""

from __future__ import annotations

import functools
import json
import re
import secrets
import string
import threading
from typing import Callable

from fig.board import views
from fig.board.errors import Refusal
from fig.board.lifecycle import Lifecycle, Settings, claim_rule, format_time, question_rule
from fig.board.store import Store
from fig.specs import Spec

REPORT_KEPT = 20000
KEY_FORM = re.compile(r"^[a-z0-9_]{1,20}$")
COMMIT_FORM = re.compile(r"^[0-9a-f]{40}$")
PROJECT_ID_FORM = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
REPO_SCHEMES = ("https://", "http://", "file://")
PROJECT_ROLES = ("author", "worker", "overseer")
_TOKEN_ALPHABET = string.ascii_lowercase + string.digits


def make_token() -> str:
    return "fig_" + "".join(secrets.choice(_TOKEN_ALPHABET) for _ in range(40))


REMINDERS = {
    "test": ("{id}: write the tests for the item in your packet. Write only tests, no implementation, "
             "and do not edit anything else. Hand in the commit with `fig submit`."),
    "build": ("{id}: write the implementation that makes the locked tests of the item pass. Do not "
              "edit tests or the spec; if a test contradicts the spec, dispute it instead of "
              "working around it. Hand in the commit with `fig submit`."),
}


def atomic(method: Callable) -> Callable:
    """Run a board operation alone, in one transaction, after applying expired leases."""

    @functools.wraps(method)
    def run(self: Board, *args, **kwargs):
        with self._lock, self.store.transaction():
            self.now = format_time(self._clock())
            self.lifecycle.expire_leases(self.now)
            return method(self, *args, **kwargs)

    return run


class Board:
    """The live state of fig."""

    def __init__(self, db_path: str, settings: Settings, clock: Callable):
        self.store = Store(db_path)
        self.settings = settings
        self.lifecycle = Lifecycle(self.store, settings)
        self._clock = clock
        self._lock = threading.RLock()
        self.now = ""
        files = self.store.get_meta("files")
        self.spec = Spec(json.loads(files)) if files else None
        with self._lock, self.store.transaction():
            first = self.store.ensure_first_project(self.settings.project, format_time(self._clock()))
        self.first_project_id = first["id"]

    # ---- projects --------------------------------------------------------

    def lookup_token(self, token: str) -> tuple[str, str] | None:
        with self._lock:
            return self.store.lookup_token(token)

    def has_project(self, project_id: str) -> bool:
        with self._lock:
            return self.store.project(project_id) is not None

    @atomic
    def projects(self, project_id: str | None = None) -> dict:
        if project_id is not None:
            project = self.store.project(project_id)
            return {"projects": [project] if project is not None else []}
        return {"projects": self.store.projects()}

    @atomic
    def create_project(self, project_id: str, name: str | None, repo: str | None, branch: str | None) -> dict:
        if not PROJECT_ID_FORM.match(project_id):
            raise Refusal(400, "BAD_REQUEST",
                          "id must be 2 to 40 characters of lower-case letters, digits and -, starting with a letter.")
        actual_name = project_id if name is None else name
        if not (1 <= len(actual_name) <= 80):
            raise Refusal(400, "BAD_REQUEST", "name must be 1 to 80 characters.")
        if repo is not None and not repo.startswith(REPO_SCHEMES):
            raise Refusal(400, "BAD_REQUEST", "repo must start with https://, http:// or file://.")
        actual_branch = "main" if branch is None else branch
        if not actual_branch:
            raise Refusal(400, "BAD_REQUEST", "branch must not be empty.")
        if self.store.project(project_id) is not None:
            raise Refusal(409, "PROJECT_EXISTS", f"Project {project_id!r} already exists.")
        project = self.store.create_project(project_id, actual_name, repo, actual_branch, self.now)
        issued = {}
        for role_name in PROJECT_ROLES:
            token = make_token()
            self.store.set_project_token(project_id, role_name, token, self.now)
            issued[role_name] = token
        return {"project": project, "tokens": issued}

    @atomic
    def rotate_token(self, project_id: str, role_name: str) -> dict:
        if role_name not in PROJECT_ROLES:
            raise Refusal(400, "BAD_REQUEST", "role must be author, worker or overseer.")
        if self.store.project(project_id) is None:
            raise Refusal(404, "UNKNOWN_PROJECT", f"There is no project {project_id!r}.")
        token = make_token()
        self.store.set_project_token(project_id, role_name, token, self.now)
        return {"role": role_name, "token": token}

    # ---- connections -----------------------------------------------------

    @staticmethod
    def _connection_json(name: str, row: dict | None, include_value: bool) -> dict:
        val = row["value"] if row else None
        updated_at = row["updated_at"] if row else None
        data = {"name": name, "set": val is not None, "updated_at": updated_at}
        if include_value:
            data["value"] = val
        return data

    @atomic
    def connections(self, include_value: bool = False) -> dict:
        stored = self.store.connections()
        return {"connections": [
            self._connection_json(name, stored.get(name), include_value)
            for name in ("claude", "codex", "github")
        ]}

    @atomic
    def set_connection(self, name: str, value: str, include_value: bool = False) -> dict:
        if name not in ("claude", "codex", "github"):
            raise Refusal(404, "UNKNOWN_CONNECTION", f"There is no connection {name!r}.")
        if not (1 <= len(value) <= 20000):
            raise Refusal(400, "BAD_REQUEST", "value must be 1 to 20000 characters.")
        row = self.store.set_connection(name, value, self.now)
        return {"connection": self._connection_json(name, row, include_value)}

    @atomic
    def delete_connection(self, name: str) -> dict:
        if name not in ("claude", "codex", "github"):
            raise Refusal(404, "UNKNOWN_CONNECTION", f"There is no connection {name!r}.")
        row = self.store.delete_connection(name, self.now)
        return {"connection": self._connection_json(name, row, False)}

    # ---- publishing ------------------------------------------------------

    @atomic
    def publish(self, revision: str, files: dict, limits: dict | None) -> dict:
        try:
            spec = Spec(files, limits)
        except ValueError as error:
            raise Refusal(400, "BAD_REQUEST", f"limits: {error}")
        if not spec.ok:
            raise Refusal(422, "SPEC_INVALID", f"The spec has {len(spec.findings)} finding(s).",
                          findings=[f.to_dict() for f in spec.findings])
        store, lifecycle = self.store, self.lifecycle
        definitions = spec.targets()["targets"]
        existing = {t["id"]: t for t in store.targets()}
        wanted = {d["id"] for d in definitions}
        created = [d["id"] for d in definitions if d["id"] not in existing]
        changed = [d["id"] for d in definitions
                   if d["id"] in existing and existing[d["id"]]["input_hash"] != d["input_hash"]]
        removed = [t_id for t_id in existing if t_id not in wanted]

        for target_id in removed:
            for submission in store.pending_submissions(target_id):
                store.set_submission_status(submission["id"], "void")
            store.delete_target(target_id)
            store.log(self.now, "removed", target_id, f"{target_id} was removed from the spec.")
        for position, definition in enumerate(definitions):
            if definition["id"] in existing:
                store.update_target(definition["id"], position=position, deps=definition["deps"],
                                    input_hash=definition["input_hash"])
            else:
                store.insert_target(definition, position, "blocked")
        for target_id in changed:
            lifecycle.spec_changed(store.target(target_id), self.now)
        lifecycle.promote(self.now)

        store.set_meta("files", json.dumps(files))
        store.set_meta("revision", revision)
        store.log(self.now, "synced", None, f"The spec was published as {revision}.")
        self.spec = spec
        return {"revision": revision, "items": len(spec.items), "created": created,
                "changed": changed, "removed": removed,
                "unchanged": len(definitions) - len(created) - len(changed)}

    # ---- workers ---------------------------------------------------------

    @atomic
    def claim(self, worker: str, vendor: str, target_id: str | None) -> dict:
        lifecycle, store = self.lifecycle, self.store
        held = lifecycle.holding(worker)
        if held is not None:
            if target_id not in (None, held["id"]):
                raise Refusal(409, "ALREADY_HOLDING", f"{worker} already holds {held['id']}.")
            return self._claim_answer(lifecycle.renew(held, self.now))
        if target_id is not None:
            target = store.target(target_id)
            if target is None:
                raise Refusal(404, "UNKNOWN_TARGET", f"There is no target {target_id}.")
            if target["state"] != "ready":
                raise Refusal(409, "NOT_READY", f"{target_id} is {target['state']}, not ready.")
            code = claim_rule(target, vendor, store, self.settings, worker)
            if code:
                raise Refusal(409, code, f"{worker} may not claim {target_id}: {code}.")
            return self._claim_answer(lifecycle.claim(target, worker, vendor, self.now))
        targets = store.targets()
        ready = [t for t in targets if t["state"] == "ready"]
        for target in sorted(ready, key=lambda t: t["kind"] != "build"):
            if claim_rule(target, vendor, store, self.settings, worker) is None:
                return self._claim_answer(lifecycle.claim(target, worker, vendor, self.now))
        in_progress = sum(1 for t in targets if t["state"] in ("claimed", "submitted"))
        return {"target": None, "in_progress": in_progress}

    def _claim_answer(self, target: dict) -> dict:
        return {"target": views.target_json(target, self.settings),
                "packet": self.spec.packet(target["item"]),
                "reminder": REMINDERS[target["kind"]].format(id=target["id"]),
                "feedback": target["feedback"]}

    @atomic
    def submit(self, worker: str, target_id: str, commit: str | None, note: str | None,
               dispute: str | None) -> dict:
        target = self._target(target_id)
        if dispute is not None:
            updated, card = self.lifecycle.dispute(target, worker, dispute, self.now)
            return {"target": views.target_json(updated, self.settings), "card": card}
        if commit is None or not COMMIT_FORM.match(commit):
            raise Refusal(400, "BAD_COMMIT", "commit must be 40 lower-case hex characters.")
        updated, submission = self.lifecycle.submit(target, worker, commit, note, self.now)
        return {"target": views.target_json(updated, self.settings),
                "submission": views.submission_json(submission)}

    @atomic
    def ask(self, worker: str, target_id: str | None, question: str, options: list,
            recommended: str, flip: str | None, blocking: bool) -> dict:
        keys = [option["key"] for option in options]
        problem = _question_problem(question, options, keys, recommended, blocking, target_id)
        if problem:
            raise Refusal(400, "BAD_QUESTION", problem)
        target = None
        if target_id is not None:
            target = self._target(target_id)
            if target["state"] != "claimed" or target["worker"] != worker:
                raise Refusal(409, "NOT_YOUR_CLAIM", f"{worker} does not hold {target_id}.")
        store = self.store
        asking = question_rule(store.count_cards("question"), self.settings)
        card = store.add_card(kind="question" if asking else "assumption", target=target_id,
                              worker=worker, question=question, options=options,
                              recommended=recommended, flip=flip, blocking=blocking,
                              created_at=self.now)
        if asking:
            if blocking:
                self.lifecycle.block_on_question(target, worker)
            store.log(self.now, "asked", target_id, f"{worker} asked the owner a question.")
        else:
            card = store.answer_card(card["id"], recommended, None, "budget", self.now)
            store.log(self.now, "asked", target_id, f"{worker} asked a question; the board assumed {recommended}.")
        return {"card": card, "questions_used": store.count_cards("question"),
                "question_budget": self.settings.question_budget}

    # ---- the judge -------------------------------------------------------

    @atomic
    def check_in(self) -> None:
        """Record that the runner called the queue or the verdict endpoint (C-214)."""
        self.store.set_meta("judge_seen_at", self.now)

    @atomic
    def judge(self) -> dict:
        pending = self.store.pending_submissions()
        return {"now": self.now, "seen_at": self.store.get_meta("judge_seen_at"),
                "waiting_since": pending[0]["created_at"] if pending else None}

    @atomic
    def queue(self) -> dict:
        return {"queue": views.queue_json(self.store, self.spec) if self.spec else []}

    @atomic
    def verdict(self, submission_id: int, result: str, report: str, locks) -> dict:
        submission = self.store.submission(submission_id)
        if submission is None:
            raise Refusal(404, "UNKNOWN_SUBMISSION", f"There is no submission {submission_id}.")
        if submission["status"] != "pending":
            raise Refusal(409, "INVALID_STATE", f"Submission {submission_id} is {submission['status']}.")
        target = self.store.target(submission["target"])
        passed = result == "pass"
        if passed and target["kind"] == "test" and not _valid_locks(locks):
            raise Refusal(400, "LOCKS_REQUIRED", "A pass on a test target needs its locks.")
        updated, card = self.lifecycle.verdict(target, submission, passed, report[-REPORT_KEPT:],
                                               locks, self.now)
        unblocked = self.lifecycle.promote(self.now) if passed else []
        return {"target": views.target_json(self.store.target(updated["id"]), self.settings),
                "unblocked": unblocked, "card": card}

    # ---- the owner and overseer ------------------------------------------

    @atomic
    def draft_card(self, card_id: int, project_id: str, option: str, reasoning: str) -> dict:
        if not (1 <= len(reasoning) <= 2000):
            raise Refusal(400, "BAD_REQUEST", "reasoning must be 1 to 2000 characters.")
        card = self.store.card(card_id, project_id=project_id)
        if card is None:
            raise Refusal(404, "UNKNOWN_CARD", f"There is no card {card_id}.")
        if card["status"] == "answered":
            raise Refusal(409, "ALREADY_ANSWERED", f"Card {card_id} is already answered.")
        if option not in [o["key"] for o in card["options"]]:
            raise Refusal(400, "BAD_OPTION", f"{option!r} is not an option of card {card_id}.")
        draft = {"option": option, "reasoning": reasoning, "at": self.now}
        updated = self.store.draft_card(card_id, draft)
        self.store.log(self.now, "drafted", updated["target"], f"The overseer drafted an answer for card {card_id}.")
        return {"card": updated}

    @atomic
    def answer(self, card_id: int, option: str, note: str | None) -> dict:
        card = self._card(card_id)
        if card["status"] == "answered":
            raise Refusal(409, "ALREADY_ANSWERED", f"Card {card_id} is already answered.")
        if option not in [o["key"] for o in card["options"]]:
            raise Refusal(400, "BAD_OPTION", f"{option!r} is not an option of card {card_id}.")
        card = self.store.answer_card(card_id, option, note, "owner", self.now)
        self.store.log(self.now, "answered", card["target"], f"The owner answered card {card_id}.")
        target = self.store.target(card["target"]) if card["target"] else None
        if target is not None:
            target = self._after_answer(card, target, option, note)
        return {"card": card,
                "target": views.target_json(target, self.settings) if target else None}

    def _after_answer(self, card: dict, target: dict, option: str, note: str | None) -> dict:
        lifecycle = self.lifecycle
        if card["kind"] == "question" and card["blocking"] and target["state"] == "waiting":
            lifecycle.question_answered(target, self.now)
        elif card["kind"] == "escalation" and target["state"] == "escalated":
            if option == "resume":
                lifecycle.resume(target, note, self.now)
            elif option == "reopen_tests":
                lifecycle.reopen_tests(target, note, self.now)
        return self.store.target(target["id"])

    # ---- reading ---------------------------------------------------------

    @atomic
    def cards(self, status: str | None) -> dict:
        return {"cards": self.store.cards(status)}

    @atomic
    def card(self, card_id: int) -> dict:
        return {"card": self._card(card_id)}

    @atomic
    def status(self) -> dict:
        return views.status_json(self.store, self.spec, self.settings)

    @atomic
    def targets(self, **filters: str | None) -> dict:
        found = [t for t in self.store.targets()
                 if all(value is None or t[key] == value for key, value in filters.items())]
        return {"targets": [views.target_json(t, self.settings) for t in found]}

    @atomic
    def item(self, item_id: str) -> dict:
        found = views.item_json(self.store, self.spec, item_id) if self.spec else None
        if found is None:
            raise Refusal(404, "UNKNOWN_ITEM", f"The spec has no item {item_id}.")
        return found

    # ---- lookups ---------------------------------------------------------

    def _target(self, target_id: str) -> dict:
        target = self.store.target(target_id)
        if target is None:
            raise Refusal(404, "UNKNOWN_TARGET", f"There is no target {target_id}.")
        return target

    def _card(self, card_id: int) -> dict:
        card = self.store.card(card_id)
        if card is None:
            raise Refusal(404, "UNKNOWN_CARD", f"There is no card {card_id}.")
        return card


def _valid_locks(locks) -> bool:
    return (isinstance(locks, dict) and bool(locks)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in locks.items()))


def _question_problem(question: str, options: list, keys: list, recommended: str,
                      blocking: bool, target_id: str | None) -> str | None:
    """The first reason a question is refused with BAD_QUESTION, or None."""
    if not 1 <= len(question) <= 500:
        return "question must be 1 to 500 characters."
    if not 2 <= len(options) <= 4:
        return "a question needs 2 to 4 options."
    if not all(KEY_FORM.match(key) for key in keys) or len(set(keys)) != len(keys):
        return "option keys must be 1 to 20 of a-z, 0-9 and _, each used once."
    if not all(1 <= len(option["label"]) <= 120 for option in options):
        return "option labels must be 1 to 120 characters."
    if recommended not in keys:
        return "recommended must be one of the option keys."
    if blocking and target_id is None:
        return "a blocking question needs a target."
    return None
