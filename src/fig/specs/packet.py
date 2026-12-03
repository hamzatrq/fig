"""Scope, packets, hashes and target definitions (EN-103, EN-104, EN-105)."""

from __future__ import annotations

from typing import Mapping

from fig.specs.model import Item, natural_key
from fig.specs.parse import sha256

Items = Mapping[str, Item]


def is_in_scope(items: Items, item: Item) -> bool:
    """A buildable item is in scope when it serves a journey with status `in`."""
    if not item.buildable:
        return False
    for journey_id in item.meta.get("serves", []):
        journey = items.get(journey_id)
        if journey is not None and journey.kind == "journey" and journey.meta.get("status") == "in":
            return True
    return False


def packet_items(items: Items, root: Item) -> list[Item]:
    """The packet of a buildable item: itself first, then the rest in natural order."""
    included = {root.id}
    pending = [root]
    for journey_id in root.meta.get("serves", []):
        included.add(journey_id)
    for example in items.values():
        if example.kind == "example" and root.id in example.meta.get("checks", []):
            included.add(example.id)
            pending.append(example)
    while pending:
        current = pending.pop()
        for linked_id in current.meta.get("uses", []):
            linked = items.get(linked_id)
            if linked is None or linked_id in included:
                continue
            included.add(linked_id)
            if not linked.buildable:
                pending.append(linked)
    rest = sorted((items[i] for i in included - {root.id} if i in items),
                  key=lambda item: natural_key(item.id))
    return [root, *rest]


def packet_hash(members: list[Item]) -> str:
    lines = [f"{item.id}:{item.hash}" for item in sorted(members, key=lambda item: item.id)]
    return sha256("\n".join(lines))


def packet_dict(items: Items, root: Item) -> dict:
    """The packet of `root` as JSON-ready data."""
    members = packet_items(items, root)
    return {
        "item": root.id,
        "items": [item.to_dict() for item in members],
        "words": sum(item.words for item in members),
        "hash": packet_hash(members),
    }


def packet_text(packet: dict) -> str:
    """The packet, as made by packet_dict, as text."""
    parts = [f"# Packet {packet['item']} ({packet['words']} words)"]
    for item in packet["items"]:
        parts += ["", item["text"]]
    return "\n".join(parts) + "\n"


def target_definitions(items: Items) -> dict:
    """The target definitions of the items in scope and the IDs skipped."""
    buildable = sorted((i for i in items.values() if i.buildable), key=lambda i: natural_key(i.id))
    targets, skipped = [], []
    for item in buildable:
        if not is_in_scope(items, item):
            skipped.append(item.id)
            continue
        members = packet_items(items, item)
        input_hash = packet_hash(members)
        build_deps = [f"{item.id}.test"] + [f"{other.id}.build" for other in members[1:] if other.buildable]
        for kind, deps in (("test", []), ("build", build_deps)):
            targets.append({"id": f"{item.id}.{kind}", "item": item.id, "kind": kind,
                            "module": item.module, "deps": deps, "input_hash": input_hash})
    return {"targets": targets, "skipped": skipped}
