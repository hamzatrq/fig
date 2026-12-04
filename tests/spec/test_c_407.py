"""C-407: checks run in a sandbox (E-443 .. E-449).

"The fake sandbox service" below stands in for Railway's API on the test machine
(EN-402, EN-403). For each sandbox it runs the template commands, then every
command, with a shell on the test machine, and it keeps a record of every request
and of every byte put on a command's standard input. `FIG_RAILWAY_API` points at
it, `RAILWAY_TOKEN` and `RAILWAY_ENVIRONMENT_ID` are set, and `FIG_SANDBOX_DIR`
names an empty directory of the test. "The judge runs in sandboxes" means
`fig judge --repo <the shop repository> --sandbox --once` with the runner token.

Log records follow Railway's HTTP API: `{"type": "stdout", "seq": N, "data": ...}`,
`{"type": "stderr", ...}`, and a last `{"type": "exit", "exitCode": N}`.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

ENV_ID = "env-e407"
RAILWAY_TOKEN = "rw-token-e407"
TOML = '[judge]\ntest_dir = "tests/spec"\n'
C1_TEST = (
    "# E-1 E-2\n"
    "import pathlib\n\n\n"
    "def test_fee():\n"
    '    assert pathlib.Path("shop/fee.py").read_text().strip() == "FEE = 5", "fee-is-wrong-e444"\n'
)
TEST_CMD = "python -m pytest -q tests/spec/test_c_1.py"


# --------------------------------------------------------------------------
# The fake sandbox service
# --------------------------------------------------------------------------

class Command:
    def __init__(self, proc: subprocess.Popen, timeout: float | None):
        self.proc = proc
        self.records: list[dict] = []
        self.lock = threading.Lock()
        self.exit_code: int | None = None
        self.timed_out = False
        self.readers = [
            threading.Thread(target=self._read, args=(proc.stdout, "stdout"), daemon=True),
            threading.Thread(target=self._read, args=(proc.stderr, "stderr"), daemon=True),
        ]
        for t in self.readers:
            t.start()
        self.done = threading.Event()
        threading.Thread(target=self._wait, args=(timeout,), daemon=True).start()

    def _read(self, stream, kind):
        for chunk in iter(lambda: stream.readline(), b""):
            with self.lock:
                self.records.append({"type": kind, "seq": len(self.records) + 1,
                                     "data": chunk.decode("utf-8", "replace")})

    def _wait(self, timeout):
        try:
            self.proc.wait(timeout=timeout or None)
        except subprocess.TimeoutExpired:
            self.timed_out = True
            self.proc.terminate()
            self.proc.wait()
        for t in self.readers:
            t.join(timeout=10)
        self.exit_code = self.proc.returncode
        self.done.set()

    def output(self, kind):
        with self.lock:
            return "".join(r["data"] for r in self.records if r["type"] == kind)


class FakeSandboxService:
    """A stand-in for Railway's sandbox API that runs everything locally."""

    def __init__(self, root: Path, workdir: Path | None = None, token: str = RAILWAY_TOKEN, env_id: str = ENV_ID):
        self.root = root
        self.workdir = workdir  # FIG_SANDBOX_DIR: emptied for each new sandbox, as on a fresh machine
        self.token = token
        self.env_id = env_id
        self.lock = threading.Lock()
        self.sandboxes: dict[str, dict] = {}
        self.commands: list[dict] = []     # every exec request: command, cwd, env, git_in_cwd, files_in_cwd
        self.stdin: list[bytes] = []       # every byte put on a standard input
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
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        for cmd in self.running.values():
            if cmd.proc.poll() is None:
                cmd.proc.kill()

    # ---- what a sandbox's shell sees ----------------------------------------

    def _env(self, sandbox: dict, extra: dict | None = None) -> dict:
        env = {
            "PATH": os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(sandbox["home"]),
            "LANG": "C.UTF-8",
        }
        env.update(sandbox["variables"])
        env.update(extra or {})
        return env

    # ---- requests -------------------------------------------------------------

    def handle(self, h, method):
        parsed = urlparse(h.path)
        path = parsed.path
        query = parse_qs(parsed.query)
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
            auth = h.headers.get("Authorization", "")
            sid = auth.removeprefix("Bearer shell-")
            sandbox = self.sandboxes.get(sid)
            if sandbox is None or sandbox["status"] != "RUNNING":
                return h._json(403, {"error": "no such sandbox"})
            return self.exec(h, method, path, query, body, sid, sandbox)

        h._json(404, {"error": "not found"})

    def graphql(self, req: dict) -> dict:
        q = req.get("query") or ""
        variables = req.get("variables") or {}
        if "sandboxCreate" in q:
            given = variables.get("input") or next(
                (v for v in variables.values() if isinstance(v, dict) and "environmentId" in v), {})
            if given.get("environmentId") != self.env_id:
                return {"errors": [{"message": "unknown environment"}]}
            with self.lock:
                sid = f"sandbox-{len(self.sandboxes) + 1:04d}-e407"
                home = self.root / sid / "home"
                home.mkdir(parents=True)
                sandbox = {"id": sid, "status": "INITIALIZING", "home": home, "destroyed": False,
                           "instructions": list((given.get("template") or {}).get("instructions") or []),
                           "variables": dict(given.get("variables") or {}),
                           "idle": given.get("idleTimeoutMinutes"), "input": given}
                self.sandboxes[sid] = sandbox
                if self.workdir is not None and self.workdir.exists():
                    shutil.rmtree(self.workdir)
                    self.workdir.mkdir()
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
            return {"data": {"sandboxDestroy": True}}
        if "sandbox" in q:
            sandbox = self._named_sandbox(q, variables)
            if sandbox is None:
                return {"errors": [{"message": "unknown sandbox"}]}
            return {"data": {"sandbox": {"id": sandbox["id"], "status": sandbox["status"]}}}
        return {"errors": [{"message": "unknown operation"}]}

    def _named_sandbox(self, query: str, variables: dict):
        """The sandbox a request names, by its variables or written into the query."""
        texts = [query] + [json.dumps(v) for v in variables.values()]
        for sid, sandbox in self.sandboxes.items():
            if any(sid in t for t in texts):
                return sandbox
        return None

    def exec(self, h, method, path, query, body, sid, sandbox):
        parts = path.split("/")  # ["", "http", "exec", name?, action?]
        if method == "POST" and path == "/http/exec":
            req = json.loads(body or b"{}")
            name, cwd = req.get("sessionName"), req.get("cwd")
            if not name or (sid, name) in self.running:
                return h._json(400, {"error": "bad or repeated sessionName"})
            if cwd and not Path(cwd).is_dir():
                return h._json(400, {"error": "cwd does not exist"})
            run_in = Path(cwd) if cwd else sandbox["home"]
            with self.lock:
                self.commands.append({
                    "sandbox": sid, "command": req.get("command", ""), "cwd": cwd,
                    "env": dict(req.get("env") or {}), "timeoutSec": req.get("timeoutSec"),
                    "git_in_cwd": (run_in / ".git").exists(),
                    "files_in_cwd": sorted(p.relative_to(run_in).as_posix()
                                           for p in run_in.rglob("*") if p.is_file()),
                })
            proc = subprocess.Popen(["bash", "-c", req.get("command", "")], cwd=run_in,
                                    env=self._env(sandbox, req.get("env")),
                                    stdin=subprocess.PIPE if req.get("stdin") else subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            cmd = Command(proc, req.get("timeoutSec"))
            self.running[(sid, name)] = cmd
            if req.get("wait") and not req.get("stdin"):
                if cmd.done.wait(timeout=60):
                    return h._json(200, {"sessionName": name, "exitCode": cmd.exit_code,
                                         "stdout": cmd.output("stdout"), "stderr": cmd.output("stderr"),
                                         "truncated": False, "timedOut": cmd.timed_out})
            return h._json(202, {"sessionName": name, "running": True})

        name = parts[3] if len(parts) > 3 else ""
        cmd = self.running.get((sid, name))
        if cmd is None:
            return h._json(404, {"error": "no such command"})
        action = parts[4] if len(parts) > 4 else ""
        if method == "POST" and action == "stdin":
            if cmd.proc.stdin is None:
                return h._json(400, {"error": "command was not started with stdin"})
            with self.lock:
                self.stdin.append(body)
            cmd.proc.stdin.write(body)
            cmd.proc.stdin.flush()
            if query.get("close", ["false"])[0] == "true":
                cmd.proc.stdin.close()
            h.send_response(204)
            h.end_headers()
            return
        if method == "POST" and action == "kill":
            cmd.proc.terminate()
            return h._json(200, {"sessionName": name})
        if method == "GET" and action == "logs":
            if query.get("follow", ["false"])[0] == "true":
                cmd.done.wait(timeout=600)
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
                cmd.done.wait(timeout=60)
            if cmd.done.is_set():
                return h._json(200, {"sessionName": name, "running": False, "exitCode": cmd.exit_code,
                                     "exitedAt": "2026-12-03T10:00:00Z"})
            return h._json(200, {"sessionName": name, "running": True})
        return h._json(404, {"error": "not found"})

    # ---- what the tests look at ----------------------------------------------

    def received_texts(self) -> list[str]:
        """Every template command, variable, command, command variable and stdin byte received."""
        texts = []
        for s in self.sandboxes.values():
            texts += s["instructions"]
            texts += [f"{k}={v}" for k, v in s["variables"].items()]
            texts.append(json.dumps(s["input"]))
        for c in self.commands:
            texts.append(c["command"])
            texts += [f"{k}={v}" for k, v in c["env"].items()]
        texts += [b.decode("latin-1") for b in self.stdin]
        return texts


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def sandbox_env(live, service, sandbox_dir, **extra) -> dict:
    env = live.env("runner",
                   FIG_RAILWAY_API=service.url if service else extra.pop("api"),
                   RAILWAY_TOKEN=RAILWAY_TOKEN,
                   RAILWAY_ENVIRONMENT_ID=ENV_ID,
                   FIG_SANDBOX_DIR=str(sandbox_dir))
    env.update(extra)
    return env


def judge_in_sandboxes(run_fig, repo, env):
    return run_fig("judge", "--repo", repo.path, "--sandbox", "--once", env=env, timeout=300)


def lines(proc):
    return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]


