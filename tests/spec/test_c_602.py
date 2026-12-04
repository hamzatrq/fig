"""C-602: one session from start to end (E-604 .. E-609, E-612).

The examples use the shop spec, the cast of the board examples and the projects
of the board's project examples. `cafe` has `launch` true, its `repo` is the
`file://` address of a copy of the shop repository, and the shop spec is
published in it. The board is given a `launcher` token next to the other four.

"The fake sandbox service" (below) stands in for Railway's API on the test
machine: for each sandbox it runs the template commands, then every command,
with a shell on the test machine, gives every sandbox a home directory of its
own, and records every request. Stand-ins for `claude` and `codex` are on the
`PATH` its shell uses. Each records its arguments, its variables and the
directory it ran in, then exits 0 after printing `done`, unless the test says
otherwise. "The launcher runs" means `fig launch --workdir W --once` with the
launcher token, `W` an empty directory; "a round" is one such run, and the
rounds of one test share their `W` unless the test says otherwise.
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
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

LAUNCHER = "tok-launcher"
ENV_ID = "env-c602"
RAILWAY_TOKEN = "rw-token-c602"
TOML = '[judge]\ntest_dir = "tests/spec"\n'
PROMPT = ("You are a fig worker for this repository. Use the fig skill: run whoami, then claim a target, "
          "do the work, commit, push and submit, and keep going until claim says there is nothing to claim.")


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
                sid = f"sandbox-{len(self.sandboxes) + 1:04d}-c602"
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
import json, os, pathlib, stat, sys, time
name = pathlib.Path(sys.argv[0]).name
mode = json.loads(pathlib.Path({mode!r}).read_text())
auth = pathlib.Path.home() / ".codex" / "auth.json"
record = {{"name": name, "args": sys.argv[1:], "env": dict(os.environ), "cwd": os.getcwd(),
          "auth": auth.read_text() if auth.exists() else None,
          "auth_mode": stat.S_IMODE(auth.stat().st_mode) if auth.exists() else None}}
(pathlib.Path({records!r}) / f"{{name}}-{{os.getpid()}}.json").write_text(json.dumps(record))
if mode.get("print_env"):
    for key in sorted(os.environ):
        print(f"{{key}}={{os.environ[key]}}")
if mode.get("write_auth") is not None:
    auth.write_text(mode["write_auth"])
if mode.get("keep_running"):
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
        self.mode = root / "mode.json"
        self.bin.mkdir(parents=True)
        self.records.mkdir()
        self.set()
        for name in ("claude", "codex"):
            path = self.bin / name
            path.write_text(STAND_IN.format(python=sys.executable, records=str(self.records),
                                            mode=str(self.mode)), encoding="utf-8")
            path.chmod(0o755)

    def set(self, keep_running=False, print_env=False, write_auth=None):
        self.mode.write_text(json.dumps({"keep_running": keep_running, "print_env": print_env,
                                         "write_auth": write_auth}), encoding="utf-8")

    def runs(self) -> list[dict]:
        return [json.loads(p.read_text()) for p in sorted(self.records.glob("*.json"))]


# --------------------------------------------------------------------------
# The board, cafe and the launcher
# --------------------------------------------------------------------------

class World:
    def __init__(self, tmp_path, live_board, tokens, git_repo, clock):
        tokens["launcher"] = LAUNCHER
        self.tmp = tmp_path
        self.clock = clock
        self.live = live_board()
        self.shop = git_repo("shop")
        self.shop.write("fig.toml", TOML)
        self.shop.write("README.md", "the shop\n")
        self.head = self.shop.commit("the shop")
        r = self.live.post("owner", "/api/projects", {"id": "cafe", "repo": self.shop.path.resolve().as_uri()})
        assert r.status_code == 201, r.text
        self.cafe = r.json()["tokens"]
        self.patch_cafe({"launch": True})
        assert self.live.publish(role=self.cafe["author"]).status_code == 200
        self.stand_ins = StandIns(tmp_path / "stand-ins")
        self.service = FakeSandboxService(tmp_path / "fake-railway", self.stand_ins.bin)
        self._workdirs = 0
        self.w = self.workdir()

    def patch_cafe(self, body: dict):
        r = self.live.http.patch("/api/projects/cafe", headers=self.live.headers("owner"), json=body)
        assert r.status_code == 200, r.text

    def connect(self, name: str, value: str):
        r = self.live.http.put(f"/api/connections/{name}", headers=self.live.headers("owner"), json={"value": value})
        assert r.status_code == 200, r.text

    def connection(self, name: str) -> dict:
        r = self.live.get(LAUNCHER, "/api/connections")
        assert r.status_code == 200, r.text
        return {c["name"]: c for c in r.json()["connections"]}[name]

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

    def session(self, session_id: int) -> dict:
        return {s["id"]: s for s in self.sessions()}[session_id]

    def close(self):
        self.service.close()


@pytest.fixture
def world(tmp_path, live_board, tokens, git_repo, clock, monkeypatch):
    for name in ("RAILWAY_TOKEN", "RAILWAY_ENVIRONMENT_ID"):
        monkeypatch.delenv(name, raising=False)
    w = World(tmp_path, live_board, tokens, git_repo, clock)
    yield w
    w.close()


def launch(run_fig, world, workdir=None, **extra):
    return run_fig("launch", "--workdir", workdir or world.w, "--once", env=world.env(**extra), timeout=300)


def lines(proc) -> list[str]:
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def wait_until(check, seconds=30):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if check():
            return True
        time.sleep(0.1)
    return check()


def only_sandbox(world) -> str:
    assert len(world.service.sandboxes) == 1, list(world.service.sandboxes)
    return next(iter(world.service.sandboxes))


def wait_for_agent_exit(world, sandbox_id):
    assert wait_until(lambda: world.service.agent(sandbox_id) is not None
                      and world.service.agent(sandbox_id).done.is_set()), "the stand-in did not exit"


def at(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# Examples
# --------------------------------------------------------------------------

def test_e604_what_the_session_is_given(run_fig, world):
    """E-604: the claude stand-in runs in ~/repo, a clone at main, with the session's arguments and variables."""
    world.connect("claude", "tok-c")
    world.connect("github", "gh-e604")

    proc = launch(run_fig, world)

    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = only_sandbox(world)
    assert wait_until(lambda: world.stand_ins.runs() != [])
    runs = world.stand_ins.runs()
    assert [r["name"] for r in runs] == ["claude"]
    run = runs[0]
    home = world.service.sandboxes[sandbox_id]["home"]
    assert Path(run["cwd"]).resolve() == (home / "repo").resolve()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=run["cwd"], capture_output=True, text=True)
    assert head.stdout.strip() == world.head
    remote = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=run["cwd"], capture_output=True, text=True)
    assert remote.stdout.strip() == "main"

    assert run["args"] == ["-p", PROMPT, "--dangerously-skip-permissions"]

    env = run["env"]
    assert env["FIG_BOARD_URL"] == world.live.url
    assert env["FIG_WORKER"] == "claude-1"
    assert env["FIG_VENDOR"] == "anthropic"
    assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "tok-c"
    assert env["FIG_GIT_TOKEN"] == "gh-e604"
    assert env["GIT_AUTHOR_NAME"] == env["GIT_COMMITTER_NAME"] == "claude-1"
    assert env["GIT_AUTHOR_EMAIL"] == env["GIT_COMMITTER_EMAIL"] == "claude-1@fig.invalid"
    assert all(LAUNCHER not in value for value in env.values())
    # FIG_TOKEN is the session token: a worker token of cafe that acts as claude-1.
    token = env["FIG_TOKEN"]
    assert re.fullmatch(r"fig_\S{40}", token), token
    r = world.live.post(token, "/api/claims", {"worker": "claude-1", "vendor": "anthropic"})
    assert r.status_code == 200, r.text
    r = world.live.post(token, "/api/claims", {"worker": "ann", "vendor": "anthropic"})
    assert r.status_code == 403, r.text


