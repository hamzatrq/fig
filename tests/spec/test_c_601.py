"""C-601: command: run the launcher (E-601, E-602, E-603, E-610, E-611, E-613).

The examples use the shop spec, the cast of the board examples and the projects
of the board's project examples. `cafe` has `launch` true, its `repo` is the
`file://` address of a copy of the shop repository, and the shop spec is
published in it. The board is given a `launcher` token next to the other four.

"The fake sandbox service" (below) stands in for Railway's API on the test
machine: for each sandbox it runs the template commands, then every command,
with a shell on the test machine, gives every sandbox a home directory of its
own, and records every request. Stand-ins for `claude` and `codex` are on the
`PATH` its shell uses. Each records its arguments, its variables and the
directory it ran in, then exits 0 after printing `done` -- or, when the test says
it keeps running, runs until it is stopped. "The launcher runs" means
`fig launch --workdir W --once` with the launcher token, `W` an empty directory;
"a round" is one such run.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from conftest import free_port

LAUNCHER = "tok-launcher"
ENV_ID = "env-c601"
RAILWAY_TOKEN = "rw-token-c601"
TOML = '[judge]\ntest_dir = "tests/spec"\n'


# --------------------------------------------------------------------------
# The fake sandbox service
# --------------------------------------------------------------------------

def _exit_code(returncode: int) -> int:
    """As a shell reports it: a command ended by a signal exits 128 + the signal."""
    return 128 - returncode if returncode < 0 else returncode


class Command:
    def __init__(self, proc: subprocess.Popen, timeout: float | None):
        self.proc = proc
        self.records: list[dict] = []
        self.lock = threading.Lock()
        self.exit_code: int | None = None
        self.done = threading.Event()
        self.readers = [
            threading.Thread(target=self._read, args=(proc.stdout, "stdout"), daemon=True),
            threading.Thread(target=self._read, args=(proc.stderr, "stderr"), daemon=True),
        ]
        for t in self.readers:
            t.start()
        threading.Thread(target=self._wait, args=(timeout,), daemon=True).start()

    def _read(self, stream, kind):
        for chunk in iter(stream.readline, b""):
            with self.lock:
                self.records.append({"type": kind, "seq": len(self.records) + 1,
                                     "data": chunk.decode("utf-8", "replace")})

    def _wait(self, timeout):
        try:
            self.proc.wait(timeout=timeout or None)
        except subprocess.TimeoutExpired:
            self.stop()
            self.proc.wait()
        for t in self.readers:
            t.join(timeout=10)
        self.exit_code = _exit_code(self.proc.returncode)
        self.done.set()

    def stop(self, sig=signal.SIGTERM):
        if self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, sig)
            except ProcessLookupError:
                pass

    def output(self, kind):
        with self.lock:
            return "".join(r["data"] for r in self.records if r["type"] == kind)


class FakeSandboxService:
    """A stand-in for Railway's sandbox API that runs everything on this machine."""

    def __init__(self, root: Path, bin_dir: Path, token: str = RAILWAY_TOKEN, env_id: str = ENV_ID):
        self.root = root
        self.bin_dir = bin_dir
        self.token = token
        self.env_id = env_id
        self.lock = threading.Lock()
        self.sandboxes: dict[str, dict] = {}
        self.commands: list[dict] = []
        self.requests: list[tuple[str, str]] = []
        self.running: dict[tuple[str, str], Command] = {}
        service = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _body(self) -> bytes:
                n = int(self.headers.get("Content-Length") or 0)
                return self.rfile.read(n) if n else b""

            def _json(self, status, obj):
                data = json.dumps(obj).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                service.handle(self, "POST")

            def do_GET(self):
                service.handle(self, "GET")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        for cmd in list(self.running.values()):
            cmd.stop(signal.SIGKILL)

    def _env(self, sandbox: dict, extra: dict | None = None) -> dict:
        env = {
            "PATH": os.pathsep.join([str(self.bin_dir), os.path.dirname(sys.executable),
                                     os.environ.get("PATH", "/usr/bin:/bin")]),
            "HOME": str(sandbox["home"]),
            "LANG": "C.UTF-8",
        }
        env.update(sandbox["variables"])
        env.update(extra or {})
        return env

    def handle(self, h, method):
        parsed = urlparse(h.path)
        path, query = parsed.path, parse_qs(parsed.query)
        body = h._body()
        with self.lock:
            self.requests.append((method, path))

        if path == "/graphql/v2" and method == "POST":
            if h.headers.get("Project-Access-Token") != self.token:
                return h._json(200, {"errors": [{"message": "Not Authorized"}]})
            return h._json(200, self.graphql(json.loads(body or b"{}")))

        if path == "/api/v1/shell-sessions" and method == "POST":
            if h.headers.get("Project-Access-Token") != self.token:
                return h._json(403, {"error": "Not Authorized"})
            req = json.loads(body or b"{}")
            sid = req.get("instanceId")
            if (req.get("environmentId") != self.env_id or req.get("kind") != "sandbox"
                    or req.get("scope") != "shell" or sid not in self.sandboxes):
                return h._json(400, {"error": "bad shell session request"})
            return h._json(200, {"token": f"shell-{sid}", "baseUrl": self.url, "expiresInSec": 300})

        if path.startswith("/http/exec"):
            sid = h.headers.get("Authorization", "").removeprefix("Bearer shell-")
            sandbox = self.sandboxes.get(sid)
            if sandbox is None or sandbox["status"] != "RUNNING":
                return h._json(403, {"error": "no such sandbox"})
            return self.exec(h, method, path, query, body, sid, sandbox)

        h._json(404, {"error": "not found"})

    def _named_sandbox(self, query: str, variables: dict):
        texts = [query] + [json.dumps(v) for v in variables.values()]
        for sid, sandbox in self.sandboxes.items():
            if any(sid in t for t in texts):
                return sandbox
        return None

    def graphql(self, req: dict) -> dict:
        q = req.get("query") or ""
        variables = req.get("variables") or {}
        if "sandboxCreate" in q:
            given = variables.get("input") or next(
                (v for v in variables.values() if isinstance(v, dict) and "environmentId" in v), {})
            if given.get("environmentId") != self.env_id:
                return {"errors": [{"message": "unknown environment"}]}
            with self.lock:
                sid = f"sandbox-{len(self.sandboxes) + 1:04d}-c601"
                home = self.root / sid / "home"
                home.mkdir(parents=True)
                sandbox = {"id": sid, "status": "INITIALIZING", "home": home, "destroyed": False,
                           "instructions": list((given.get("template") or {}).get("instructions") or []),
                           "variables": dict(given.get("variables") or {}), "input": given}
                self.sandboxes[sid] = sandbox
            status = "RUNNING"
            for instruction in sandbox["instructions"]:
                done = subprocess.run(["bash", "-c", instruction], cwd=home, env=self._env(sandbox),
                                      capture_output=True, timeout=120)
                if done.returncode != 0:
                    status = "FAILED"
                    break
            sandbox["status"] = status
            return {"data": {"sandboxCreate": {"id": sid, "status": status}}}
        if "sandboxDestroy" in q:
            sandbox = self._named_sandbox(q, variables)
            if sandbox is None:
                return {"errors": [{"message": "unknown sandbox"}]}
            sandbox["destroyed"] = True
            sandbox["status"] = "DESTROYED"
            for (sid, _), cmd in list(self.running.items()):
                if sid == sandbox["id"]:
                    cmd.stop(signal.SIGKILL)
            return {"data": {"sandboxDestroy": True}}
        if "sandbox" in q:
            sandbox = self._named_sandbox(q, variables)
            if sandbox is None:
                return {"errors": [{"message": "unknown sandbox"}]}
            return {"data": {"sandbox": {"id": sandbox["id"], "status": sandbox["status"]}}}
        return {"errors": [{"message": "unknown operation"}]}

    def exec(self, h, method, path, query, body, sid, sandbox):
        parts = path.split("/")  # ["", "http", "exec", name?, action?]
        if method == "POST" and path == "/http/exec":
            req = json.loads(body or b"{}")
            name, cwd = req.get("sessionName"), req.get("cwd")
            if not name or not re.fullmatch(r"[a-z0-9-]{1,64}", name) or (sid, name) in self.running:
                return h._json(400, {"error": "bad or repeated sessionName"})
            run_in = Path(os.path.expanduser(cwd.replace("~", str(sandbox["home"]), 1))) if cwd else sandbox["home"]
            if not run_in.is_dir():
                return h._json(400, {"error": "cwd does not exist"})
            with self.lock:
                self.commands.append({"sandbox": sid, "name": name, "command": req.get("command", ""),
                                      "cwd": cwd, "env": dict(req.get("env") or {})})
            proc = subprocess.Popen(["bash", "-c", req.get("command", "")], cwd=run_in,
                                    env=self._env(sandbox, req.get("env")),
                                    stdin=subprocess.PIPE if req.get("stdin") else subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    start_new_session=True)
            cmd = Command(proc, req.get("timeoutSec"))
            self.running[(sid, name)] = cmd
            if req.get("wait") and not req.get("stdin") and cmd.done.wait(timeout=30):
                return h._json(200, {"sessionName": name, "exitCode": cmd.exit_code,
                                     "stdout": cmd.output("stdout"), "stderr": cmd.output("stderr"),
                                     "truncated": False, "timedOut": False})
            return h._json(202, {"sessionName": name, "running": True})

        name = parts[3] if len(parts) > 3 else ""
        cmd = self.running.get((sid, name))
        if cmd is None:
            return h._json(404, {"error": "no such command"})
        action = parts[4] if len(parts) > 4 else ""
        if method == "POST" and action == "stdin":
            if cmd.proc.stdin is None:
                return h._json(400, {"error": "command was not started with stdin"})
            cmd.proc.stdin.write(body)
            cmd.proc.stdin.flush()
            if query.get("close", ["false"])[0] == "true":
                cmd.proc.stdin.close()
            h.send_response(204)
            h.end_headers()
            return
        if method == "POST" and action == "kill":
            req = json.loads(body or b"{}")
            cmd.stop(getattr(signal, "SIG" + str(req.get("signal") or "TERM"), signal.SIGTERM))
            return h._json(200, {"sessionName": name})
        if method == "GET" and action == "logs":
            with cmd.lock:
                lines = [json.dumps(r) for r in cmd.records]
            if cmd.done.is_set():
                lines.append(json.dumps({"type": "exit", "exitCode": cmd.exit_code,
                                         "exitedAt": "2026-12-03T10:00:00Z"}))
            data = ("\n".join(lines) + "\n").encode()
            h.send_response(200)
            h.send_header("Content-Type", "application/x-ndjson")
            h.send_header("Content-Length", str(len(data)))
            h.end_headers()
            h.wfile.write(data)
            return
        if method == "GET" and action == "":
            if query.get("wait", ["false"])[0] == "true":
                cmd.done.wait(timeout=30)
            if cmd.done.is_set():
                return h._json(200, {"sessionName": name, "running": False, "exitCode": cmd.exit_code,
                                     "exitedAt": "2026-12-03T10:00:00Z"})
            return h._json(200, {"sessionName": name, "running": True})
        return h._json(404, {"error": "not found"})

    # ---- what the tests look at ----------------------------------------------

    def agent(self, sid: str) -> Command | None:
        """The command the launcher started under the session name `agent` in a sandbox."""
        return self.running.get((sid, "agent"))