def setup(tmp_path, live_board, git_repo):
    live = live_board()
    assert live.publish().status_code == 200
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    repo.write("tests/spec/test_c_1.py", C1_TEST)
    tests_commit = repo.commit("tests for C-1")
    sandbox_dir = tmp_path / "sandbox-work"
    sandbox_dir.mkdir()
    service = FakeSandboxService(tmp_path / "fake-railway", sandbox_dir)
    return live, repo, tests_commit, service, sandbox_dir


def ann_verified_c1_test(live, repo, tests_commit):
    """`ann` verified C-1.test: the runner records a pass locking the test file as git sees it."""
    sub = live.hand_in("ann", "C-1.test", tests_commit)
    r = live.verdict(sub, "pass", locks={"tests/spec/test_c_1.py": repo.blob(tests_commit, "tests/spec/test_c_1.py")})
    assert r.status_code == 200, r.text


def queue_ids(live):
    return [e["submission"] for e in live.get("runner", "/api/judge/queue").json()["queue"]]


def dead_address() -> str:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{s.getsockname()[1]}"


@pytest.fixture(autouse=True)
def _no_railway_variables_from_outside(monkeypatch):
    """Only the variables each test sets reach the judge."""
    for name in ("RAILWAY_TOKEN", "RAILWAY_ENVIRONMENT_ID"):
        monkeypatch.delenv(name, raising=False)