def test_c602_no_github_connection_no_git_token(run_fig, world):
    """C-602 / EN-602: FIG_GIT_TOKEN is given only when the `github` connection is set."""
    world.connect("claude", "tok-c")

    proc = launch(run_fig, world)

    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    assert wait_until(lambda: world.stand_ins.runs() != [])
    assert "FIG_GIT_TOKEN" not in world.stand_ins.runs()[0]["env"]


def test_e605_the_tools_of_the_projects_setup(run_fig, world):
    """E-605: the sandbox is made with the `setup` of fig.toml at the head of main."""
    world.connect("claude", "tok-c")
    world.shop.write("fig.toml", TOML + 'setup = ["echo tools > tools.txt"]\n')
    world.head = world.shop.commit("setup")

    proc = launch(run_fig, world)

    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox = world.service.sandboxes[only_sandbox(world)]
    assert sandbox["instructions"] == ["echo tools > tools.txt"]
    assert (sandbox["home"] / "tools.txt").read_text().strip() == "tools"


def test_c602_the_clone_is_brought_up_to_the_head(run_fig, world):
    """C-602: a later round reads `setup` from the head of the branch, not from the first clone."""
    world.connect("claude", "tok-c")
    proc = launch(run_fig, world)
    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    first = only_sandbox(world)
    wait_for_agent_exit(world, first)

    world.shop.write("fig.toml", TOML + 'setup = ["echo later > later.txt"]\n')
    world.head = world.shop.commit("setup later")
    proc = launch(run_fig, world)

    assert "started claude-2 for cafe" in lines(proc), proc.stdout + proc.stderr
    assert world.service.sandboxes[first]["instructions"] == []
    second = [sid for sid in world.service.sandboxes if sid != first]
    assert len(second) == 1
    assert world.service.sandboxes[second[0]]["instructions"] == ["echo later > later.txt"]


