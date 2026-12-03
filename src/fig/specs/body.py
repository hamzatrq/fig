"""Readers for the body of an item: lines outside code, tables and mentions."""

from __future__ import annotations

import re
from typing import NamedTuple

from fig.specs.model import KINDS

FENCE = "```"
_MENTION = re.compile(r"(?<![A-Za-z0-9_-])([A-Z]+-[1-9][0-9]*)(?![A-Za-z0-9_-])")
_SEPARATOR_CELL = re.compile(r"^:?-+:?$")


class Table(NamedTuple):
    """Column names and rows; a cell with no value is None."""

    columns: list[str | None]
    rows: list[list[str | None]]


def plain_lines(body: str) -> list[str]:
    """The lines of `body`, with fenced code blocks (fences included) blanked."""
    out = []
    in_fence = False
    for line in body.split("\n"):
        if line.startswith(FENCE):
            in_fence = not in_fence
            out.append("")
        else:
            out.append("" if in_fence else line)
    return out


def mentions(body: str) -> list[str]:
    """Distinct IDs of a known kind named in `body` outside code, in order."""
    found: list[str] = []
    for line in plain_lines(body):
        for match in _MENTION.finditer(re.sub(r"`[^`]*`", "", line)):
            mentioned = match.group(1)
            if mentioned.split("-")[0] in KINDS and mentioned not in found:
                found.append(mentioned)
    return found


def _cells(line: str) -> list[str | None]:
    text = line.strip()[1:]
    if text.endswith("|"):
        text = text[:-1]
    cells = []
    for raw in text.split("|"):
        cell = raw.strip()
        if len(cell) >= 2 and cell[0] == cell[-1] == "`" and "`" not in cell[1:-1]:
            cell = cell[1:-1]
        cells.append(None if cell in ("", "-") else cell)
    return cells


def tables(body: str) -> list[Table]:
    """The tables of `body`: runs of `|` lines with a header and a separator."""
    result = []
    run: list[str] = []
    for line in plain_lines(body) + [""]:
        if line.startswith("|"):
            run.append(line)
            continue
        if len(run) >= 2:
            separator = [c for c in run[1].strip().strip("|").split("|")]
            if all(_SEPARATOR_CELL.match(c.strip()) for c in separator):
                result.append(Table(_cells(run[0]), [_cells(r) for r in run[2:]]))
        run = []
    return result