# --------------------------------------------------------------------------
# Examples
# --------------------------------------------------------------------------

def test_e443_a_build_checked_in_a_sandbox(run_fig, live_board, git_repo, tmp_path):
    """E-443: one sandbox made from `setup`, test_cmd run in FIG_SANDBOX_DIR, sandbox destroyed."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        ann_verified_c1_test(live, repo, tests_commit)
        repo.write("fig.toml", TOML + 'setup = ["echo prepared > setup.txt"]\n')
        repo.write("shop/fee.py", "FEE = 5\n")
        build = repo.commit("build C-1")
        live.hand_in("oz", "C-1.build", build)

        proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, service, sandbox_dir))

        assert lines(proc) == ["C-1.build PASS"], proc.stdout + proc.stderr
        assert len(service.sandboxes) == 1
        sandbox = next(iter(service.sandboxes.values()))
        assert sandbox["instructions"] == ["echo prepared > setup.txt"]
        assert (sandbox["home"] / "setup.txt").read_text().strip() == "prepared"
        assert sandbox["variables"] == {}
        assert sandbox["destroyed"] is True
        ran = [c for c in service.commands if TEST_CMD in c["command"]]
        assert ran, [c["command"] for c in service.commands]
        assert all(c["cwd"] == str(sandbox_dir) for c in ran)
        assert "tests/spec/test_c_1.py" in ran[0]["files_in_cwd"]
        assert "shop/fee.py" in ran[0]["files_in_cwd"]
        assert live.target("C-1.build")["state"] == "verified"
    finally:
        service.close()


def test_e444_failing_tests_in_a_sandbox(run_fig, live_board, git_repo, tmp_path):
    """E-444: TESTS_FAILED with the command and the end of its output in the report; sandbox destroyed."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        ann_verified_c1_test(live, repo, tests_commit)
        repo.write("shop/fee.py", "FEE = 6\n")
        build = repo.commit("wrong fee")
        live.hand_in("oz", "C-1.build", build)

        proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, service, sandbox_dir))

        assert lines(proc) == ["C-1.build FAIL TESTS_FAILED"], proc.stdout + proc.stderr
        report = live.target("C-1.build")["last_report"]
        assert report.splitlines()[0].strip() == "TESTS_FAILED"
        assert TEST_CMD in report
        assert "fee-is-wrong-e444" in report
        assert service.sandboxes and all(s["destroyed"] for s in service.sandboxes.values())
    finally:
        service.close()


