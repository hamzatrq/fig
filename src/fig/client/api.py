"""The HTTP layer the client commands use to talk to the board.

    from fig.client.api import Board, BoardError, Unreachable, ConfigError

    board = Board.from_env(["FIG_BOARD_URL", "FIG_TOKEN"])
    body = board.get("/api/status", {"state": "ready"})   # parsed JSON body
    body = board.post("/api/claims", {"worker": "ann", "vendor": "x"})

`setting(name)` is the value of one of the four variables of EN-301: from the
environment, else from the settings file (EN-302: `~/.fig.env` or the file
named by `FIG_CONFIG`), else None. `Board.from_env(names)` checks the named
variables in the order given through `setting` and raises `ConfigError` for the
first one that is not set; `FIG_BOARD_URL` and `FIG_TOKEN` give the address and
the bearer token. Other names are only checked.

`get` and `post` return the parsed JSON body of a 2xx answer. A refusal
raises `BoardError` carrying `code` and `message` from the board's
`{"error", "message"}` body (plus `status` and the whole `body`). A board that
cannot be reached raises `Unreachable` carrying the `address`.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT_SECONDS = 60
SETTING_NAMES = ("FIG_BOARD_URL", "FIG_TOKEN", "FIG_WORKER", "FIG_VENDOR")


class ConfigError(Exception):
    """A needed environment variable is not set."""

    def __init__(self, variable: str):
        super().__init__(f"{variable} is not set")
        self.variable = variable


class BoardError(Exception):
    """The board refused a request."""

    def __init__(self, status: int, code: str, message: str, body: dict):
        super().__init__(f"{code}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.body = body


class Unreachable(Exception):
    """The board did not answer."""

    def __init__(self, address: str):
        super().__init__(address)
        self.address = address


def settings_path() -> str:
    """The settings file: `FIG_CONFIG` when set, otherwise `~/.fig.env`."""
    return os.environ.get("FIG_CONFIG") or os.path.join(os.path.expanduser("~"), ".fig.env")


def _read_settings_file() -> dict[str, str]:
    try:
        with open(settings_path(), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    values = {}
    for line in lines:
        name, separator, value = line.partition("=")
        if separator and name.strip() in SETTING_NAMES:
            values[name.strip()] = value.strip()
    return values


def setting(name: str) -> str | None:
    """The value of a variable of EN-301: the environment wins over the settings file."""
    return os.environ.get(name) or _read_settings_file().get(name) or None


class Board:
    """A board address and the token to call it with."""

    def __init__(self, url: str, token: str):
        self.url = url.rstrip("/")
        self.token = token

    @classmethod
    def from_env(cls, needed: list[str]) -> "Board":
        for name in needed:
            if not setting(name):
                raise ConfigError(name)
        return cls(setting("FIG_BOARD_URL") or "", setting("FIG_TOKEN") or "")

    def get(self, path: str, params: dict | None = None) -> dict:
        if params:
            path += "?" + urllib.parse.urlencode(params)
        return self._call("GET", path, None)

    def post(self, path: str, payload: dict) -> dict:
        return self._call("POST", path, payload)

    def _call(self, method: str, path: str, payload: dict | None) -> dict:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as answer:
                return json.loads(answer.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            raise _refusal(error) from error
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise Unreachable(self.url) from error


def _refusal(error: urllib.error.HTTPError) -> BoardError:
    try:
        body = json.loads(error.read().decode("utf-8"))
        code, message = str(body["error"]), str(body.get("message", ""))
    except (ValueError, KeyError, TypeError, AttributeError):
        body, code, message = {}, f"HTTP_{error.code}", str(error.reason)
    return BoardError(error.code, code, message, body)
