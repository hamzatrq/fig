"""The target lifecycle (L-201), its automatic events (EN-208) and the rules R-201 and R-202.

`Lifecycle` is the one place that changes the state of a target. Every
transition goes through `_move`, which also raises "dependency lost" for the
targets that rely on a target leaving `verified`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fig.board.errors import Refusal
from fig.board.store import Store

TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
HELD = ("claimed", "waiting")
BUSY = ("claimed", "submitted", "waiting")


def format_time(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


@dataclass(frozen=True)
class Settings:
    """The board settings of EN-204."""

    attempt_budget: int = 3
    lease_minutes: int = 60
    question_budget: int = 20
    require_different_vendor: bool = True


def claim_rule(target: dict, vendor: str, store: Store, settings: Settings, worker: str) -> str | None:
    """R-201: None when the worker may claim the ready target, else the refusal code."""
    if target["kind"] == "test":
        return None
    tests = store.target(f"{target['item']}.test")
    same_vendor = tests is not None and tests["vendor"] == vendor
    if same_vendor and settings.require_different_vendor:
        return "VENDOR_CONFLICT"
    busy = any(other["kind"] == "build" and other["module"] == target["module"]
               and other["state"] in BUSY and other["worker"] != worker
               for other in store.targets())
    return "MODULE_BUSY" if busy else None


def question_rule(used: int, settings: Settings) -> bool:
    """R-202: whether the board still has question budget (else it assumes)."""
    return used < settings.question_budget


class Lifecycle:
    """Applies events to targets and keeps the board's automatic events true."""

    def __init__(self, store: Store, settings: Settings):
        self.store = store
        self.settings = settings

    # ---- plumbing --------------------------------------------------------

    def _lease(self, now: str) -> str:
        start = datetime.strptime(now, TIME_FORMAT)
        return (start + timedelta(minutes=self.settings.lease_minutes)).strftime(TIME_FORMAT)

    def _move(self, target: dict, state: str, **fields) -> dict:
        """Change a target's state; raise "dependency lost" when it leaves `verified`."""
        self.store.update_target(target["id"], state=state, **fields)
        if target["state"] == "verified" and state != "verified":
            for other in self.store.targets():
                if target["id"] in other["deps"] and other["state"] == "ready":
                    self.store.update_target(other["id"], state="blocked")
        return self.store.target(target["id"])

    def _reset(self, target: dict, state: str, **fields) -> dict:
        """Reset a target as EN-201 describes and move it to `state`."""
        for submission in self.store.pending_submissions(target["id"]):
            self.store.set_submission_status(submission["id"], "void")
        cleared = {"attempts": 0, "worker": None, "vendor": None, "commit": None,
                   "last_report": None, "feedback": [], "locks": {}, "lease_expires_at": None}
        return self._move(target, state, **{**cleared, **fields})

    def _require(self, target: dict, state: str) -> None:
        if target["state"] != state:
            raise Refusal(409, "INVALID_STATE",
                          f"{target['id']} is {target['state']}, not {state}.")

    def _require_holder(self, target: dict, worker: str) -> None:
        self._require(target, "claimed")
        if target["worker"] != worker:
            raise Refusal(409, "NOT_YOUR_CLAIM", f"{target['id']} is held by another worker.")

    def _escalate(self, target: dict, worker: str | None, question: str, detail: str, now: str) -> dict:
        options = [{"key": "resume", "label": "Try again"}]
        if target["kind"] == "build":
            options.append({"key": "reopen_tests", "label": "Rewrite the tests"})
        card = self.store.add_card(kind="escalation", target=target["id"], worker=worker,
                                   question=question, options=options, recommended="resume",
                                   blocking=True, detail=detail, created_at=now)
        self.store.log(now, "escalated", target["id"], f"{target['id']} was escalated to the owner.")
        return card

    # ---- automatic events ------------------------------------------------

    def promote(self, now: str) -> list[str]:
        """"Dependencies verified": ready every blocked target whose deps are verified."""
        states = {t["id"]: t["state"] for t in self.store.targets()}
        promoted = []
        for target in self.store.targets():
            if target["state"] == "blocked" and all(states.get(d) == "verified" for d in target["deps"]):
                self.store.update_target(target["id"], state="ready")
                promoted.append(target["id"])
        return promoted

    def expire_leases(self, now: str) -> None:
        """"Lease expired": free every claimed target whose lease ended before `now`."""
        for target in self.store.targets():
            if target["state"] == "claimed" and target["lease_expires_at"] < now:
                self._move(target, "ready", worker=None, vendor=None, lease_expires_at=None)
                self.store.log(now, "expired", target["id"],
                               f"The claim of {target['id']} by {target['worker']} expired.")

    def spec_changed(self, target: dict, now: str) -> None:
        self._reset(target, "blocked")
        self.store.log(now, "reset", target["id"], f"{target['id']} was reset because its spec changed.")

    # ---- worker events ---------------------------------------------------

    def holding(self, worker: str) -> dict | None:
        """The target the worker holds in `claimed` or `waiting`, if any."""
        return next((t for t in self.store.targets()
                     if t["worker"] == worker and t["state"] in HELD), None)

    def renew(self, target: dict, now: str) -> dict:
        """A worker asked again: a claimed target gets a fresh lease."""
        if target["state"] == "claimed":
            self.store.update_target(target["id"], lease_expires_at=self._lease(now))
        return self.store.target(target["id"])

    def claim(self, target: dict, worker: str, vendor: str, now: str) -> dict:
        """"Claim" on a ready target; the claim rule must have allowed it."""
        self.store.log(now, "claimed", target["id"], f"{worker} claimed {target['id']}.")
        return self._move(target, "claimed", worker=worker, vendor=vendor,
                          lease_expires_at=self._lease(now))

    def submit(self, target: dict, worker: str, commit: str, note: str | None, now: str) -> tuple[dict, dict]:
        self._require_holder(target, worker)
        submission = self.store.add_submission(target["id"], worker, commit, note, now)
        self.store.log(now, "submitted", target["id"], f"{worker} handed in {target['id']}.")
        updated = self._move(target, "submitted", attempts=target["attempts"] + 1,
                             commit=commit, lease_expires_at=None)
        return updated, submission

    def dispute(self, target: dict, worker: str, text: str, now: str) -> tuple[dict, dict]:
        self._require_holder(target, worker)
        updated = self._move(target, "escalated", lease_expires_at=None)
        card = self._escalate(updated, worker,
                              f"{worker} says {target['id']} cannot be completed as specified.", text, now)
        return updated, card

    def block_on_question(self, target: dict, worker: str) -> dict:
        self._require_holder(target, worker)
        return self._move(target, "waiting", lease_expires_at=None)

    def question_answered(self, target: dict, now: str) -> dict:
        self._require(target, "waiting")
        return self._move(target, "claimed", lease_expires_at=self._lease(now))

    # ---- judge events ----------------------------------------------------

    def verdict(self, target: dict, submission: dict, passed: bool, report: str,
                locks: dict, now: str) -> tuple[dict, dict | None]:
        """"Verdict pass" or "verdict fail"; returns the target and any escalation card."""
        self._require(target, "submitted")
        status = "passed" if passed else "failed"
        self.store.set_submission_status(submission["id"], status)
        label = f"Attempt {target['attempts']} failed:\n{report}"
        if passed:
            self.store.log(now, "passed", target["id"], f"{target['id']} passed.")
            kept = locks if target["kind"] == "test" else target["locks"]
            return self._move(target, "verified", last_report=report, locks=kept), None
        self.store.log(now, "failed", target["id"], f"{target['id']} failed attempt {target['attempts']}.")
        feedback = [*target["feedback"], label]
        if target["attempts"] < self.settings.attempt_budget:
            return self._move(target, "ready", last_report=report, feedback=feedback,
                              worker=None, vendor=None), None
        updated = self._move(target, "escalated", last_report=report, feedback=feedback)
        card = self._escalate(updated, target["worker"],
                              f"{target['id']} did not pass after {target['attempts']} attempts.",
                              report, now)
        return updated, card

    # ---- owner events ----------------------------------------------------

    def resume(self, target: dict, note: str | None, now: str) -> dict:
        self._require(target, "escalated")
        feedback = [*target["feedback"], *self._owner_note(note)]
        self.store.log(now, "resumed", target["id"], f"The owner let {target['id']} try again.")
        return self._move(target, "ready", attempts=0, worker=None, vendor=None, feedback=feedback)

    def reopen_tests(self, target: dict, note: str | None, now: str) -> dict:
        """"Owner reopens tests" on a build target, then "tests reopened" on its test target."""
        self._require(target, "escalated")
        updated = self._move(target, "blocked", attempts=0, worker=None, vendor=None)
        tests = self.store.target(f"{target['item']}.test")
        if tests is not None and tests["state"] == "verified":
            self._reset(tests, "ready", feedback=self._owner_note(note))
        self.store.log(now, "reopened", target["id"], f"The owner reopened the tests of {target['item']}.")
        return updated

    @staticmethod
    def _owner_note(note: str | None) -> list[str]:
        return [f"Owner's note: {note}"] if note else []