def test_e445_setup_that_fails(run_fig, live_board, git_repo, tmp_path):
    """E-445: a sandbox that fails to be made is SETUP_FAILED, and it is destroyed."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        ann_verified_c1_test(live, repo, tests_commit)
        repo.write("fig.toml", TOML + 'setup = ["exit 7"]\n')
        repo.write("shop/fee.py", "FEE = 5\n")
        build = repo.commit("setup fails")
        live.hand_in("oz", "C-1.build", build)

        proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, service, sandbox_dir))

        assert lines(proc) == ["C-1.build FAIL SETUP_FAILED"], proc.stdout + proc.stderr
        assert live.target("C-1.build")["last_report"].splitlines()[0].strip() == "SETUP_FAILED"
        assert len(service.sandboxes) == 1
        assert next(iter(service.sandboxes.values()))["destroyed"] is True
    finally:
        service.close()


def test_e446_no_secret_reaches_a_sandbox(run_fig, live_board, git_repo, tmp_path):
    """E-446: no runner token, git token or Railway token in anything the sandbox service received."""
    live, repo, tests_commit, _, sandbox_dir = setup(tmp_path, live_board, git_repo)
    service = FakeSandboxService(tmp_path / "fake-railway-446", sandbox_dir, token="rw-e446-secret")
    try:
        live.hand_in("ann", "C-1.test", tests_commit)
        env = sandbox_env(live, service, sandbox_dir, FIG_GIT_TOKEN="gt-e446-secret")
        env["RAILWAY_TOKEN"] = "rw-e446-secret"

        proc = judge_in_sandboxes(run_fig, repo, env)

        assert lines(proc) == ["C-1.test PASS"], proc.stdout + proc.stderr
        assert service.commands, "the judge ran no command in the sandbox"
        secrets = (env["FIG_TOKEN"], "gt-e446-secret", "rw-e446-secret")
        received = service.received_texts()
        for secret in secrets:
            for text in received:
                assert secret not in text, (secret, text[:200])
        # Nor in anything a command in the sandbox could read from its environment or files.
        for path in (tmp_path / "fake-railway-446").rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for secret in secrets:
                    assert secret.encode() not in data, (secret, path)
        for path in sandbox_dir.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                for secret in secrets:
                    assert secret.encode() not in data, (secret, path)
    finally:
        service.close()


def test_e447_the_sandbox_service_is_away(run_fig, live_board, git_repo, tmp_path):
    """E-447: an unreachable sandbox service is reported, exits 2 with --once, and the entry stays queued."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    service.close()
    sub = live.hand_in("ann", "C-1.test", tests_commit)

    proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, None, sandbox_dir, api=dead_address()))

    assert "sandbox unavailable, retrying" in proc.stderr
    assert proc.returncode == 2
    assert queue_ids(live) == [sub]
    assert live.target("C-1.test")["state"] == "submitted"
    assert "C-1.test" not in proc.stdout


