"""The checks of R-101, R-102 and R-106, and the run of all checks together."""

from __future__ import annotations

from fig.specs.body import mentions
from fig.specs.forms import form_findings
from fig.specs.model import KINDS, Finding, Item, Limits, natural_key
from fig.specs.packet import is_in_scope, packet_items
from fig.specs.parse import Parsed

_ALLOWED_ON = {
    "serves": {"contract", "screen"},
    "uses": set(KINDS.values()) - {"journey"},
    "checks": {"example"},
    "status": {"journey", "decision"},
    "actor": {"journey"},
    "states": {"lifecycle"},
    "initial": {"lifecycle"},
    "otherwise": {"lifecycle"},
}
_REQUIRED = {"journey": ("status",), "lifecycle": ("states",)}
_STATUS_VALUES = {"journey": ("in", "later", "never"), "decision": ("assumed", "confirmed")}


def lint(parsed: Parsed, limits: Limits) -> list[Finding]:
    """Every finding of a parsed spec, ordered by file, line and code."""
    items = {item.id: item for item in parsed.items}
    findings = list(parsed.findings)
    for item in parsed.items:
        findings += _meta(item, items)
        findings += _links(item, items)
        findings += form_findings(item, items)
        if item.words > limits.item_words:
            findings.append(Finding.about(
                "ITEM_TOO_LONG", item,
                f"The body of {item.id} has {item.words} words, more than the limit of {limits.item_words}"))
    for path, count in parsed.line_counts.items():
        if count > limits.file_lines:
            findings.append(Finding(
                "FILE_TOO_LONG", None, path, 1,
                f"{path} has {count} lines, more than the limit of {limits.file_lines}"))
    findings += _scope(items, limits)
    return sorted(findings, key=lambda f: (f.file, f.line, f.code))


def _meta(item: Item, items: dict[str, Item]) -> list[Finding]:
    found = []
    for key in dict.fromkeys(item.meta_keys):
        name = key.capitalize()
        if key not in _ALLOWED_ON:
            message = f"{name} is not a metadata key"
        elif item.kind not in _ALLOWED_ON[key]:
            message = f"{name} is not allowed on a {item.kind}"
        elif item.meta_keys.count(key) > 1:
            message = f"{name} is given more than once"
        else:
            message = _value_problem(item, key, items)
        if message:
            found.append(Finding.about("BAD_META", item, message))
    for key in _REQUIRED.get(item.kind, ()):
        if key not in item.meta_keys:
            found.append(Finding.about("BAD_META", item, f"A {item.kind} needs a {key.capitalize()} line"))
    return found


def _value_problem(item: Item, key: str, items: dict[str, Item]) -> str | None:
    value = item.meta[key]
    if key == "status" and value not in _STATUS_VALUES[item.kind]:
        return f"Status {value!r} is not one of {', '.join(_STATUS_VALUES[item.kind])}"
    if key == "otherwise":
        code = value.removeprefix("refuse ") if value.startswith("refuse ") else ""
        if not code or not all(c.isupper() or c.isdigit() or c == "_" for c in code):
            return "Otherwise must read 'refuse <CODE>' with a code of capital letters, digits and underscores"
    if key == "serves":
        wrong = [i for i in value if i in items and items[i].kind != "journey"]
        if wrong:
            return f"Serves names {', '.join(wrong)}, which is not a journey"
    if key == "uses":
        wrong = [i for i in value if i in items and items[i].kind in ("journey", "example")]
        if wrong:
            return f"Uses names {', '.join(wrong)}, which is a journey or an example"
    return None


def _links(item: Item, items: dict[str, Item]) -> list[Finding]:
    found = []
    for key in ("serves", "uses", "checks"):
        for linked in dict.fromkeys(item.meta.get(key, [])):
            if linked not in items:
                found.append(Finding.about(
                    "DANGLING_LINK", item, f"{key.capitalize()} names {linked}, which does not exist"))
    for mentioned in mentions(item.body):
        if mentioned != item.id and mentioned not in item.links:
            found.append(Finding.about(
                "UNLINKED_MENTION", item,
                f"The body mentions {mentioned}, which is not in Serves, Uses or Checks"))
    return found


def _scope(items: dict[str, Item], limits: Limits) -> list[Finding]:
    found = []
    buildable = [i for i in items.values() if i.buildable]
    in_scope = {i.id for i in buildable if is_in_scope(items, i)}
    packets = {i.id: packet_items(items, i) for i in buildable}

    for item in buildable:
        if not item.meta.get("serves"):
            found.append(Finding.about("NO_JOURNEY", item, f"{item.id} serves no journey"))
    served = {j for i in buildable for j in i.meta.get("serves", [])}
    for item in items.values():
        if item.kind == "journey" and item.meta.get("status") == "in" and item.id not in served:
            found.append(Finding.about("EMPTY_JOURNEY", item, f"No contract or screen serves {item.id}"))
    checked = {c for i in items.values() if i.kind == "example" for c in i.meta.get("checks", [])}
    for item_id in sorted(in_scope - checked, key=natural_key):
        found.append(Finding.about("UNCHECKED", items[item_id], f"No example checks {item_id}"))
    in_a_packet = {m.id for members in packets.values() for m in members}
    for item in items.values():
        if item.kind in ("entity", "lifecycle", "rule", "invariant") and item.id not in in_a_packet:
            found.append(Finding.about("ORPHAN", item, f"{item.id} is in the packet of no contract or screen"))

    depends: dict[str, set[str]] = {}
    for item_id in sorted(in_scope, key=natural_key):
        members = packets[item_id]
        outside = [m.id for m in members[1:] if m.buildable and m.id not in in_scope]
        if outside:
            found.append(Finding.about(
                "OUT_OF_SCOPE", items[item_id],
                f"The packet of {item_id} holds {', '.join(outside)}, which is not in scope"))
        words = sum(m.words for m in members)
        if words > limits.packet_words:
            found.append(Finding.about(
                "PACKET_TOO_LARGE", items[item_id],
                f"The packet of {item_id} has {words} words, more than the limit of {limits.packet_words}"))
        depends[item_id] = {m.id for m in members[1:] if m.buildable and m.id in in_scope}
    for item_id, circle in _circles(depends).items():
        found.append(Finding.about(
            "DEP_CYCLE", items[item_id],
            f"{item_id} and {', '.join(circle)} depend on each other in a circle"))
    return found


def _circles(depends: dict[str, set[str]]) -> dict[str, list[str]]:
    """For every ID on a circle of `depends`, the other IDs on that circle."""
    reach = {}
    for start in depends:
        seen: set[str] = set()
        stack = list(depends[start])
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.add(current)
                stack.extend(depends.get(current, ()))
        reach[start] = seen
    circles = {}
    for start in depends:
        mutual = sorted((o for o in reach[start] if start in reach[o] and o != start), key=natural_key)
        if mutual:
            circles[start] = mutual
    return circles