STAND_IN = """#!{python}
import json, os, pathlib, sys, time
name = pathlib.Path(sys.argv[0]).name
record = {{"name": name, "args": sys.argv[1:], "env": dict(os.environ), "cwd": os.getcwd()}}
(pathlib.Path({records!r}) / f"{{name}}-{{os.getpid()}}.json").write_text(json.dumps(record))
if pathlib.Path({mode!r}).read_text().strip() == "keep running":
    print("working", flush=True)
    while True:
        time.sleep(1)
print("done")
"""


class StandIns:
    """`claude` and `codex` on the fake service's PATH."""

    def __init__(self, root: Path):
        self.bin = root / "bin"
        self.records = root / "records"
        self.mode = root / "mode"
        self.bin.mkdir(parents=True)
        self.records.mkdir()
        self.mode.write_text("exit", encoding="utf-8")
        for name in ("claude", "codex"):
            path = self.bin / name
            path.write_text(STAND_IN.format(python=sys.executable, records=str(self.records),
                                            mode=str(self.mode)), encoding="utf-8")
            path.chmod(0o755)

    def keep_running(self):
        self.mode.write_text("keep running", encoding="utf-8")

    def runs(self) -> list[dict]:
        return [json.loads(p.read_text()) for p in sorted(self.records.glob("*.json"))]