def test_c602_the_session_runs_for_fig_session_hours(run_fig, world):
    """C-602: the board is asked for a session with FIG_SESSION_HOURS as its hours."""
    world.connect("claude", "tok-c")

    proc = launch(run_fig, world, FIG_SESSION_HOURS=5)

    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    s = world.session(1)
    assert at(s["ends_at"]) - at(s["started_at"]) == timedelta(hours=5)
    assert s["sandbox"] == only_sandbox(world)


def test_e606_a_finished_session_is_ended(run_fig, world):
    """E-606: `ended claude-1: exit 0`, session 1 has exit_code 0, ended_at and a tail ending with done."""
    world.connect("claude", "tok-c")
    proc = launch(run_fig, world)
    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = only_sandbox(world)
    wait_for_agent_exit(world, sandbox_id)
    assert world.service.sandboxes[sandbox_id]["destroyed"] is False

    proc = launch(run_fig, world)

    assert proc.returncode == 0, proc.stderr
    assert "ended claude-1: exit 0" in lines(proc)
    s = world.session(1)
    assert s["exit_code"] == 0
    assert s["ended_at"] is not None
    assert s["tail"] is not None and s["tail"].rstrip().endswith("done")
    assert world.service.sandboxes[sandbox_id]["destroyed"] is True


def test_c602_a_running_command_is_left_running(run_fig, world):
    """C-602: while the command runs and the session's time is not up, a round leaves it alone."""
    world.connect("claude", "tok-c")
    world.stand_ins.set(keep_running=True)
    launch(run_fig, world)
    sandbox_id = only_sandbox(world)
    assert wait_until(lambda: world.stand_ins.runs() != [])

    proc = launch(run_fig, world)

    assert proc.returncode == 0, proc.stderr
    assert not any(ln.startswith("ended ") for ln in lines(proc))
    assert world.session(1)["ended_at"] is None
    assert world.service.sandboxes[sandbox_id]["destroyed"] is False
    assert not world.service.agent(sandbox_id).done.is_set()