def test_c407_a_refusing_sandbox_service_is_unavailable(run_fig, live_board, git_repo, tmp_path):
    """C-407 / EN-402: a service that refuses (errors in the answer) counts as unavailable."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        sub = live.hand_in("ann", "C-1.test", tests_commit)
        env = sandbox_env(live, service, sandbox_dir)
        env["RAILWAY_TOKEN"] = "not-the-service-token"

        proc = judge_in_sandboxes(run_fig, repo, env)

        assert "sandbox unavailable, retrying" in proc.stderr
        assert proc.returncode == 2
        assert queue_ids(live) == [sub]
    finally:
        service.close()


def test_e448_sandboxes_need_their_variables(run_fig, live_board, git_repo, tmp_path):
    """E-448: without RAILWAY_ENVIRONMENT_ID, or RAILWAY_TOKEN, the judge exits 2 naming it."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        live.hand_in("ann", "C-1.test", tests_commit)
        env = sandbox_env(live, service, sandbox_dir)
        del env["RAILWAY_ENVIRONMENT_ID"]
        proc = judge_in_sandboxes(run_fig, repo, env)
        assert proc.returncode == 2
        assert "error: CONFIG: RAILWAY_ENVIRONMENT_ID is not set" in proc.stderr

        env = sandbox_env(live, service, sandbox_dir)
        del env["RAILWAY_TOKEN"]
        proc = judge_in_sandboxes(run_fig, repo, env)
        assert proc.returncode == 2
        assert "error: CONFIG: RAILWAY_TOKEN is not set" in proc.stderr
        assert service.sandboxes == {}
        assert live.target("C-1.test")["state"] == "submitted"
    finally:
        service.close()


def test_e449_a_test_target_checked_in_a_sandbox(run_fig, live_board, git_repo, tmp_path):
    """E-449: locks are the fingerprints at the commit; collect_cmd ran in the sandbox on files without .git."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        live.hand_in("ann", "C-1.test", tests_commit)

        proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, service, sandbox_dir))

        assert lines(proc) == ["C-1.test PASS"], proc.stdout + proc.stderr
        assert live.target("C-1.test")["state"] == "verified"
        # The locks are read where the board hands them out: a build's queue entry.
        live.claim("oz", "C-1.build")
        live.submit("oz", "C-1.build", tests_commit)
        entry = [e for e in live.get("runner", "/api/judge/queue").json()["queue"] if e["target"] == "C-1.build"][0]
        assert entry["locked"] == {"tests/spec/test_c_1.py": repo.blob(tests_commit, "tests/spec/test_c_1.py")}

        collect = [c for c in service.commands
                   if "python -m pytest --collect-only -q tests/spec/test_c_1.py" in c["command"]]
        assert collect, [c["command"] for c in service.commands]
        assert collect[0]["cwd"] == str(sandbox_dir)
        assert collect[0]["git_in_cwd"] is False
        assert "tests/spec/test_c_1.py" in collect[0]["files_in_cwd"]
        assert not any(f.startswith(".git/") for f in collect[0]["files_in_cwd"])
        assert all(s["destroyed"] for s in service.sandboxes.values())
    finally:
        service.close()


def test_c407_each_entry_gets_its_own_sandbox(run_fig, live_board, git_repo, tmp_path):
    """C-407: every queue entry is judged in a sandbox of its own, each destroyed afterwards."""
    live, repo, tests_commit, service, sandbox_dir = setup(tmp_path, live_board, git_repo)
    try:
        repo.write("tests/spec/test_c_2.py", "# E-3\n\n\ndef test_c2():\n    assert True\n")
        both = repo.commit("tests for C-2")
        live.hand_in("ann", "C-1.test", both)
        live.hand_in("oz", "C-2.test", both)

        proc = judge_in_sandboxes(run_fig, repo, sandbox_env(live, service, sandbox_dir))

        assert lines(proc) == ["C-1.test PASS", "C-2.test PASS"], proc.stdout + proc.stderr
        assert len(service.sandboxes) == 2
        assert all(s["destroyed"] for s in service.sandboxes.values())
        assert {c["sandbox"] for c in service.commands} == set(service.sandboxes)
    finally:
        service.close()