# --------------------------------------------------------------------------
# The board, cafe and the launcher
# --------------------------------------------------------------------------

class World:
    def __init__(self, tmp_path, live_board, tokens, git_repo):
        tokens["launcher"] = LAUNCHER
        self.tmp = tmp_path
        self.live = live_board()
        self.shop = git_repo("shop")
        self.shop.write("fig.toml", TOML)
        self.shop.write("README.md", "the shop\n")
        self.commit = self.shop.commit("the shop")
        r = self.live.post("owner", "/api/projects", {"id": "cafe", "repo": self.shop.path.resolve().as_uri()})
        assert r.status_code == 201, r.text
        self.cafe = r.json()["tokens"]
        r = self.live.http.patch("/api/projects/cafe", headers=self.live.headers("owner"), json={"launch": True})
        assert r.status_code == 200, r.text
        assert self.live.publish(role=self.cafe["author"]).status_code == 200
        self.stand_ins = StandIns(tmp_path / "stand-ins")
        self.service = FakeSandboxService(tmp_path / "fake-railway", self.stand_ins.bin)
        self._workdirs = 0

    def connect(self, name: str, value: str):
        r = self.live.http.put(f"/api/connections/{name}", headers=self.live.headers("owner"), json={"value": value})
        assert r.status_code == 200, r.text

    def workdir(self) -> Path:
        self._workdirs += 1
        w = self.tmp / f"W{self._workdirs}"
        w.mkdir()
        return w

    def env(self, **extra) -> dict:
        env = self.live.env("launcher", RAILWAY_TOKEN=RAILWAY_TOKEN, RAILWAY_ENVIRONMENT_ID=ENV_ID,
                            FIG_RAILWAY_API=self.service.url)
        env.update({k: str(v) for k, v in extra.items()})
        return env

    def sessions(self, running: bool = False) -> list[dict]:
        r = self.live.get(LAUNCHER, "/api/sessions", {"running": "true"} if running else None)
        assert r.status_code == 200, r.text
        return r.json()["sessions"]

    def verify_every_target(self):
        """Every target of cafe verified: tests by `ann` (anthropic), builds by `oz` (openai)."""
        token = self.cafe["worker"]
        vendors = {"ann": "anthropic", "oz": "openai"}
        for _ in range(100):
            r = self.live.get("owner", "/api/targets", {"project": "cafe"})
            targets = r.json()["targets"]
            ready = [t["id"] for t in targets if t["state"] == "ready"]
            if not ready:
                break
            target = ready[0]
            worker = "oz" if target.endswith(".build") else "ann"
            r = self.live.post(token, "/api/claims", {"worker": worker, "vendor": vendors[worker], "target": target})
            assert r.status_code == 200, r.text
            r = self.live.post(token, "/api/submissions", {"worker": worker, "target": target, "commit": self.commit})
            assert r.status_code == 200, r.text
            if target.endswith(".test"):
                slug = target.split(".")[0].lower().replace("-", "_")
                locks = {f"tests/spec/test_{slug}.py": "f" * 40}
            else:
                locks = {}
            r = self.live.verdict(r.json()["submission"]["id"], "pass", locks=locks)
            assert r.status_code == 200, r.text
        assert all(t["state"] == "verified" for t in targets), targets

    def close(self):
        self.service.close()


