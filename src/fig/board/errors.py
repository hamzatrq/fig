"""The refusal every part of the board raises and the HTTP layer renders."""

from __future__ import annotations


class Refusal(Exception):
    """A request the board refuses: HTTP status, error code and one sentence."""

    def __init__(self, status: int, code: str, message: str, **extra):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra

    def body(self) -> dict:
        return {"error": self.code, "message": self.message, **self.extra}
