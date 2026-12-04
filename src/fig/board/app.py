"""The board's web application: authentication, request checking and error bodies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from hmac import compare_digest
from pathlib import Path
from typing import Callable

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from fig.board.board import Board
from fig.board.errors import Refusal
from fig.board.lifecycle import Settings

INDEX = Path(__file__).parent / "static" / "index.html"
NAME_FORM = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
ALL_ROLES = ("owner", "author", "worker", "runner")
EVERY_ROLE = ("owner", "author", "worker", "runner", "overseer", "launcher")
BOARD_WIDE_ROLES = ("owner", "runner", "launcher")
SETTING_TYPES = {"attempt_budget": int, "lease_minutes": int, "question_budget": int,
                 "require_different_vendor": bool, "project": str}


@dataclass(frozen=True)
class Auth:
    role: str
    project: str | None
    session_worker: str | None = None
    session_vendor: str | None = None


def bad_request(message: str) -> Refusal:
    return Refusal(400, "BAD_REQUEST", message)


# ---- reading a request body ---------------------------------------------

class Body:
    """A JSON object from a request, read field by field with the form EN-205 asks for."""

    def __init__(self, data: dict):
        self.data = data

    @classmethod
    async def read(cls, request: Request) -> Body:
        try:
            data = await request.json()
        except ValueError:
            raise bad_request("The body is not valid JSON.")
        if not isinstance(data, dict):
            raise bad_request("The body must be a JSON object.")
        return cls(data)

    def text(self, name: str, *, required: bool = True, empty: bool = True) -> str | None:
        value = self.data.get(name)
        if value is None:
            if required:
                raise bad_request(f"{name} is required.")
            return None
        if not isinstance(value, str) or (not empty and not value):
            raise bad_request(f"{name} must be a{'' if empty else ' non-empty'} string.")
        return value

    def name(self, name: str) -> str:
        value = self.text(name)
        if not NAME_FORM.match(value):
            raise bad_request(f"{name} must be 1 to 64 letters, digits, _, . or -.")
        return value

    def boolean(self, name: str, default: bool) -> bool:
        value = self.data.get(name, default)
        if not isinstance(value, bool):
            raise bad_request(f"{name} must be true or false.")
        return value

    def integer(self, name: str) -> int:
        value = self.data.get(name)
        if not isinstance(value, int) or isinstance(value, bool):
            raise bad_request(f"{name} must be a whole number.")
        return value

    def options(self) -> list[dict]:
        value = self.data.get("options")
        if not isinstance(value, list) or not all(
                isinstance(o, dict) and isinstance(o.get("key"), str) and isinstance(o.get("label"), str)
                for o in value):
            raise bad_request("options must be a list of {key, label} objects.")
        return [{"key": o["key"], "label": o["label"]} for o in value]


# ---- the application ------------------------------------------------------

def create_app(db_path: str, tokens: dict, config: dict | None = None,
               clock: Callable[[], datetime] | None = None) -> FastAPI:
    """The complete board (D-5): `tokens` maps role to secret, `config` holds EN-204 settings."""
    settings = _settings(config or {})
    board = Board(db_path, settings, clock or (lambda: datetime.now(timezone.utc)))
    app = FastAPI(title="fig board", docs_url=None, redoc_url=None, openapi_url=None)
    _install_error_handlers(app)

    def role(*allowed: str):
        def check(request: Request) -> Auth:
            header = request.headers.get("authorization", "")
            scheme, _, raw = header.partition(" ")
            token = raw.strip()
            auth: Auth | None = None
            if scheme.lower() == "bearer" and token:
                found = next((name for name, secret in tokens.items()
                              if compare_digest(secret, token)), None)
                if found is not None:
                    proj = None if found in BOARD_WIDE_ROLES else board.first_project_id
                    auth = Auth(found, proj)
                else:
                    looked = board.lookup_token(token)
                    if looked is not None:
                        auth = Auth(looked[0], looked[1], looked[2], looked[3])
            if auth is None:
                raise Refusal(401, "UNAUTHORIZED", "A valid bearer token is required.")
            if auth.role not in allowed and not (auth.role == "overseer" and "author" in allowed):
                raise Refusal(403, "FORBIDDEN", f"The {auth.role} role may not do this.")
            return auth
        return Depends(check)

    def resolve_project(auth: Auth, project: str | None) -> str:
        if project is not None:
            if not board.has_project(project):
                raise Refusal(404, "UNKNOWN_PROJECT", f"There is no project {project!r}.")
            if auth.project is not None and auth.project != project:
                raise Refusal(403, "FORBIDDEN", f"This token does not belong to project {project!r}.")
            return project
        return auth.project if auth.project is not None else board.first_project_id

    def check_session_worker(auth: Auth, worker: str, vendor: str | None = None) -> None:
        if auth.session_worker is not None:
            if worker != auth.session_worker:
                raise Refusal(403, "FORBIDDEN", f"This session token may act only as {auth.session_worker}.")
            if vendor is not None and vendor != auth.session_vendor:
                raise Refusal(403, "FORBIDDEN", f"This session token may act only for {auth.session_vendor}.")

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    @app.get("/")
    def console():
        return FileResponse(INDEX, media_type="text/html")

    @app.post("/api/spec")
    async def publish(request: Request, project: str | None = None,
                      auth: Auth = role("author", "owner")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        files, limits = body.data.get("files"), body.data.get("limits")
        revision = body.text("revision", empty=False)
        if (not isinstance(files, dict) or not files
                or not all(isinstance(k, str) and isinstance(v, str) for k, v in files.items())):
            raise bad_request("files must be a non-empty object of file texts.")
        if limits is not None and not isinstance(limits, dict):
            raise bad_request("limits must be an object.")
        return board.publish(revision, files, limits, project_id=project_id, actor=auth.role)

    @app.post("/api/claims")
    async def claim(request: Request, project: str | None = None, auth: Auth = role("worker")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        worker, vendor = body.name("worker"), body.name("vendor")
        check_session_worker(auth, worker, vendor)
        return board.claim(worker, vendor, body.text("target", required=False), project_id=project_id)

    @app.post("/api/submissions")
    async def submit(request: Request, project: str | None = None, auth: Auth = role("worker")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        worker = body.name("worker")
        check_session_worker(auth, worker)
        return board.submit(worker, body.text("target"), body.text("commit", required=False),
                            body.text("note", required=False), _dispute(body), project_id=project_id)

    @app.get("/api/judge/queue", dependencies=[role("runner")])
    def queue():
        board.check_in()
        return board.queue()

    @app.get("/api/judge", dependencies=[role(*ALL_ROLES)])
    def judge():
        return board.judge()

    @app.post("/api/verdicts", dependencies=[role("runner")])
    async def verdict(request: Request):
        board.check_in()
        body = await Body.read(request)
        result = body.text("result")
        if result not in ("pass", "fail"):
            raise bad_request("result must be pass or fail.")
        return board.verdict(body.integer("submission"), result, body.text("report"),
                             body.data.get("locks"))

    @app.post("/api/questions", status_code=201)
    async def ask(request: Request, project: str | None = None, auth: Auth = role("worker")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        worker = body.name("worker")
        check_session_worker(auth, worker)
        return board.ask(worker, body.text("target", required=False),
                         body.text("question"), body.options(), body.text("recommended"),
                         body.text("flip", required=False), body.boolean("blocking", False),
                         project_id=project_id)

    @app.get("/api/cards")
    def cards(status: str | None = None, project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        if status not in (None, "open", "answered"):
            raise bad_request("status must be open or answered.")
        return board.cards(status, project_id=project_id)

    @app.get("/api/cards/{card_id}")
    def card(card_id: str, project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        return board.card(_card_number(card_id), project_id=project_id)

    @app.post("/api/cards/{card_id}/draft")
    async def draft(card_id: str, request: Request, project: str | None = None,
                    auth: Auth = role("overseer")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        option = body.text("option")
        reasoning = body.text("reasoning", empty=False)
        if len(reasoning) > 2000:
            raise bad_request("reasoning must be 1 to 2000 characters.")
        return board.draft_card(_card_number(card_id), project_id, option, reasoning)

    @app.post("/api/cards/{card_id}/answer")
    async def answer(card_id: str, request: Request, project: str | None = None,
                     auth: Auth = role("owner", "overseer")):
        project_id = resolve_project(auth, project)
        body = await Body.read(request)
        number = _card_number(card_id)
        return board.answer(number, body.text("option"), body.text("note", required=False),
                            project_id=project_id, actor=auth.role)

    @app.get("/api/actions")
    def actions(project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        return board.actions(project_id=project_id)

    @app.get("/api/status")
    def status(project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        return board.status(project_id=project_id)

    @app.get("/api/targets")
    def targets(state: str | None = None, module: str | None = None, worker: str | None = None,
                project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        return board.targets(project_id=project_id, state=state, module=module, worker=worker)

    @app.post("/api/projects", dependencies=[role("owner")], status_code=201)
    async def create_project(request: Request):
        body = await Body.read(request)
        project_id = body.text("id")
        name = body.text("name", empty=False) if "name" in body.data else None
        repo = body.text("repo", required=False)
        branch = body.text("branch", empty=False) if "branch" in body.data else None
        return board.create_project(project_id, name, repo, branch)

    @app.patch("/api/projects/{project_id}", dependencies=[role("owner")])
    async def update_project(project_id: str, request: Request):
        body = await Body.read(request)
        return board.update_project(project_id, body.data)

    @app.post("/api/projects/{project_id}/tokens", dependencies=[role("owner")], status_code=201)
    async def rotate_token(project_id: str, request: Request):
        body = await Body.read(request)
        return board.rotate_token(project_id, body.text("role"))

    @app.get("/api/projects")
    def projects(auth: Auth = role(*EVERY_ROLE)):
        return board.projects(project_id=auth.project)

    @app.get("/api/connections")
    def connections(auth: Auth = role("owner", "launcher")):
        return board.connections(include_value=(auth.role == "launcher"))

    @app.put("/api/connections/{name}")
    async def set_connection(name: str, request: Request, auth: Auth = role("owner", "launcher")):
        if name not in ("claude", "codex", "github"):
            raise Refusal(404, "UNKNOWN_CONNECTION", f"There is no connection {name!r}.")
        body = await Body.read(request)
        value = body.text("value", empty=False)
        if len(value) > 20000:
            raise bad_request("value must be 1 to 20000 characters.")
        return board.set_connection(name, value, include_value=(auth.role == "launcher"))

    @app.delete("/api/connections/{name}", dependencies=[role("owner")])
    def delete_connection(name: str):
        return board.delete_connection(name)

    @app.get("/api/launch", dependencies=[role("launcher")])
    def launch():
        return board.launch()

    @app.post("/api/sessions", dependencies=[role("launcher")], status_code=201)
    async def start_session(request: Request):
        body = await Body.read(request)
        project_id = body.text("project", empty=False)
        vendor = body.text("vendor", empty=False)
        hours = body.integer("hours") if "hours" in body.data else 3
        return board.start_session(project_id, vendor, hours)

    @app.patch("/api/sessions/{session_id}", dependencies=[role("launcher")])
    async def update_session(session_id: str, request: Request):
        number = _session_number(session_id)
        body = await Body.read(request)
        return board.set_session_sandbox(number, body.text("sandbox"))

    @app.post("/api/sessions/{session_id}/end", dependencies=[role("launcher")])
    async def end_session(session_id: str, request: Request):
        number = _session_number(session_id)
        body = await Body.read(request)
        raw_exit = body.data.get("exit_code")
        if raw_exit is not None and (not isinstance(raw_exit, int) or isinstance(raw_exit, bool)):
            raise bad_request("exit_code must be a whole number or null.")
        tail = body.text("tail", required=False)
        return board.end_session(number, raw_exit, tail)

    @app.get("/api/sessions", dependencies=[role("owner", "launcher")])
    def sessions(running: str | None = None):
        if running not in (None, "true", "false"):
            raise bad_request("running must be true or false.")
        return board.sessions(running=(running == "true"))

    @app.get("/api/items/{item_id}")
    def item(item_id: str, project: str | None = None, auth: Auth = role(*ALL_ROLES)):
        project_id = resolve_project(auth, project)
        return board.item(item_id, project_id=project_id)

    return app


def _dispute(body: Body) -> str | None:
    text = body.text("dispute", required=False, empty=False)
    if text is not None and len(text) > 2000:
        raise bad_request("dispute must be 1 to 2000 characters.")
    return text


def _card_number(card_id: str) -> int:
    if not card_id.isdigit():
        raise Refusal(404, "UNKNOWN_CARD", f"There is no card {card_id}.")
    return int(card_id)


def _session_number(session_id: str) -> int:
    if not session_id.isdigit():
        raise Refusal(404, "UNKNOWN_SESSION", f"There is no session {session_id}.")
    return int(session_id)


def _settings(config: dict) -> Settings:
    for name, value in config.items():
        kind = SETTING_TYPES.get(name)
        if kind is None or not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
            raise ValueError(f"bad board setting {name}={value!r}")
    return Settings(**config)


def _install_error_handlers(app: FastAPI) -> None:
    def respond(status: int, code: str, message: str, **extra) -> JSONResponse:
        return JSONResponse({"error": code, "message": message, **extra}, status_code=status)

    @app.exception_handler(Refusal)
    async def refusal(request: Request, error: Refusal):
        return respond(error.status, error.code, error.message, **error.extra)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, error: RequestValidationError):
        return respond(400, "BAD_REQUEST", "The request is not in the required form.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, error: StarletteHTTPException):
        if error.status_code == 404:
            return respond(404, "NOT_FOUND", "There is nothing at this address.")
        if error.status_code == 405:
            return respond(405, "METHOD_NOT_ALLOWED", "This address does not take that method.")
        return respond(error.status_code, "ERROR", "The request could not be handled.")