@pytest.fixture
def world(tmp_path, live_board, tokens, git_repo, monkeypatch):
    for name in ("RAILWAY_TOKEN", "RAILWAY_ENVIRONMENT_ID"):
        monkeypatch.delenv(name, raising=False)
    w = World(tmp_path, live_board, tokens, git_repo)
    yield w
    w.close()


def launch(run_fig, world, workdir, **extra):
    return run_fig("launch", "--workdir", workdir, "--once", env=world.env(**extra), timeout=300)


def lines(proc) -> list[str]:
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def wait_until(check, seconds=30):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check():
            return True
        time.sleep(0.1)
    return check()


# --------------------------------------------------------------------------
# Examples
# --------------------------------------------------------------------------

def test_e601_starting_a_session_where_there_is_work(run_fig, world):
    """E-601: `started claude-1 for cafe`; session 1 of cafe for anthropic holds the sandbox's ID."""
    world.connect("claude", "tok-c")
    world.connect("github", "gh-e601")

    proc = launch(run_fig, world, world.workdir())

    assert proc.returncode == 0, proc.stderr
    assert lines(proc) == ["started claude-1 for cafe"]
    assert len(world.service.sandboxes) == 1
    sandbox_id = next(iter(world.service.sandboxes))
    sessions = world.sessions()
    assert len(sessions) == 1
    s = sessions[0]
    assert s["id"] == 1
    assert s["project"] == "cafe"
    assert s["vendor"] == "anthropic"
    assert s["worker"] == "claude-1"
    assert s["sandbox"] == sandbox_id


