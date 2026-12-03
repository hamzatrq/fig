"""Tests for C-405, the judge outlasts the board (examples E-435 .. E-438)."""

from __future__ import annotations

import http.server
import json
import socket
import threading
import time

import httpx

PASSING_C1 = "# E-1 E-2\n\n\ndef test_c1():\n    assert True\n"
PASSING_C2 = "# E-3\n\n\ndef test_c2():\n    assert True\n"
TOML = '[judge]\ntest_dir = "tests/spec"\n'


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_for_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            httpx.get(url, timeout=2)
            return
        except Exception as exc:
            last = exc
            time.sleep(0.1)
    raise AssertionError(f"nothing answered at {url}: {last}")


def shop_repo(git_repo, files: dict[str, str] | None = None):
    repo = git_repo("shop")
    repo.write("fig.toml", TOML)
    for path, text in (files or {}).items():
        repo.write(path, text)
    return repo


class PipeCapture:
    """Reads a Popen process's stdout and stderr asynchronously without blocking."""

    def __init__(self, proc):
        self.proc = proc
        self._lock = threading.Lock()
        self._out: list[str] = []
        self._err: list[str] = []
        self._t_out = threading.Thread(target=self._drain, args=(proc.stdout, self._out), daemon=True)
        self._t_err = threading.Thread(target=self._drain, args=(proc.stderr, self._err), daemon=True)
        self._t_out.start()
        self._t_err.start()

    def _drain(self, stream, target: list[str]) -> None:
        if stream is None:
            return
        for line in stream:
            with self._lock:
                target.append(line)

    def stdout_lines(self) -> list[str]:
        with self._lock:
            return [ln.strip() for ln in self._out]

    def stderr_text(self) -> str:
        with self._lock:
            return "".join(self._err)

    def wait_for(self, predicate, timeout: float = 30.0) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if predicate():
                return True
            time.sleep(0.1)
        return predicate()


class BoardProxy:
    """Controllable HTTP proxy in front of a real board (or returning faults)."""

    def __init__(self, upstream_url: str | None = None, handler_fn=None):
        self.upstream_url = upstream_url
        self.handler_fn = handler_fn
        proxy = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def _handle(self, method: str) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length) if length > 0 else b""
                if proxy.handler_fn is not None:
                    override = proxy.handler_fn(method, self.path, self.headers, body)
                    if override is not None:
                        status, content_type, resp_body = override
                        self.send_response(status)
                        self.send_header("Content-Type", content_type)
                        self.send_header("Content-Length", str(len(resp_body)))
                        self.end_headers()
                        self.wfile.write(resp_body)
                        return

                assert proxy.upstream_url is not None
                fwd_headers = {}
                for name in ("Authorization", "Content-Type"):
                    val = self.headers.get(name)
                    if val is not None:
                        fwd_headers[name] = val
                resp = httpx.request(
                    method,
                    proxy.upstream_url + self.path,
                    headers=fwd_headers,
                    content=body if method != "GET" else None,
                    timeout=15,
                )
                self.send_response(resp.status_code)
                ctype = resp.headers.get("Content-Type", "application/json")
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(resp.content)))
                self.end_headers()
                self.wfile.write(resp.content)

            def do_GET(self):
                self._handle("GET")

            def do_POST(self):
                self._handle("POST")

        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


