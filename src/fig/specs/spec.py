"""A spec held in memory: its items, findings, packets and targets."""

from __future__ import annotations

from typing import Mapping

from fig.specs.lint import lint
from fig.specs.model import Finding, Item, Limits
from fig.specs.packet import packet_dict, target_definitions
from fig.specs.parse import parse_files


class UnknownItem(LookupError):
    """No item has the requested ID."""


class NotBuildable(ValueError):
    """The requested item is not a contract or a screen."""


class Spec:
    """The result of reading and checking a spec given as {path: text}."""

    def __init__(self, files: Mapping[str, str], limits: Mapping[str, int] | None = None):
        parsed = parse_files(files)
        self.items: list[Item] = parsed.items
        self.findings: list[Finding] = lint(parsed, Limits.from_mapping(limits))
        self._by_id = {item.id: item for item in self.items}

    @property
    def ok(self) -> bool:
        return not self.findings

    def report(self) -> dict:
        """The JSON object of `fig spec lint --json`."""
        return {"ok": self.ok, "items": len(self.items),
                "findings": [f.to_dict() for f in self.findings]}

    def packet(self, item_id: str) -> dict:
        """The packet of a contract or screen as a JSON-ready dict."""
        item = self._by_id.get(item_id)
        if item is None:
            raise UnknownItem(item_id)
        if not item.buildable:
            raise NotBuildable(item_id)
        return packet_dict(self._by_id, item)

    def targets(self) -> dict:
        """{"targets": [definitions], "skipped": [IDs not in scope]}."""
        return target_definitions(self._by_id)
