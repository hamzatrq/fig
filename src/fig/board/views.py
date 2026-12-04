"""JSON shapes the board answers with: targets, queue entries, status and items."""

from __future__ import annotations

from fig.board.lifecycle import Settings
from fig.board.store import Store
from fig.specs import Spec
from fig.specs.model import natural_key

STATES = ("blocked", "ready", "claimed", "submitted", "waiting", "verified", "escalated")


def target_json(target: dict, settings: Settings) -> dict:
    """A target as EN-201 lists it."""
    return {
        "id": target["id"], "item": target["item"], "kind": target["kind"],
        "module": target["module"], "deps": target["deps"], "input_hash": target["input_hash"],
        "state": target["state"], "attempts": target["attempts"],
        "attempt_budget": settings.attempt_budget, "worker": target["worker"],
        "vendor": target["vendor"], "lease_expires_at": target["lease_expires_at"],
        "commit": target["commit"], "last_report": target["last_report"],
    }


def submission_json(submission: dict) -> dict:
    return {key: submission[key] for key in
            ("id", "target", "worker", "commit", "note", "status", "created_at")}


def queue_json(store: Store, specs: dict[str, Spec]) -> list[dict]:
    """The judge's queue (EN-206): one entry for every pending submission across all projects."""
    projects = {p["id"]: p for p in store.projects()}
    targets_by_project: dict[str, dict[str, dict]] = {}
    examples_by_project: dict[str, dict[str, list[str]]] = {}
    entries = []
    for submission in store.all_pending_submissions():
        project_id = submission["project_id"]
        spec = specs.get(project_id)
        if spec is None:
            continue
        if project_id not in targets_by_project:
            targets_by_project[project_id] = {t["id"]: t for t in store.for_project(project_id).targets()}
            examples_by_project[project_id] = _checking_examples(spec)
        targets = targets_by_project[project_id]
        target = targets[submission["target"]]
        locked, regression = {}, {}
        if target["kind"] == "build":
            locked = targets[f"{target['item']}.test"]["locks"]
            for other in targets.values():
                if (other["kind"] == "build" and other["state"] == "verified"
                        and other["item"] != target["item"]):
                    regression.update(targets[f"{other['item']}.test"]["locks"])
        proj = projects.get(project_id)
        entries.append({
            "submission": submission["id"],
            "project": project_id,
            "repo": proj["repo"] if proj else None,
            "target": target["id"],
            "item": target["item"],
            "kind": target["kind"],
            "module": target["module"],
            "commit": submission["commit"],
            "examples": examples_by_project[project_id].get(target["item"], []),
            "locked": locked,
            "regression": regression,
        })
    return entries


def _checking_examples(spec: Spec) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for item in spec.items:
        if item.kind == "example":
            for checked in item.meta.get("checks", []):
                found.setdefault(checked, []).append(item.id)
    return {key: sorted(ids, key=natural_key) for key, ids in found.items()}


def status_json(store: Store, spec: Spec | None, settings: Settings) -> dict:
    """The coverage and status page of C-209."""
    targets = {t["id"]: t["state"] for t in store.targets()}
    counts = {state: 0 for state in STATES}
    for state in targets.values():
        counts[state] += 1
    journeys, items_total, items_verified = [], 0, 0
    if spec is not None:
        ordered = sorted(spec.items, key=lambda i: natural_key(i.id))
        buildable = [i for i in ordered if i.buildable]
        scoped = [i for i in buildable if f"{i.id}.test" in targets]
        items_total = len(scoped)
        items_verified = sum(_verified(targets, i.id) for i in scoped)
        for journey in (i for i in ordered if i.kind == "journey"):
            members = [i for i in buildable if journey.id in i.meta.get("serves", [])]
            in_scope = [i for i in members if f"{i.id}.test" in targets]
            journeys.append({
                "id": journey.id, "title": journey.title, "status": journey.meta.get("status"),
                "items_total": len(in_scope),
                "items_verified": sum(_verified(targets, i.id) for i in in_scope),
                "items": [{"id": i.id, "title": i.title, "kind": i.kind,
                           "test": targets.get(f"{i.id}.test"), "build": targets.get(f"{i.id}.build")}
                          for i in members],
            })
    return {
        "revision": store.get_meta("revision"), "counts": counts,
        "items_total": items_total, "items_verified": items_verified, "journeys": journeys,
        "cards_open": len(store.cards("open")), "questions_used": store.count_cards("question"),
        "question_budget": settings.question_budget, "recent": store.recent_activity(20),
    }


def _verified(targets: dict[str, str], item_id: str) -> bool:
    return targets[f"{item_id}.test"] == "verified" and targets[f"{item_id}.build"] == "verified"


def item_json(store: Store, spec: Spec, item_id: str) -> dict | None:
    """One item with the examples that check it and the items that link to it."""
    item = next((i for i in spec.items if i.id == item_id), None)
    if item is None:
        return None
    by_natural = sorted(spec.items, key=lambda i: natural_key(i.id))
    states = {t["id"]: t["state"] for t in store.targets()}
    in_scope = f"{item_id}.test" in states
    return {
        "item": item.to_dict(),
        "examples": [{"id": e.id, "title": e.title, "body": e.body} for e in by_natural
                     if e.kind == "example" and item_id in e.meta.get("checks", [])],
        "used_by": [i.id for i in by_natural if item_id in i.links],
        "targets": {"test": states[f"{item_id}.test"], "build": states[f"{item_id}.build"]}
        if in_scope else None,
    }