def test_e435_judge_waits_for_a_board_that_is_away(start_fig, git_repo, tmp_path, tokens, sample_files):
    """E-435: a long-lived judge retries until the board starts, then judges the submission and stays running."""
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = repo.commit()

    port = _free_port()
    board_url = f"http://127.0.0.1:{port}"
    judge = start_fig(
        "judge", "--repo", repo.path, "--interval", "1",
        env={"FIG_BOARD_URL": board_url, "FIG_TOKEN": tokens["runner"]},
    )
    cap = PipeCapture(judge)

    # Wait 3 seconds while nothing answers at board_url.
    time.sleep(3)
    assert judge.poll() is None, cap.stderr_text()
    assert cap.wait_for(lambda: "board unreachable, retrying" in cap.stderr_text(), timeout=5.0), cap.stderr_text()

    # Now start a real board at that exact address, publish the shop spec, and hand in C-1.test.
    board_env = {
        "FIG_DB": str(tmp_path / "e435.db"),
        "FIG_OWNER_TOKEN": tokens["owner"],
        "FIG_AUTHOR_TOKEN": tokens["author"],
        "FIG_WORKER_TOKEN": tokens["worker"],
        "FIG_RUNNER_TOKEN": tokens["runner"],
    }
    start_fig("board", "serve", "--port", port, env=board_env)
    _wait_for_http(board_url + "/healthz")

    author_hdr = {"Authorization": f"Bearer {tokens['author']}"}
    worker_hdr = {"Authorization": f"Bearer {tokens['worker']}"}
    owner_hdr = {"Authorization": f"Bearer {tokens['owner']}"}

    r = httpx.post(board_url + "/api/spec", headers=author_hdr, json={"revision": "r1", "files": sample_files}, timeout=10)
    assert r.status_code == 200, r.text
    r = httpx.post(board_url + "/api/claims", headers=worker_hdr, json={"worker": "ann", "vendor": "anthropic", "target": "C-1.test"}, timeout=10)
    assert r.status_code == 200, r.text
    r = httpx.post(board_url + "/api/submissions", headers=worker_hdr, json={"worker": "ann", "target": "C-1.test", "commit": commit}, timeout=10)
    assert r.status_code == 200, r.text

    assert cap.wait_for(lambda: "C-1.test PASS" in cap.stdout_lines(), timeout=30.0), (
        f"stdout={cap.stdout_lines()!r}, stderr={cap.stderr_text()!r}"
    )
    assert judge.poll() is None
    assert "board unreachable, retrying" in cap.stderr_text()

    targets = httpx.get(board_url + "/api/targets", headers=owner_hdr, timeout=10).json()["targets"]
    c1 = [t for t in targets if t["id"] == "C-1.test"][0]
    assert c1["state"] == "verified"


def test_e436_with_once_unreachable_board_is_an_error(run_fig, git_repo, tokens):
    """E-436: with --once, an unreachable board (connection refused or 5xx) exits 2 with error: UNREACHABLE:."""
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    repo.commit()

    # Address where nothing answers.
    dead_url = f"http://127.0.0.1:{_free_port()}"
    proc = run_fig(
        "judge", "--repo", repo.path, "--once",
        env={"FIG_BOARD_URL": dead_url, "FIG_TOKEN": tokens["runner"]},
    )
    assert proc.returncode == 2
    assert any(ln.startswith("error: UNREACHABLE:") for ln in proc.stderr.splitlines()), proc.stderr

    # Address answering 502 also counts as not reached -> exits 2 with --once.
    proxy = BoardProxy(handler_fn=lambda *_: (502, "text/plain", b"Bad Gateway"))
    try:
        proc502 = run_fig(
            "judge", "--repo", repo.path, "--once",
            env={"FIG_BOARD_URL": proxy.url, "FIG_TOKEN": tokens["runner"]},
        )
        assert proc502.returncode == 2
        assert any(ln.startswith("error: UNREACHABLE:") for ln in proc502.stderr.splitlines()), proc502.stderr
    finally:
        proxy.close()


