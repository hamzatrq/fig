"""A small HTTP helper for the judge's two requests to the board."""

from __future__ import annotations

import json
import urllib.error
import urllib.request


class BoardRefused(Exception):
    """The board answered with a refusal (EN-205)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")


class BoardUnreachable(Exception):
    """Nothing answered at the board's address."""


def request(base_url: str, token: str, method: str, path: str, body: dict | None = None) -> dict:
    """Send one request and return the JSON answer; raise on refusal or no answer."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=data,
        method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        try:
            refusal = json.loads(exc.read())
            raise BoardRefused(str(refusal["error"]), str(refusal["message"])) from None
        except (ValueError, KeyError, TypeError):
            raise BoardRefused("HTTP_" + str(exc.code), str(exc.reason)) from None
    except (urllib.error.URLError, OSError):
        raise BoardUnreachable(base_url) from None
