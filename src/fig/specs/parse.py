"""Turn spec files into items and the structure findings of R-101."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Mapping

from fig.specs.body import FENCE
from fig.specs.model import KINDS, Finding, Item

_HEADING = re.compile(r"^## +(([A-Z]+)-[1-9][0-9]*) +(\S.*)$")
_META = re.compile(r"^([A-Z][a-z]+): *(.*)$")
_LIST_KEYS = ("serves", "uses", "checks", "states")


@dataclass
class Parsed:
    """The items of a spec in file order, with what parsing alone found."""

    items: list[Item]
    findings: list[Finding]
    line_counts: dict[str, int]


def split_lines(text: str) -> list[str]:
    lines = [line.rstrip("\r") for line in text.split("\n")]
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def module_of(path: str) -> str:
    parts = path.split("/")
    return parts[1] if parts[0] == "modules" and len(parts) >= 3 else "product"


def parse_files(files: Mapping[str, str]) -> Parsed:
    """Read every file, in ascending path order, into items and findings."""
    parsed = Parsed([], [], {})
    seen: set[str] = set()
    for path in sorted(files):
        lines = split_lines(files[path])
        parsed.line_counts[path] = len(lines)
        for line_no, block in _blocks(path, lines, parsed.findings):
            item_id = _HEADING.match(block[0].rstrip()).group(1)
            if item_id in seen:
                parsed.findings.append(Finding(
                    "DUPLICATE_ID", item_id, path, line_no,
                    f"{item_id} is already defined earlier in the spec"))
                continue
            seen.add(item_id)
            parsed.items.append(_build_item(path, line_no, block))
    return parsed


def _blocks(path: str, lines: list[str], findings: list[Finding]):
    """Yield (heading line number, lines) of every well-formed heading's block."""
    current: list[str] | None = None
    start = 0
    in_fence = False
    for number, line in enumerate(lines, start=1):
        if line.startswith(FENCE):
            in_fence = not in_fence
        elif not in_fence and line.startswith("## "):
            if current is not None:
                yield start, current
            current = None
            match = _HEADING.match(line.rstrip())
            if match is None:
                findings.append(Finding(
                    "BAD_HEADING", None, path, number,
                    "A heading must read '## <ID>  <Title>' with an ID such as C-1 and a title"))
            elif match.group(2) not in KINDS:
                findings.append(Finding(
                    "UNKNOWN_KIND", None, path, number,
                    f"The prefix {match.group(2)} of {match.group(1)} is not a known kind"))
            else:
                current, start = [], number
        if current is not None:
            current.append(line)
    if current is not None:
        yield start, current


def _build_item(path: str, line_no: int, block: list[str]) -> Item:
    match = _HEADING.match(block[0].rstrip())
    item_id, prefix, title = match.group(1), match.group(2), match.group(3).rstrip()

    pairs = []
    index = 1
    while index < len(block) and (m := _META.match(block[index])):
        pairs.append((m.group(1).lower(), m.group(2).strip()))
        index += 1
    meta: dict = {}
    for key, value in pairs:
        if key not in meta:
            meta[key] = _split_list(value) if key in _LIST_KEYS else value

    body_lines = [line.rstrip() for line in block[index:]]
    while body_lines and not body_lines[0]:
        body_lines.pop(0)
    while body_lines and not body_lines[-1]:
        body_lines.pop()
    body = "\n".join(body_lines)

    text_lines = [line.rstrip() for line in block]
    while text_lines and not text_lines[-1]:
        text_lines.pop()
    text = "\n".join(text_lines)

    return Item(
        id=item_id, kind=KINDS[prefix], title=title, module=module_of(path),
        file=path, line=line_no, meta=meta, body=body, words=len(body.split()),
        text=text, hash=sha256(text), meta_keys=tuple(key for key, _ in pairs))


def _split_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]