def test_e437_server_error_is_board_being_away_not_refusal(start_fig, live_board, git_repo):
    """E-437: HTTP 502 for 3 seconds is retried (not treated as a refusal), then the submission passes."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = repo.commit()

    return_502 = True

    def intercept(method, path, headers, body):
        if return_502:
            return (502, "text/plain", b"Bad Gateway")
        return None

    proxy = BoardProxy(upstream_url=live.url, handler_fn=intercept)
    try:
        judge = start_fig(
            "judge", "--repo", repo.path, "--interval", "1",
            env={"FIG_BOARD_URL": proxy.url, "FIG_TOKEN": live.tokens["runner"]},
        )
        cap = PipeCapture(judge)

        time.sleep(3)
        assert judge.poll() is None, cap.stderr_text()
        assert cap.wait_for(lambda: "board unreachable, retrying" in cap.stderr_text(), timeout=5.0), cap.stderr_text()

        # Stop returning 502 and hand in C-1.test.
        return_502 = False
        live.hand_in("ann", "C-1.test", commit)

        assert cap.wait_for(lambda: "C-1.test PASS" in cap.stdout_lines(), timeout=30.0), (
            f"stdout={cap.stdout_lines()!r}, stderr={cap.stderr_text()!r}"
        )
        assert judge.poll() is None
        assert "board unreachable, retrying" in cap.stderr_text()
        assert live.target("C-1.test")["state"] == "verified"
    finally:
        proxy.close()


def test_e438_verdict_board_no_longer_wants(run_fig, live_board, git_repo, sample_files):
    """E-438: a 409 on recording a verdict prints nothing for that target and exits 0 with --once."""
    live = live_board()
    assert live.publish(revision="r1").status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    edited = dict(sample_files)
    path = "modules/orders/contracts.md"
    assert "fixes its fee" in edited[path]
    edited[path] = edited[path].replace("fixes its fee", "sets its fee", 1)

    voided = False
    verdict_statuses: list[int] = []

    def intercept(method, req_path, headers, body):
        nonlocal voided
        if method == "GET" and req_path.startswith("/api/judge/queue"):
            # Forward queue read first, then republish the edited spec so the submission becomes void.
            resp = httpx.get(live.url + req_path, headers={"Authorization": headers.get("Authorization", "")}, timeout=10)
            if not voided:
                voided = True
                pub = live.publish(files=edited, revision="r2")
                assert pub.status_code == 200, pub.text
            return (resp.status_code, resp.headers.get("Content-Type", "application/json"), resp.content)
        if method == "POST" and req_path == "/api/verdicts":
            resp = httpx.post(
                live.url + req_path,
                headers={"Authorization": headers.get("Authorization", ""), "Content-Type": headers.get("Content-Type", "application/json")},
                content=body,
                timeout=10,
            )
            verdict_statuses.append(resp.status_code)
            return (resp.status_code, resp.headers.get("Content-Type", "application/json"), resp.content)
        return None

    proxy = BoardProxy(upstream_url=live.url, handler_fn=intercept)
    try:
        proc = run_fig(
            "judge", "--repo", repo.path, "--once",
            env={"FIG_BOARD_URL": proxy.url, "FIG_TOKEN": live.tokens["runner"]},
        )
        assert proc.returncode == 0, proc.stderr
        assert verdict_statuses == [409]
        assert proc.stdout.strip() == ""
    finally:
        proxy.close()


def test_c405_409_and_404_skip_entry_and_continue_to_next(run_fig, live_board, git_repo, sample_files):
    """C-405: 409 or 404 on a verdict prints nothing for that entry and continues to the next entry."""
    # Case 1: 409 on C-1.test (voided by spec edit) -> continues to C-2.test.
    live1 = live_board()
    assert live1.publish(revision="r1").status_code == 200
    repo = shop_repo(
        git_repo,
        {
            "tests/spec/test_c_1.py": PASSING_C1,
            "tests/spec/test_c_2.py": PASSING_C2,
        },
    )
    commit = repo.commit()
    live1.hand_in("ann", "C-1.test", commit)

    edited = dict(sample_files)
    path = "modules/orders/contracts.md"
    edited[path] = edited[path].replace("fixes its fee", "sets its fee", 1)

    voided = False

    def intercept_409(method, req_path, headers, body):
        # In the shop spec C-2 and S-1 use C-1, so the edit of C-1 voids every
        # submission waiting when it is published. The second entry is therefore
        # C-2.test handed in after the republish; the judge's one queue read
        # returns the voided C-1.test entry followed by the live C-2.test entry.
        nonlocal voided
        if method == "GET" and req_path.startswith("/api/judge/queue"):
            auth = {"Authorization": headers.get("Authorization", "")}
            resp = httpx.get(live1.url + req_path, headers=auth, timeout=10)
            if voided:
                return (resp.status_code, resp.headers.get("Content-Type", "application/json"), resp.content)
            voided = True
            before = resp.json()["queue"]
            assert [e["target"] for e in before] == ["C-1.test"]
            assert live1.publish(files=edited, revision="r2").status_code == 200
            live1.hand_in("oz", "C-2.test", commit)
            after = httpx.get(live1.url + req_path, headers=auth, timeout=10).json()["queue"]
            assert [e["target"] for e in after] == ["C-2.test"]
            return (200, "application/json", json.dumps({"queue": before + after}).encode())
        return None

    proxy1 = BoardProxy(upstream_url=live1.url, handler_fn=intercept_409)
    try:
        proc1 = run_fig(
            "judge", "--repo", repo.path, "--once",
            env={"FIG_BOARD_URL": proxy1.url, "FIG_TOKEN": live1.tokens["runner"]},
        )
        assert proc1.returncode == 0, proc1.stderr
        out_lines = [ln.strip() for ln in proc1.stdout.splitlines() if ln.strip()]
        assert out_lines == ["C-2.test PASS"]
        assert live1.target("C-2.test")["state"] == "verified"
    finally:
        proxy1.close()

    # Case 2: 404 UNKNOWN_SUBMISSION on first verdict -> prints nothing for C-1.test, continues to C-2.test.
    live2 = live_board()
    assert live2.publish(revision="r1").status_code == 200
    live2.hand_in("ann", "C-1.test", commit)
    live2.hand_in("oz", "C-2.test", commit)

    returned_404 = False

    def intercept_404(method, req_path, headers, body):
        nonlocal returned_404
        if method == "POST" and req_path == "/api/verdicts" and not returned_404:
            returned_404 = True
            return (404, "application/json", b'{"error":"UNKNOWN_SUBMISSION","message":"No such submission."}')
        return None

    proxy2 = BoardProxy(upstream_url=live2.url, handler_fn=intercept_404)
    try:
        proc2 = run_fig(
            "judge", "--repo", repo.path, "--once",
            env={"FIG_BOARD_URL": proxy2.url, "FIG_TOKEN": live2.tokens["runner"]},
        )
        assert proc2.returncode == 0, proc2.stderr
        out_lines = [ln.strip() for ln in proc2.stdout.splitlines() if ln.strip()]
        assert out_lines == ["C-2.test PASS"]
        assert live2.target("C-2.test")["state"] == "verified"
    finally:
        proxy2.close()


def test_c405_verdict_not_printed_when_unreachable_and_retried(start_fig, live_board, git_repo):
    """C-405: a verdict is printed only after recording; if recording fails with 5xx it stays queued and is retried."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    commit = repo.commit()
    live.hand_in("ann", "C-1.test", commit)

    fail_verdicts = True
    verdict_rejected = threading.Event()

    def intercept(method, req_path, headers, body):
        if method == "POST" and req_path == "/api/verdicts" and fail_verdicts:
            verdict_rejected.set()
            return (503, "text/plain", b"Service Unavailable")
        return None

    proxy = BoardProxy(upstream_url=live.url, handler_fn=intercept)
    try:
        judge = start_fig(
            "judge", "--repo", repo.path, "--interval", "1",
            env={"FIG_BOARD_URL": proxy.url, "FIG_TOKEN": live.tokens["runner"]},
        )
        cap = PipeCapture(judge)

        assert verdict_rejected.wait(timeout=20.0), cap.stderr_text()
        assert cap.wait_for(lambda: "board unreachable, retrying" in cap.stderr_text(), timeout=10.0), cap.stderr_text()
        assert "C-1.test PASS" not in cap.stdout_lines()
        assert live.target("C-1.test")["state"] == "submitted"
        assert judge.poll() is None

        # Now let verdicts through; the judge re-reads the queue and records the verdict.
        fail_verdicts = False
        assert cap.wait_for(lambda: "C-1.test PASS" in cap.stdout_lines(), timeout=30.0), (
            f"stdout={cap.stdout_lines()!r}, stderr={cap.stderr_text()!r}"
        )
        assert live.target("C-1.test")["state"] == "verified"
        assert judge.poll() is None
    finally:
        proxy.close()


def test_c405_other_refusal_stops_long_lived_judge(start_fig, live_board, git_repo):
    """C-405: a refusal other than 404/409 (such as 403 FORBIDDEN) stops even a long-lived judge with exit 1."""
    live = live_board()
    assert live.publish().status_code == 200
    repo = shop_repo(git_repo, {"tests/spec/test_c_1.py": PASSING_C1})
    repo.commit()

    judge = start_fig(
        "judge", "--repo", repo.path, "--interval", "1",
        env=live.env("worker"),
    )
    out, err = judge.communicate(timeout=15)
    assert judge.returncode == 1, (out, err)
    assert "error: FORBIDDEN:" in err