def test_e602_nothing_to_start(run_fig, world):
    """E-602: with every target verified the launcher prints nothing and makes no sandbox."""
    world.connect("claude", "tok-c")
    world.verify_every_target()

    proc = launch(run_fig, world, world.workdir())

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == ""
    assert world.service.sandboxes == {}
    assert world.sessions() == []


def test_c601_no_vendor_connection_starts_nothing(run_fig, world):
    """C-601 / C-221: without the `claude` and `codex` connections no vendor is listed, so nothing starts."""
    world.connect("github", "gh-c601")

    proc = launch(run_fig, world, world.workdir())

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == ""
    assert world.service.sandboxes == {}


def test_e603_no_more_than_the_allowed_sessions(run_fig, world):
    """E-603: FIG_MAX_SESSIONS 2 and a stand-in that keeps running: claude-1, claude-2, then nothing."""
    world.connect("claude", "tok-c")
    world.stand_ins.keep_running()
    w = world.workdir()

    first = launch(run_fig, world, w, FIG_MAX_SESSIONS=2)
    second = launch(run_fig, world, w, FIG_MAX_SESSIONS=2)
    third = launch(run_fig, world, w, FIG_MAX_SESSIONS=2)

    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert third.returncode == 0, third.stderr
    assert lines(first) == ["started claude-1 for cafe"]
    assert lines(second) == ["started claude-2 for cafe"]
    assert lines(third) == []
    assert len(world.sessions(running=True)) == 2
    assert len(world.service.sandboxes) == 2


def test_c601_one_session_per_vendor_by_default(run_fig, world):
    """C-601 / EN-601: FIG_MAX_SESSIONS defaults to 1."""
    world.connect("claude", "tok-c")
    world.stand_ins.keep_running()
    w = world.workdir()

    first = launch(run_fig, world, w)
    second = launch(run_fig, world, w)

    assert lines(first) == ["started claude-1 for cafe"], first.stdout + first.stderr
    assert second.returncode == 0, second.stderr
    assert lines(second) == []
    assert len(world.service.sandboxes) == 1


def test_e610_a_launcher_started_again_looks_after_running_sessions(run_fig, world):
    """E-610: a new launcher with another workdir ends claude-1, whose stand-in exited 0."""
    world.connect("claude", "tok-c")
    proc = launch(run_fig, world, world.workdir())
    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = next(iter(world.service.sandboxes))
    assert wait_until(lambda: world.service.agent(sandbox_id) is not None
                      and world.service.agent(sandbox_id).done.is_set())
    assert world.stand_ins.runs(), "the claude stand-in never ran"

    proc = launch(run_fig, world, world.workdir())

    assert proc.returncode == 0, proc.stderr
    assert "ended claude-1: exit 0" in lines(proc)
    assert world.service.sandboxes[sandbox_id]["destroyed"] is True


def test_e613_a_session_whose_time_ran_out_while_no_launcher_ran(run_fig, world, clock):
    """E-613: past `ends_at` the stand-in is stopped, `ended claude-1: exit <code>`, sandbox destroyed."""
    world.connect("claude", "tok-c")
    world.stand_ins.keep_running()
    proc = launch(run_fig, world, world.workdir())
    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = next(iter(world.service.sandboxes))
    assert wait_until(lambda: world.stand_ins.runs() != [])
    agent = world.service.agent(sandbox_id)
    assert agent is not None and not agent.done.is_set()

    clock.advance(hours=3, minutes=1)
    assert world.sessions(running=True) == []

    proc = launch(run_fig, world, world.workdir())

    assert proc.returncode == 0, proc.stderr
    assert any(re.fullmatch(r"ended claude-1: exit \d+", ln) for ln in lines(proc)), proc.stdout
    assert wait_until(lambda: agent.done.is_set(), 15), "the stand-in's command was not stopped"
    assert world.service.sandboxes[sandbox_id]["destroyed"] is True


def test_e611_missing_configuration(run_fig, world):
    """E-611: without RAILWAY_TOKEN the launcher exits 2 naming it, and makes nothing."""
    world.connect("claude", "tok-c")
    env = world.env()
    del env["RAILWAY_TOKEN"]

    proc = run_fig("launch", "--workdir", world.workdir(), "--once", env=env)

    assert proc.returncode == 2
    assert "error: CONFIG: RAILWAY_TOKEN is not set" in proc.stderr
    assert world.service.sandboxes == {}
    assert world.sessions() == []


