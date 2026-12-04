"""The board's operations: one method per contract, each atomic and checked against the lifecycle."""

from __future__ import annotations

import functools
import json
import re
import secrets
import string
import threading
from datetime import datetime, timedelta
from typing import Callable

from fig.board import views
from fig.board.errors import Refusal
from fig.board.lifecycle import Lifecycle, Settings, TIME_FORMAT, claim_rule, format_time, question_rule
from fig.board.store import ProjectStore, Store
from fig.specs import Spec

REPORT_KEPT = 20000
TAIL_KEPT = 4000
KEY_FORM = re.compile(r"^[a-z0-9_]{1,20}$")
COMMIT_FORM = re.compile(r"^[0-9a-f]{40}$")
PROJECT_ID_FORM = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
REPO_SCHEMES = ("https://", "http://", "file://")
PROJECT_ROLES = ("author", "worker", "overseer")
SESSION_VENDORS = ("anthropic", "openai")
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
            for project in self.store.projects():
                Lifecycle(self.store.for_project(project["id"]), self.settings).expire_leases(self.now)
            return method(self, *args, **kwargs)

    return run


class Board:
    """The live state of fig."""

    def __init__(self, db_path: str, settings: Settings, clock: Callable):
        self.store = Store(db_path)
        self.settings = settings
        self._clock = clock
        self._lock = threading.RLock()
        self.now = ""
        with self._lock, self.store.transaction():
            first = self.store.ensure_first_project(self.settings.project, format_time(self._clock()))
        self.first_project_id = first["id"]
        self._specs: dict[str, Spec] = {}
        for project in self.store.projects():
            files = self.store.for_project(project["id"]).get_meta("files")
            if files:
                self._specs[project["id"]] = Spec(json.loads(files))

    def _pid(self, project_id: str | None) -> str:
        return self.first_project_id if project_id is None else project_id

    def _pstore(self, project_id: str | None) -> ProjectStore:
        return self.store.for_project(self._pid(project_id))

    def _lifecycle(self, project_id: str | None) -> Lifecycle:
        return Lifecycle(self._pstore(project_id), self.settings)

    # ---- projects --------------------------------------------------------

    def lookup_token(self, token: str) -> tuple[str, str, str | None, str | None] | None:
        with self._lock:
            return self.store.lookup_token(token, format_time(self._clock()))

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
    def update_project(self, project_id: str, changes: dict) -> dict:
        if self.store.project(project_id) is None:
            raise Refusal(404, "UNKNOWN_PROJECT", f"There is no project {project_id!r}.")
        updates: dict = {}
        if "name" in changes:
            name = changes["name"]
            if not isinstance(name, str) or not (1 <= len(name) <= 80):
                raise Refusal(400, "BAD_REQUEST", "name must be 1 to 80 characters.")
            updates["name"] = name
        if "repo" in changes:
            repo = changes["repo"]
            if repo is not None and (not isinstance(repo, str) or not repo.startswith(REPO_SCHEMES)):
                raise Refusal(400, "BAD_REQUEST", "repo must be null or start with https://, http:// or file://.")
            updates["repo"] = repo
        if "branch" in changes:
            branch = changes["branch"]
            if not isinstance(branch, str) or not branch:
                raise Refusal(400, "BAD_REQUEST", "branch must be a non-empty string.")
            updates["branch"] = branch
        if "delegate" in changes:
            delegate = changes["delegate"]
            if not isinstance(delegate, bool):
                raise Refusal(400, "BAD_REQUEST", "delegate must be true or false.")
            updates["delegate"] = delegate
        if "launch" in changes:
            launch = changes["launch"]
            if not isinstance(launch, bool):
                raise Refusal(400, "BAD_REQUEST", "launch must be true or false.")
            updates["launch"] = launch
        updated = self.store.update_project(project_id, **updates)
        return {"project": updated}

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

    # ---- sessions --------------------------------------------------------

    @atomic
    def start_session(self, project_id: str, vendor: str, hours: int) -> dict:
        if vendor not in SESSION_VENDORS:
            raise Refusal(400, "BAD_REQUEST", "vendor must be anthropic or openai.")
        if not (1 <= hours <= 12):
            raise Refusal(400, "BAD_REQUEST", "hours must be a whole number from 1 to 12.")
        if self.store.project(project_id) is None:
            raise Refusal(404, "UNKNOWN_PROJECT", f"There is no project {project_id!r}.")
        started = datetime.strptime(self.now, TIME_FORMAT)
        ends_at = (started + timedelta(hours=hours)).strftime(TIME_FORMAT)
        token = make_token()
        session = self.store.create_session(project_id, vendor, token, self.now, ends_at)
        self.store.for_project(project_id).log(
            self.now, "started", None, f"Started session {session['id']} ({session['worker']})."
        )
        return {"session": session, "token": token}

    @atomic
    def set_session_sandbox(self, session_id: int, sandbox: str) -> dict:
        if self.store.session(session_id) is None:
            raise Refusal(404, "UNKNOWN_SESSION", f"There is no session {session_id}.")
        updated = self.store.set_session_sandbox(session_id, sandbox)
        return {"session": updated}

    @atomic
    def end_session(self, session_id: int, exit_code: int | None, tail: str | None) -> dict:
        session = self.store.session(session_id)
        if session is None:
            raise Refusal(404, "UNKNOWN_SESSION", f"There is no session {session_id}.")
        if session["ended_at"] is not None:
            raise Refusal(409, "INVALID_STATE", f"Session {session_id} has already ended.")
        kept_tail = tail[-TAIL_KEPT:] if tail is not None else None
        updated = self.store.end_session(session_id, exit_code, kept_tail, self.now)
        self.store.for_project(updated["project"]).log(
            self.now, "ended", None, f"Ended session {updated['id']} ({updated['worker']})."
        )
        return {"session": updated}

    @atomic
    def sessions(self, running: bool = False) -> dict:
        return {"sessions": self.store.sessions(running_at=self.now if running else None)}

    @atomic
    def launch(self) -> dict:
        stored_conns = self.store.connections()
        active_vendors = [
            vendor for conn_name, vendor in (("claude", "anthropic"), ("codex", "openai"))
            if stored_conns.get(conn_name) and stored_conns[conn_name]["value"] is not None
        ]
        running_sessions = self.store.sessions(running_at=self.now)
        entries = []
        for project in self.store.projects():
            if not project["launch"] or project["repo"] is None:
                continue
            pid = project["id"]
            pstore = self._pstore(pid)
            ready = [t for t in pstore.targets() if t["state"] == "ready"]
            vendor_entries = []
            for vendor in active_vendors:
                claimable = sum(
                    1 for t in ready
                    if claim_rule(t, vendor, pstore, self.settings, "") is None
                )
                running = sum(
                    1 for s in running_sessions
                    if s["project"] == pid and s["vendor"] == vendor
                )
                vendor_entries.append({
                    "vendor": vendor,
                    "claimable": claimable,
                    "running": running,
                })
            entries.append({
                "project": pid,
                "repo": project["repo"],
                "branch": project["branch"],
                "vendors": vendor_entries,
            })
        return {"projects": entries}

    # ---- publishing ------------------------------------------------------

    @atomic
    def publish(self, revision: str, files: dict, limits: dict | None,
                project_id: str | None = None, actor: str = "author") -> dict:
        try:
            spec = Spec(files, limits)
        except ValueError as error:
            raise Refusal(400, "BAD_REQUEST", f"limits: {error}")
        if not spec.ok:
            raise Refusal(422, "SPEC_INVALID", f"The spec has {len(spec.findings)} finding(s).",
                          findings=[f.to_dict() for f in spec.findings])
        pid = self._pid(project_id)
        store = self._pstore(pid)
        lifecycle = self._lifecycle(pid)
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
        if actor == "overseer":
            store.add_action(
                self.now,
                "published",
                None,
                f"Published {revision}: {len(created)} created, {len(changed)} changed, {len(removed)} removed",
            )
        self._specs[pid] = spec
        return {"revision": revision, "items": len(spec.items), "created": created,
                "changed": changed, "removed": removed,
                "unchanged": len(definitions) - len(created) - len(changed)}

    # ---- workers ---------------------------------------------------------

    @atomic
    def claim(self, worker: str, vendor: str, target_id: str | None,
              project_id: str | None = None) -> dict:
        pid = self._pid(project_id)
        store = self._pstore(pid)
        lifecycle = self._lifecycle(pid)
        held = lifecycle.holding(worker)
        if held is not None:
            if target_id not in (None, held["id"]):
                raise Refusal(409, "ALREADY_HOLDING", f"{worker} already holds {held['id']}.")
            return self._claim_answer(pid, lifecycle.renew(held, self.now))
        if target_id is not None:
            target = store.target(target_id)
            if target is None:
                raise Refusal(404, "UNKNOWN_TARGET", f"There is no target {target_id}.")
            if target["state"] != "ready":
                raise Refusal(409, "NOT_READY", f"{target_id} is {target['state']}, not ready.")
            code = claim_rule(target, vendor, store, self.settings, worker)
            if code:
                raise Refusal(409, code, f"{worker} may not claim {target_id}: {code}.")
            return self._claim_answer(pid, lifecycle.claim(target, worker, vendor, self.now))
        targets = store.targets()
        ready = [t for t in targets if t["state"] == "ready"]
        for target in sorted(ready, key=lambda t: t["kind"] != "build"):
            if claim_rule(target, vendor, store, self.settings, worker) is None:
                return self._claim_answer(pid, lifecycle.claim(target, worker, vendor, self.now))
        in_progress = sum(1 for t in targets if t["state"] in ("claimed", "submitted"))
        return {"target": None, "in_progress": in_progress}

    def _claim_answer(self, project_id: str, target: dict) -> dict:
        return {"target": views.target_json(target, self.settings),
                "packet": self._specs[project_id].packet(target["item"]),
                "reminder": REMINDERS[target["kind"]].format(id=target["id"]),
                "feedback": target["feedback"]}

    @atomic
    def submit(self, worker: str, target_id: str, commit: str | None, note: str | None,
               dispute: str | None, project_id: str | None = None) -> dict:
        pid = self._pid(project_id)
        target = self._target(pid, target_id)
        lifecycle = self._lifecycle(pid)
        if dispute is not None:
            updated, card = lifecycle.dispute(target, worker, dispute, self.now)
            return {"target": views.target_json(updated, self.settings), "card": card}
        if commit is None or not COMMIT_FORM.match(commit):
            raise Refusal(400, "BAD_COMMIT", "commit must be 40 lower-case hex characters.")
        updated, submission = lifecycle.submit(target, worker, commit, note, self.now)
        return {"target": views.target_json(updated, self.settings),
                "submission": views.submission_json(submission)}

    @atomic
    def ask(self, worker: str, target_id: str | None, question: str, options: list,
            recommended: str, flip: str | None, blocking: bool,
            project_id: str | None = None) -> dict:
        keys = [option["key"] for option in options]
        problem = _question_problem(question, options, keys, recommended, blocking, target_id)
        if problem:
            raise Refusal(400, "BAD_QUESTION", problem)
        pid = self._pid(project_id)
        store = self._pstore(pid)
        lifecycle = self._lifecycle(pid)
        target = None
        if target_id is not None:
            target = self._target(pid, target_id)
            if target["state"] != "claimed" or target["worker"] != worker:
                raise Refusal(409, "NOT_YOUR_CLAIM", f"{worker} does not hold {target_id}.")
        asking = question_rule(store.count_cards("question"), self.settings)
        card = store.add_card(kind="question" if asking else "assumption", target=target_id,
                              worker=worker, question=question, options=options,
                              recommended=recommended, flip=flip, blocking=blocking,
                              created_at=self.now)
        if asking:
            if blocking:
                lifecycle.block_on_question(target, worker)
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
        pending = self.store.all_pending_submissions()
        return {"now": self.now, "seen_at": self.store.get_meta("judge_seen_at"),
                "waiting_since": pending[0]["created_at"] if pending else None}

    @atomic
    def queue(self) -> dict:
        return {"queue": views.queue_json(self.store, self._specs)}

    @atomic
    def verdict(self, submission_id: int, result: str, report: str, locks) -> dict:
        submission = self.store.submission(submission_id)
        if submission is None:
            raise Refusal(404, "UNKNOWN_SUBMISSION", f"There is no submission {submission_id}.")
        if submission["status"] != "pending":
            raise Refusal(409, "INVALID_STATE", f"Submission {submission_id} is {submission['status']}.")
        pid = submission["project_id"]
        store = self._pstore(pid)
        lifecycle = self._lifecycle(pid)
        target = store.target(submission["target"])
        passed = result == "pass"
        if passed and target["kind"] == "test" and not _valid_locks(locks):
            raise Refusal(400, "LOCKS_REQUIRED", "A pass on a test target needs its locks.")
        updated, card = lifecycle.verdict(target, submission, passed, report[-REPORT_KEPT:],
                                          locks, self.now)
        unblocked = lifecycle.promote(self.now) if passed else []
        return {"target": views.target_json(store.target(updated["id"]), self.settings),
                "unblocked": unblocked, "card": card}

    # ---- the owner and overseer ------------------------------------------

    @atomic
    def draft_card(self, card_id: int, project_id: str, option: str, reasoning: str) -> dict:
        if not (1 <= len(reasoning) <= 2000):
            raise Refusal(400, "BAD_REQUEST", "reasoning must be 1 to 2000 characters.")
        store = self._pstore(project_id)
        card = store.card(card_id)
        if card is None:
            raise Refusal(404, "UNKNOWN_CARD", f"There is no card {card_id}.")
        if card["status"] == "answered":
            raise Refusal(409, "ALREADY_ANSWERED", f"Card {card_id} is already answered.")
        if option not in [o["key"] for o in card["options"]]:
            raise Refusal(400, "BAD_OPTION", f"{option!r} is not an option of card {card_id}.")
        draft = {"option": option, "reasoning": reasoning, "at": self.now}
        updated = store.draft_card(card_id, draft)
        store.log(self.now, "drafted", updated["target"], f"The overseer drafted an answer for card {card_id}.")
        return {"card": updated}

    @atomic
    def answer(self, card_id: int, option: str, note: str | None,
               project_id: str | None = None, actor: str = "owner") -> dict:
        pid = self._pid(project_id)
        if actor == "overseer":
            project = self.store.project(pid)
            if not project or not project["delegate"]:
                raise Refusal(403, "NOT_DELEGATED", "The overseer may not answer cards for this project.")
            if note is None or not (1 <= len(note) <= 2000):
                raise Refusal(400, "BAD_REQUEST", "note must be 1 to 2000 characters.")
        store = self._pstore(pid)
        card = self._card(pid, card_id)
        if card["status"] == "answered":
            raise Refusal(409, "ALREADY_ANSWERED", f"Card {card_id} is already answered.")
        if option not in [o["key"] for o in card["options"]]:
            raise Refusal(400, "BAD_OPTION", f"{option!r} is not an option of card {card_id}.")
        card = store.answer_card(card_id, option, note, actor, self.now)
        who = "The overseer" if actor == "overseer" else "The owner"
        store.log(self.now, "answered", card["target"], f"{who} answered card {card_id}.")
        if actor == "overseer":
            label = next(o["label"] for o in card["options"] if o["key"] == option)
            store.add_action(self.now, "answered", card["id"],
                             f'Answered card {card["id"]} with "{label}": {note}')
        target = store.target(card["target"]) if card["target"] else None
        if target is not None:
            target = self._after_answer(pid, card, target, option, note)
        return {"card": card,
                "target": views.target_json(target, self.settings) if target else None}

    def _after_answer(self, project_id: str, card: dict, target: dict, option: str, note: str | None) -> dict:
        store = self._pstore(project_id)
        lifecycle = self._lifecycle(project_id)
        if card["kind"] == "question" and card["blocking"] and target["state"] == "waiting":
            lifecycle.question_answered(target, self.now)
        elif card["kind"] == "escalation" and target["state"] == "escalated":
            if option == "resume":
                lifecycle.resume(target, note, self.now)
            elif option == "reopen_tests":
                lifecycle.reopen_tests(target, note, self.now)
        return store.target(target["id"])

    # ---- reading ---------------------------------------------------------

    @atomic
    def cards(self, status: str | None, project_id: str | None = None) -> dict:
        return {"cards": self._pstore(project_id).cards(status)}

    @atomic
    def actions(self, project_id: str | None = None) -> dict:
        return {"actions": self._pstore(project_id).actions()}

    @atomic
    def card(self, card_id: int, project_id: str | None = None) -> dict:
        return {"card": self._card(self._pid(project_id), card_id)}

    @atomic
    def status(self, project_id: str | None = None) -> dict:
        pid = self._pid(project_id)
        return views.status_json(self._pstore(pid), self._specs.get(pid), self.settings)

    @atomic
    def targets(self, project_id: str | None = None, **filters: str | None) -> dict:
        found = [t for t in self._pstore(project_id).targets()
                 if all(value is None or t[key] == value for key, value in filters.items())]
        return {"targets": [views.target_json(t, self.settings) for t in found]}

    @atomic
    def item(self, item_id: str, project_id: str | None = None) -> dict:
        pid = self._pid(project_id)
        spec = self._specs.get(pid)
        found = views.item_json(self._pstore(pid), spec, item_id) if spec else None
        if found is None:
            raise Refusal(404, "UNKNOWN_ITEM", f"The spec has no item {item_id}.")
        return found

    # ---- lookups ---------------------------------------------------------

    def _target(self, project_id: str, target_id: str) -> dict:
        target = self._pstore(project_id).target(target_id)
        if target is None:
            raise Refusal(404, "UNKNOWN_TARGET", f"There is no target {target_id}.")
        return target

    def _card(self, project_id: str, card_id: int) -> dict:
        card = self._pstore(project_id).card(card_id)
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
