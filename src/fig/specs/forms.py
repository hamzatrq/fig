"""Checks of the items that have a fixed form: lifecycles, rules, examples (R-103..R-105)."""

from __future__ import annotations

import itertools

from fig.specs.body import Table, plain_lines, tables
from fig.specs.model import Finding, Item

_LIFECYCLE_COLUMNS = ("From", "Event", "Condition", "To", "Effect")
_STEP_WORDS = ("Given ", "When ", "Then ")


def form_findings(item: Item, items: dict[str, Item]) -> list[Finding]:
    if item.kind == "lifecycle":
        return _lifecycle(item)
    if item.kind == "rule":
        return _rule(item)
    if item.kind == "example":
        return _example(item, items)
    return []


def _single_table(item: Item) -> Table | None:
    found = tables(item.body)
    return found[0] if len(found) == 1 else None


def _lifecycle(item: Item) -> list[Finding]:
    table = _single_table(item)
    if table is None or any(name not in table.columns for name in _LIFECYCLE_COLUMNS):
        return [Finding.about(
            "TABLE_FORM", item,
            f"{item.id} must hold exactly one table with the columns {', '.join(_LIFECYCLE_COLUMNS)}")]
    states = item.meta.get("states", [])
    if not states:
        return []
    column = {name: table.columns.index(name) for name in _LIFECYCLE_COLUMNS}
    rows = [{name: (row[i] if i < len(row) else None) for name, i in column.items()}
            for row in table.rows]
    initial = item.meta.get("initial") or states[0]
    found = []

    named = [("Initial", initial)]
    named += [("From", r["From"]) for r in rows]
    named += [("To", r["To"]) for r in rows if r["To"] and not r["To"].startswith("refuse ")]
    unknown: dict[str, str] = {}
    for where, name in named:
        if name and name != "any" and name not in states:
            unknown.setdefault(name, where)
    for name, where in unknown.items():
        found.append(Finding.about(
            "LIFECYCLE_UNKNOWN_STATE", item, f"{where} names the state {name}, which is not in States"))

    events = list(dict.fromkeys(r["Event"] for r in rows if r["Event"]))
    applying = {(s, e): [r for r in rows if r["Event"] == e and r["From"] in (s, "any")]
                for s in states for e in events}
    if "otherwise" not in item.meta:
        missing = [f"{s} on {e}" for (s, e), matching in applying.items() if not matching]
        if missing:
            found.append(Finding.about(
                "LIFECYCLE_INCOMPLETE", item,
                f"{item.id} has no Otherwise and no row for: {'; '.join(missing)}"))
    for (state, event), matching in applying.items():
        conditions = [r["Condition"] for r in matching]
        if len(matching) > 1 and (None in conditions or len(set(conditions)) < len(conditions)):
            found.append(Finding.about(
                "LIFECYCLE_AMBIGUOUS", item,
                f"State {state} has several rows for event {event}, "
                "and one has no condition or two have the same condition"))
    reached = {r["To"] for r in rows}
    for state in states:
        if state != initial and state not in reached:
            found.append(Finding.about(
                "LIFECYCLE_UNREACHABLE", item, f"State {state} is the To of no row and is not the initial state"))
    return found


def _rule(item: Item) -> list[Finding]:
    table = _single_table(item)
    outcomes = [n for n in table.columns if n and n.startswith("=>")] if table else []
    conditions = [i for i, n in enumerate(table.columns) if n and not n.startswith("=>")] if table else []
    if table is None or not outcomes or not conditions:
        return [Finding.about(
            "TABLE_FORM", item,
            f"{item.id} must hold exactly one table with a condition column and a column starting with =>")]
    values = []
    for index in conditions:
        column = {row[index] for row in table.rows if index < len(row)} - {"any", None}
        values.append(sorted(column) or ["any"])
    overlap = gap = None
    for case in itertools.product(*values):
        matching = sum(
            all(index < len(row) and row[index] in (value, "any")
                for index, value in zip(conditions, case))
            for row in table.rows)
        label = ", ".join(f"{table.columns[i]}={v}" for i, v in zip(conditions, case))
        if matching > 1 and overlap is None:
            overlap = label
        if matching == 0 and gap is None:
            gap = label
    found = []
    if overlap is not None:
        found.append(Finding.about("RULE_OVERLAP", item, f"More than one row matches the case {overlap}"))
    if gap is not None:
        found.append(Finding.about("RULE_GAP", item, f"No row matches the case {gap}"))
    return found


def _example(item: Item, items: dict[str, Item]) -> list[Finding]:
    found = []
    checks = item.meta.get("checks", [])
    target = items.get(checks[0]) if len(checks) == 1 else None
    if len(checks) != 1:
        found.append(Finding.about(
            "EXAMPLE_TARGET", item, f"{item.id} must have Checks naming exactly one contract or screen"))
    elif target is not None and not target.buildable:
        found.append(Finding.about(
            "EXAMPLE_TARGET", item, f"Checks names {target.id}, which is not a contract or screen"))
    lines = plain_lines(item.body)
    firsts = [next((n for n, line in enumerate(lines) if line.startswith(word)), None)
              for word in _STEP_WORDS]
    if None in firsts or firsts != sorted(firsts):
        found.append(Finding.about(
            "EXAMPLE_FORM", item, f"{item.id} needs a Given line, then a When line, then a Then line"))
    return found