@pytest.mark.parametrize("missing", ["FIG_BOARD_URL", "FIG_TOKEN", "RAILWAY_ENVIRONMENT_ID"])
def test_c601_every_needed_variable_is_checked(run_fig, world, missing):
    """C-601 / EN-601: a missing variable without a default exits 2 before the board is contacted."""
    world.connect("claude", "tok-c")
    env = world.env()
    del env[missing]

    proc = run_fig("launch", "--workdir", world.workdir(), "--once", env=env)

    assert proc.returncode == 2
    assert f"error: CONFIG: {missing} is not set" in proc.stderr
    assert world.service.sandboxes == {}
    assert world.sessions() == []


@pytest.mark.parametrize("variable, value", [("FIG_MAX_SESSIONS", "many"), ("FIG_SESSION_HOURS", "two")])
def test_c601_a_value_of_the_wrong_form(run_fig, world, variable, value):
    """C-601 / EN-601: a value of the wrong form exits 2 with `<VARIABLE> is not valid`."""
    world.connect("claude", "tok-c")

    proc = launch(run_fig, world, world.workdir(), **{variable: value})

    assert proc.returncode == 2
    assert f"error: CONFIG: {variable} is not valid" in proc.stderr
    assert world.service.sandboxes == {}
    assert world.sessions() == []


def test_c601_an_unreachable_board_with_once(run_fig, world):
    """C-601 / EN-601: an unreachable board is reported as the client commands report it."""
    env = world.env(FIG_BOARD_URL=f"http://127.0.0.1:{free_port()}")

    proc = run_fig("launch", "--workdir", world.workdir(), "--once", env=env)

    assert proc.returncode == 2
    assert proc.stderr.startswith("error: UNREACHABLE:"), proc.stderr


def test_c601_a_board_refusal(run_fig, world):
    """C-601 / EN-601: a refusal by the board is reported as the client commands report it."""
    env = world.env(FIG_TOKEN="not-a-token")

    proc = run_fig("launch", "--workdir", world.workdir(), "--once", env=env)

    assert proc.returncode == 1
    assert proc.stderr.startswith("error: UNAUTHORIZED:"), proc.stderr


def _read_until(stream, wanted: str, seconds: float) -> str:
    """Read lines from a pipe until one contains `wanted` or time runs out."""
    seen: list[str] = []
    done = threading.Event()

    def reader():
        for line in iter(stream.readline, ""):
            seen.append(line)
            if wanted in line:
                done.set()
                return
        done.set()

    threading.Thread(target=reader, daemon=True).start()
    done.wait(seconds)
    return "".join(seen)


def test_c601_rounds_go_on_without_once(start_fig, world):
    """C-601: without --once the launcher starts a round every SECONDS, for ever."""
    world.connect("claude", "tok-c")
    world.stand_ins.keep_running()

    proc = start_fig("launch", "--workdir", world.workdir(), "--interval", "1",
                     env=world.env(FIG_MAX_SESSIONS=2))

    out = _read_until(proc.stdout, "started claude-2 for cafe", 120)
    assert "started claude-1 for cafe" in out, out
    assert "started claude-2 for cafe" in out, out
    assert proc.poll() is None, "the launcher stopped after its rounds"


def test_c601_an_unreachable_board_without_once_is_retried(start_fig, world):
    """C-601: without --once an unreachable board is written as `board unreachable, retrying`."""
    world.connect("claude", "tok-c")
    world.live.stop()

    proc = start_fig("launch", "--workdir", world.workdir(), "--interval", "1", env=world.env())

    err = _read_until(proc.stderr, "board unreachable, retrying", 60)
    assert "board unreachable, retrying" in err, err
    assert proc.poll() is None, "the launcher stopped instead of trying again"


def test_c601_an_unreachable_sandbox_service_without_once_is_retried(start_fig, world):
    """C-601: without --once an unreachable sandbox service is written as `sandbox unavailable, retrying`."""
    world.connect("claude", "tok-c")
    world.service.close()

    proc = start_fig("launch", "--workdir", world.workdir(), "--interval", "1", env=world.env())

    err = _read_until(proc.stderr, "sandbox unavailable, retrying", 60)
    assert "sandbox unavailable, retrying" in err, err
    assert proc.poll() is None, "the launcher stopped instead of trying again"