def test_e607_a_session_whose_time_is_up_is_stopped(run_fig, world):
    """E-607: past ends_at the stand-in is stopped, `ended claude-1: exit <code>`, ended_at set, sandbox destroyed."""
    world.connect("claude", "tok-c")
    world.stand_ins.set(keep_running=True)
    proc = launch(run_fig, world)
    assert lines(proc) == ["started claude-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = only_sandbox(world)
    assert wait_until(lambda: world.stand_ins.runs() != [])
    agent = world.service.agent(sandbox_id)
    assert agent is not None and not agent.done.is_set()

    world.clock.advance(hours=3, minutes=1)
    proc = launch(run_fig, world)

    assert proc.returncode == 0, proc.stderr
    assert any(re.fullmatch(r"ended claude-1: exit \d+", ln) for ln in lines(proc)), proc.stdout
    assert wait_until(lambda: agent.done.is_set(), 15), "the stand-in's command was not stopped"
    assert world.session(1)["ended_at"] is not None
    assert world.service.sandboxes[sandbox_id]["destroyed"] is True


def test_e608_a_refreshed_codex_login_is_kept(run_fig, world):
    """E-608: the codex stand-in finds the connection in ~/.codex/auth.json; the file it leaves is saved."""
    world.connect("codex", '{"tokens": 1}')
    world.connect("github", "gh-e608")
    world.stand_ins.set(write_auth='{"tokens": 2}')

    proc = launch(run_fig, world)
    assert lines(proc) == ["started codex-1 for cafe"], proc.stdout + proc.stderr
    sandbox_id = only_sandbox(world)
    wait_for_agent_exit(world, sandbox_id)
    run = world.stand_ins.runs()[0]
    assert run["name"] == "codex"
    assert json.loads(run["auth"]) == {"tokens": 1}
    assert run["auth_mode"] & 0o077 == 0, oct(run["auth_mode"])
    assert run["args"] == ["exec", "--dangerously-bypass-approvals-and-sandbox", PROMPT]
    assert "CLAUDE_CODE_OAUTH_TOKEN" not in run["env"]

    proc = launch(run_fig, world)

    assert "ended codex-1: exit 0" in lines(proc), proc.stdout + proc.stderr
    assert json.loads(world.connection("codex")["value"]) == {"tokens": 2}
    assert world.session(1)["ended_at"] is not None


def test_c602_an_unchanged_codex_login_is_not_saved_again(run_fig, world):
    """C-602: auth.json that does not differ from the connection is not saved again."""
    world.connect("codex", '{"tokens": 1}')
    before = world.connection("codex")["updated_at"]
    launch(run_fig, world)
    wait_for_agent_exit(world, only_sandbox(world))
    world.clock.advance(minutes=5)

    proc = launch(run_fig, world)

    assert "ended codex-1: exit 0" in lines(proc), proc.stdout + proc.stderr
    codex = world.connection("codex")
    assert json.loads(codex["value"]) == {"tokens": 1}
    assert codex["updated_at"] == before


def test_c602_an_auth_file_that_is_not_a_json_object_is_not_saved(run_fig, world):
    """C-602: auth.json that is not a JSON object is not saved as the connection."""
    world.connect("codex", '{"tokens": 1}')
    world.stand_ins.set(write_auth="not json")
    launch(run_fig, world)
    wait_for_agent_exit(world, only_sandbox(world))

    proc = launch(run_fig, world)

    assert "ended codex-1: exit 0" in lines(proc), proc.stdout + proc.stderr
    assert json.loads(world.connection("codex")["value"]) == {"tokens": 1}


def test_e609_a_sandbox_that_cannot_be_made(run_fig, world):
    """E-609: a FAILED sandbox ends session 1 at once; a repo that cannot be cloned ends session 2 without a sandbox."""
    world.connect("claude", "tok-c")
    world.shop.write("fig.toml", TOML + 'setup = ["exit 7"]\n')
    world.head = world.shop.commit("setup fails")

    launch(run_fig, world)

    s = world.session(1)
    assert s["ended_at"] is not None
    assert s["exit_code"] is None
    assert s["tail"].startswith("sandbox could not be made:"), s["tail"]
    sandbox_id = only_sandbox(world)
    assert world.service.sandboxes[sandbox_id]["destroyed"] is True
    assert world.stand_ins.runs() == []

    world.patch_cafe({"repo": "file:///nowhere/cafe"})
    launch(run_fig, world, world.workdir())

    s = world.session(2)
    assert s["ended_at"] is not None
    assert s["exit_code"] is None
    assert s["tail"]
    assert len(world.service.sandboxes) == 1


def test_c602_a_session_that_never_started(run_fig, world):
    """C-602: a session without a sandbox that is no longer running is ended with `the session never started`."""
    world.connect("claude", "tok-c")
    r = world.live.post(LAUNCHER, "/api/sessions", {"project": "cafe", "vendor": "anthropic", "hours": 1})
    assert r.status_code == 201, r.text
    world.clock.advance(hours=1, minutes=1)
    world.patch_cafe({"launch": False})

    proc = launch(run_fig, world)

    assert proc.returncode == 0, proc.stderr
    s = world.session(1)
    assert s["ended_at"] is not None
    assert s["tail"] == "the session never started"
    assert world.service.sandboxes == {}


def test_e612_secrets_are_taken_out_of_the_tail(run_fig, world):
    """E-612: the tail holds [hidden] in place of the connections and the session token."""
    world.connect("claude", "tok-e612")
    world.connect("github", "gh-e612")
    world.stand_ins.set(print_env=True)

    launch(run_fig, world)
    sandbox_id = only_sandbox(world)
    wait_for_agent_exit(world, sandbox_id)
    session_token = world.stand_ins.runs()[0]["env"]["FIG_TOKEN"]
    assert "tok-e612" in world.service.agent(sandbox_id).output("stdout")
    launch(run_fig, world)

    tail = world.session(1)["tail"]
    assert tail is not None
    assert "[hidden]" in tail
    for secret in ("tok-e612", "gh-e612", session_token):
        assert secret not in tail
