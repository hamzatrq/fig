"""`fig board serve`: start the board from its environment (C-213)."""

from __future__ import annotations

import os
import re
import sys

ROLE_VARIABLES = {"owner": "FIG_OWNER_TOKEN", "author": "FIG_AUTHOR_TOKEN",
                  "worker": "FIG_WORKER_TOKEN", "runner": "FIG_RUNNER_TOKEN"}
NUMBER_SETTINGS = {"FIG_ATTEMPT_BUDGET": "attempt_budget", "FIG_LEASE_MINUTES": "lease_minutes",
                   "FIG_QUESTION_BUDGET": "question_budget"}
PROJECT_ID_FORM = re.compile(r"^[a-z][a-z0-9-]{1,39}$")
USAGE = "usage: fig board serve [--host HOST] [--port PORT]\n"


class ConfigError(Exception):
    """The environment or the command line cannot start a board."""


def read_tokens(env: dict) -> dict:
    tokens = {}
    variables = dict(ROLE_VARIABLES)
    for role, variable in ROLE_VARIABLES.items():
        if not env.get(variable):
            raise ConfigError(f"{variable} is required.")
        tokens[role] = env[variable]
    if env.get("FIG_LAUNCHER_TOKEN"):
        tokens["launcher"] = env["FIG_LAUNCHER_TOKEN"]
        variables["launcher"] = "FIG_LAUNCHER_TOKEN"
    for role, variable in variables.items():
        clash = next((v for r, v in variables.items() if r != role and tokens[r] == tokens[role]), None)
        if clash:
            raise ConfigError(f"{variable} and {clash} must differ.")
    return tokens


def read_config(env: dict) -> dict:
    config = {}
    for variable, setting in NUMBER_SETTINGS.items():
        if variable in env:
            if not env[variable].isdigit():
                raise ConfigError(f"{variable} must be a whole number.")
            config[setting] = int(env[variable])
    flag = env.get("FIG_REQUIRE_DIFFERENT_VENDOR")
    if flag is not None:
        if flag not in ("true", "false"):
            raise ConfigError("FIG_REQUIRE_DIFFERENT_VENDOR must be true or false.")
        config["require_different_vendor"] = flag == "true"
    if "FIG_PROJECT" in env:
        project = env["FIG_PROJECT"]
        if not PROJECT_ID_FORM.match(project):
            raise ConfigError("FIG_PROJECT must be 2 to 40 lower-case letters, digits and -, starting with a letter.")
        config["project"] = project
    return config


def read_address(argv: list[str], env: dict) -> tuple[str, int]:
    host, port = "127.0.0.1", env.get("PORT", "8000")
    rest = argv[2:]
    while rest:
        if rest[0] not in ("--host", "--port") or len(rest) < 2:
            raise ConfigError(f"unexpected argument {rest[0]!r}.\n{USAGE}")
        if rest[0] == "--host":
            host = rest[1]
        else:
            port = rest[1]
        rest = rest[2:]
    if not port.isdigit():
        raise ConfigError("the port must be a whole number.")
    return host, int(port)


def main(argv: list[str]) -> int:
    if argv[1:2] != ["serve"]:
        sys.stderr.write(USAGE)
        return 2
    try:
        tokens = read_tokens(os.environ)
        config = read_config(os.environ)
        host, port = read_address(argv, os.environ)
    except ConfigError as error:
        sys.stderr.write(f"fig board serve: {error}\n")
        return 2
    import uvicorn

    from fig.board.app import create_app

    app = create_app(os.environ.get("FIG_DB", "fig.db"), tokens, config)
    uvicorn.run(app, host=host, port=port, log_level="warning")
    return 0
