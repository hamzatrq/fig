"""Plain data of the specs module: items, findings, limits and item order."""

from __future__ import annotations

from dataclasses import dataclass, field, fields

# Prefix of an ID -> kind. The order is the natural order of kinds.
KINDS = {
    "J": "journey",
    "G": "term",
    "D": "decision",
    "EN": "entity",
    "L": "lifecycle",
    "R": "rule",
    "C": "contract",
    "S": "screen",
    "I": "invariant",
    "E": "example",
}
BUILDABLE_KINDS = ("contract", "screen")

_PREFIX_ORDER = {prefix: number for number, prefix in enumerate(KINDS)}


def natural_key(item_id: str) -> tuple[int, int]:
    """Sort key for IDs: by kind in the order of KINDS, then by number."""
    prefix, _, number = item_id.partition("-")
    return _PREFIX_ORDER[prefix], int(number)


@dataclass(frozen=True)
class Item:
    """One parsed item of a spec."""

    id: str
    kind: str
    title: str
    module: str
    file: str
    line: int
    meta: dict
    body: str
    words: int
    text: str
    hash: str
    # Every metadata key as written, in order, repeats included (not in JSON).
    meta_keys: tuple[str, ...] = field(default=(), repr=False)

    @property
    def buildable(self) -> bool:
        return self.kind in BUILDABLE_KINDS

    @property
    def links(self) -> list[str]:
        """The IDs in Serves, Uses and Checks."""
        return [i for key in ("serves", "uses", "checks") for i in self.meta.get(key, [])]

    def to_dict(self) -> dict:
        return {
            "id": self.id, "kind": self.kind, "title": self.title, "module": self.module,
            "file": self.file, "line": self.line, "meta": self.meta, "body": self.body,
            "words": self.words, "text": self.text, "hash": self.hash,
        }


@dataclass(frozen=True)
class Finding:
    """One problem found in a spec."""

    code: str
    item: str | None
    file: str
    line: int
    message: str

    @classmethod
    def about(cls, code: str, item: Item, message: str) -> Finding:
        return cls(code, item.id, item.file, item.line, message)

    def to_dict(self) -> dict:
        return {"code": self.code, "item": self.item, "file": self.file,
                "line": self.line, "message": self.message}


@dataclass(frozen=True)
class Limits:
    """The size limits of R-106."""

    item_words: int = 400
    file_lines: int = 300
    packet_words: int = 6000

    @classmethod
    def from_mapping(cls, values) -> Limits:
        """Defaults overridden by `values`. Unknown names are ignored.

        Raises ValueError when a known setting is not a non-negative integer.
        """
        known = {f.name for f in fields(cls)}
        chosen = {}
        for name, value in (values or {}).items():
            if name not in known:
                continue
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"limit {name} must be a non-negative integer")
            chosen[name] = value
        return cls(**chosen)
