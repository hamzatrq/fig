"""Shared test harness for fig.

Everything here is a seam for black-box tests. Tests reach fig only through:

- the `fig` command line (`run_fig`),
- the board's HTTP interface (`board` in-process, `live_board` on a real port),
- a browser page (`page`).

Nothing here knows how fig is implemented, apart from the app factory named in
decision D-5: `fig.board.app.create_app(db_path, tokens, config=None, clock=None)`.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SAMPLE_SPEC = ROOT / "tests" / "fixtures" / "sample_spec"

TOKENS = {
    "owner": "tok-owner",
    "author": "tok-author",
    "worker": "tok-worker",
    "runner": "tok-runner",
}

# The cast used by the examples in the spec.
VENDORS = {"ann": "anthropic", "amy": "anthropic", "oz": "openai", "gem": "google"}

GOOD_COMMIT = "0123456789abcdef0123456789abcdef01234567"


# --------------------------------------------------------------------------
# Environment and the command line
# --------------------------------------------------------------------------

# An empty home directory for every command a test runs, so a settings file in
# the real home directory (~/.fig.env) can never leak into a test.
EMPTY_HOME = tempfile.mkdtemp(prefix="fig-test-home-")


def clean_env(extra: dict | None = None) -> dict:
    """The process environment without any FIG_ variable, with fig importable.

    HOME is an empty directory unless `extra` sets it.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith("FIG_")}
    env["HOME"] = EMPTY_HOME
    env.pop("PORT", None)
    env["PYTHONPATH"] = str(SRC)
    env["PYTHONUNBUFFERED"] = "1"
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


@pytest.fixture
def run_fig(tmp_path):
    """run_fig("spec", "lint", "--json", cwd=..., env={...}) -> CompletedProcess.

    Runs `python -m fig ...`. The working directory defaults to `tmp_path`.
    `env` adds variables to a clean environment (no FIG_ variables set).
    Output is captured as text in `.stdout` and `.stderr`; `.returncode` is the
    exit code.
    """

    def run(*args, env: dict | None = None, cwd=None, timeout: float = 120):
        return subprocess.run(
            [sys.executable, "-m", "fig", *[str(a) for a in args]],
            capture_output=True,
            text=True,
            env=clean_env(env),
            cwd=str(cwd or tmp_path),
            timeout=timeout,
        )

    return run


@pytest.fixture
def start_fig(tmp_path):
    """start_fig("board", "serve", "--port", 1234, env={...}) -> Popen (text pipes).

    For commands that keep running. Every process started is killed at the end
    of the test.
    """
    procs: list[subprocess.Popen] = []

    def start(*args, env: dict | None = None, cwd=None):
        proc = subprocess.Popen(
            [sys.executable, "-m", "fig", *[str(a) for a in args]],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=clean_env(env),
            cwd=str(cwd or tmp_path),
        )
        procs.append(proc)
        return proc

    yield start
    for proc in procs:
        if proc.poll() is None:
            proc.kill()
        try:
            proc.communicate(timeout=10)
        except Exception:
            pass


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for_http(url: str, timeout: float = 20.0) -> None:
    """Block until `url` answers with any HTTP status, or fail."""
    import httpx

    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            httpx.get(url, timeout=2)
            return
        except Exception as exc:  # not up yet
            last = exc
            time.sleep(0.1)
    raise AssertionError(f"nothing answered at {url}: {last}")


# --------------------------------------------------------------------------
# Spec files
# --------------------------------------------------------------------------

def read_spec_files(directory: Path) -> dict[str, str]:
    return {
        p.relative_to(directory).as_posix(): p.read_text(encoding="utf-8")
        for p in sorted(directory.rglob("*.md"))
    }


@pytest.fixture
def sample_files() -> dict[str, str]:
    """The shop spec as {relative path: text}. A fresh copy; change it freely.

    Files: journeys.md, glossary.md and, under modules/orders/: data.md,
    lifecycles.md, rules.md, invariants.md, contracts.md, screens.md, examples.md.
    """
    return read_spec_files(SAMPLE_SPEC)


@pytest.fixture
def make_spec(tmp_path, sample_files):
    """make_spec(files=None, name="spec") -> Path of a directory holding the files.

    Without `files` it writes the shop spec. The directory is `tmp_path/name`,
    so `run_fig("spec", "lint")` (which runs in tmp_path) finds the default
    `spec` directory.
    """

    def make(files: dict[str, str] | None = None, name: str = "spec") -> Path:
        directory = tmp_path / name
        for rel, text in (sample_files if files is None else files).items():
            path = directory / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return directory

    return make


def edit(files: dict[str, str], path: str, old: str, new: str, count: int = 1) -> None:
    """Replace `old` with `new` in one file of a spec dict; fail if `old` is absent."""
    assert old in files[path], f"{old!r} not found in {path}"
    files[path] = files[path].replace(old, new, count)


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------

class FakeClock:
    """A clock the test moves by hand. Starts at 2026-12-03T10:00:00Z."""

    def __init__(self) -> None:
        self.now = datetime(2026, 12, 3, 10, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, *, seconds: float = 0, minutes: float = 0, hours: float = 0) -> None:
        self.now = self.now + timedelta(seconds=seconds, minutes=minutes, hours=hours)

    def iso(self, *, minutes: float = 0) -> str:
        """The current time plus `minutes`, in the board's time format."""
        return (self.now + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def tokens() -> dict[str, str]:
    return dict(TOKENS)


# --------------------------------------------------------------------------
# Talking to a board
# --------------------------------------------------------------------------

class Api:
    """Requests against a board, by role, plus the steps the examples keep using.

    `get`/`post` return the raw response (`.status_code`, `.json()`, `.headers`,
    `.text`). `role` is one of "owner", "author", "worker", "runner", or None
    for no Authorization header, or any other string to send it as a raw token.
    """

    def __init__(self, http, tokens: dict[str, str], clock: FakeClock, files: dict[str, str]):
        self.http = http
        self.tokens = tokens
        self.clock = clock
        self._sample_files = files

    def headers(self, role: str | None) -> dict[str, str]:
        if role is None:
            return {}
        return {"Authorization": f"Bearer {self.tokens.get(role, role)}"}

    def get(self, role, path: str, params: dict | None = None):
        return self.http.get(path, headers=self.headers(role), params=params)

    def post(self, role, path: str, json=None, content=None):
        if content is not None:
            headers = {**self.headers(role), "Content-Type": "application/json"}
            return self.http.post(path, headers=headers, content=content)
        return self.http.post(path, headers=self.headers(role), json=json)

    # ---- steps -----------------------------------------------------------

    def publish(self, files: dict[str, str] | None = None, revision: str = "r1",
                limits: dict | None = None, role: str | None = "author"):
        body = {"revision": revision, "files": self._sample_files if files is None else files}
        if limits is not None:
            body["limits"] = limits
        return self.post(role, "/api/spec", body)

    def claim(self, worker: str, target: str | None = None, vendor: str | None = None):
        body = {"worker": worker, "vendor": vendor or VENDORS.get(worker, "other")}
        if target is not None:
            body["target"] = target
        return self.post("worker", "/api/claims", body)

    def submit(self, worker: str, target: str, commit: str | None = GOOD_COMMIT, **extra):
        body = {"worker": worker, "target": target, **extra}
        if commit is not None:
            body["commit"] = commit
        return self.post("worker", "/api/submissions", body)

    def verdict(self, submission: int, result: str, report: str | None = None,
                locks: dict | None = None, role: str | None = "runner"):
        body = {"submission": submission, "result": result,
                "report": report if report is not None else ("PASS" if result == "pass" else "FAIL")}
        if locks is not None:
            body["locks"] = locks
        return self.post(role, "/api/verdicts", body)

    def hand_in(self, worker: str, target: str, commit: str = GOOD_COMMIT) -> int:
        """Claim `target` by name and submit it. Returns the submission ID."""
        r = self.claim(worker, target)
        assert r.status_code == 200 and r.json()["target"], r.text
        r = self.submit(worker, target, commit)
        assert r.status_code == 200, r.text
        return r.json()["submission"]["id"]

    def verify(self, worker: str, target: str, locks: dict | None = None,
               commit: str = GOOD_COMMIT) -> dict:
        """"W verifies T": claim by name, hand in, runner records a pass."""
        submission = self.hand_in(worker, target, commit)
        if locks is None and target.endswith(".test"):
            slug = target.split(".")[0].lower().replace("-", "_")
            locks = {f"tests/spec/test_{slug}.py": "f" * 40}
        r = self.verdict(submission, "pass", locks=locks)
        assert r.status_code == 200, r.text
        return r.json()

    def fail(self, worker: str, target: str, report: str = "FAIL") -> dict:
        """Claim by name, hand in, runner records a fail."""
        submission = self.hand_in(worker, target)
        r = self.verdict(submission, "fail", report=report)
        assert r.status_code == 200, r.text
        return r.json()

    def ask(self, worker: str, target: str | None = None, blocking: bool | None = None,
            question: str = "Which fee applies to gift orders?",
            options: list | None = None, recommended: str = "a", flip: str | None = None):
        body = {
            "worker": worker,
            "question": question,
            "options": options if options is not None else [
                {"key": "a", "label": "Standard fee"}, {"key": "b", "label": "No fee"}],
            "recommended": recommended,
        }
        if target is not None:
            body["target"] = target
        if blocking is not None:
            body["blocking"] = blocking
        if flip is not None:
            body["flip"] = flip
        return self.post("worker", "/api/questions", body)

    def answer(self, card: int, option: str, note: str | None = None, role: str | None = "owner"):
        body = {"option": option}
        if note is not None:
            body["note"] = note
        return self.post(role, f"/api/cards/{card}/answer", body)

    def target(self, target_id: str) -> dict:
        """The target as the board lists it now."""
        r = self.get("owner", "/api/targets")
        assert r.status_code == 200, r.text
        for t in r.json()["targets"]:
            if t["id"] == target_id:
                return t
        raise AssertionError(f"board has no target {target_id}")

    def targets(self) -> list[dict]:
        r = self.get("owner", "/api/targets")
        assert r.status_code == 200, r.text
        return r.json()["targets"]

    def status(self) -> dict:
        r = self.get("owner", "/api/status")
        assert r.status_code == 200, r.text
        return r.json()

    def cards(self, status: str | None = None) -> list[dict]:
        r = self.get("owner", "/api/cards", {"status": status} if status else None)
        assert r.status_code == 200, r.text
        return r.json()["cards"]


@pytest.fixture
def board(tmp_path, clock, tokens, sample_files):
    """board(config=None) -> Api on a fresh in-process board.

    `config` overrides board settings, for example {"question_budget": 1}.
    Time is `clock`; move it with `clock.advance(minutes=61)`.
    """
    from fastapi.testclient import TestClient

    from fig.board.app import create_app

    made = []

    def make(config: dict | None = None) -> Api:
        db = tmp_path / f"board{len(made)}.db"
        app = create_app(str(db), tokens, config=config, clock=clock)
        client = TestClient(app)
        client.__enter__()
        made.append(client)
        return Api(client, tokens, clock, sample_files)

    yield make
    for client in made:
        client.__exit__(None, None, None)


class LiveBoard(Api):
    """A board listening on a real local port. See `Api` for requests and steps."""

    url: str

    def env(self, role: str = "worker", worker: str | None = None, **extra) -> dict:
        """FIG_ variables for a session: env("worker", "ann"), env("author"), env("runner")."""
        env = {"FIG_BOARD_URL": self.url, "FIG_TOKEN": self.tokens[role]}
        if worker is not None:
            env["FIG_WORKER"] = worker
            env["FIG_VENDOR"] = VENDORS.get(worker, "other")
        env.update(extra)
        return env

    def stop(self) -> None:
        """Stop answering. Safe to call twice."""
        if self._server is not None:
            self._server.should_exit = True
            self._thread.join(timeout=10)
            self._server = None


@pytest.fixture
def live_board(tmp_path, clock, tokens, sample_files):
    """live_board(config=None) -> LiveBoard on http://127.0.0.1:<port>.

    Use it for anything that needs a real address: the client commands, the
    judge and the browser. `.url` is the address, `.env(...)` the session
    variables, `.stop()` makes the board stop answering.
    """
    import httpx
    import uvicorn

    from fig.board.app import create_app

    started: list[LiveBoard] = []

    def start(config: dict | None = None) -> LiveBoard:
        db = tmp_path / f"live{len(started)}.db"
        app = create_app(str(db), tokens, config=config, clock=clock)
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{port}"
        wait_for_http(url + "/healthz")
        live = LiveBoard(httpx.Client(base_url=url, timeout=30), tokens, clock, sample_files)
        live.url = url
        live._server = server
        live._thread = thread
        started.append(live)
        return live

    yield start
    for live in started:
        live.stop()
        live.http.close()


# --------------------------------------------------------------------------
# A git repository
# --------------------------------------------------------------------------

class Repo:
    """A small git repository for tests."""

    def __init__(self, path: Path):
        self.path = path
        path.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args: str) -> str:
        r = subprocess.run(["git", *args], cwd=self.path, capture_output=True, text=True)
        assert r.returncode == 0, f"git {' '.join(args)} failed: {r.stderr}"
        return r.stdout.strip()

    def write(self, rel: str, text: str) -> Path:
        path = self.path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def remove(self, rel: str) -> None:
        (self.path / rel).unlink()

    def commit(self, message: str = "change") -> str:
        """Commit everything; returns the 40-character commit ID."""
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def blob(self, commit: str, rel: str) -> str:
        """The fingerprint git gives the file's content at that commit."""
        return self.git("rev-parse", f"{commit}:{rel}")

    def status(self) -> str:
        return self.git("status", "--porcelain")

    def worktrees(self) -> list[str]:
        return [line for line in self.git("worktree", "list", "--porcelain").splitlines()
                if line.startswith("worktree ")]


@pytest.fixture
def git_repo(tmp_path):
    """git_repo(name="repo") -> Repo, an empty git repository under tmp_path."""

    def make(name: str = "repo") -> Repo:
        return Repo(tmp_path / name)

    return make


# --------------------------------------------------------------------------
# A browser
# --------------------------------------------------------------------------

CONSOLE_SRC = Path(__file__).resolve().parent.parent / "console"
CONSOLE_BUILD = Path(__file__).resolve().parent.parent / "src" / "fig" / "board" / "console"


@pytest.fixture(scope="session")
def console_build():
    """Make sure the console's build exists (D-12) and return its directory.

    Builds it with npm when the build is missing or older than a file under
    `console/src`. Pages opened through `page` and `page_at` use it.
    """
    if not (CONSOLE_SRC / "package.json").exists():
        return CONSOLE_BUILD
    index = CONSOLE_BUILD / "index.html"
    sources = [p for p in (CONSOLE_SRC / "src").rglob("*") if p.is_file()]
    newest = max((p.stat().st_mtime for p in sources), default=0)
    if not index.exists() or index.stat().st_mtime < newest:
        if not (CONSOLE_SRC / "node_modules").exists():
            subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=CONSOLE_SRC, check=True)
        subprocess.run(["npm", "run", "build"], cwd=CONSOLE_SRC, check=True)
    return CONSOLE_BUILD


AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]


def axe_violations(page) -> list[dict]:
    """Run axe-core in `page` with the WCAG 2.1 A and AA rules (I-501).

    Returns the violations as `{"id", "help", "targets"}`; an accessible page
    returns []. Call it after the page shows what is being checked.
    """
    axe = CONSOLE_SRC / "node_modules" / "axe-core" / "axe.min.js"
    page.add_script_tag(path=str(axe))
    result = page.evaluate(
        "tags => axe.run(document, {runOnly: {type: 'tag', values: tags}})", AXE_TAGS
    )
    return [
        {"id": v["id"], "help": v["help"], "targets": [n["target"] for n in v["nodes"]]}
        for v in result["violations"]
    ]


def scrolls_sideways(page) -> bool:
    """True when the page itself scrolls sideways at its current width (I-502)."""
    return page.evaluate(
        "() => document.documentElement.scrollWidth > document.documentElement.clientWidth"
    )


@pytest.fixture(scope="session")
def _browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(_browser, console_build):
    """A fresh browser page (Playwright sync API) with empty storage, 1280 x 900."""
    context = _browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.set_default_timeout(10_000)
    yield page
    context.close()


@pytest.fixture
def page_at(_browser, console_build):
    """page_at(width, height=900, dark=False, touch=False, reduced_motion=False) -> a fresh page.

    Use it for the narrow layout (below 820 pixels), the dark colour scheme,
    touch input and the reduced-motion preference. Every page it made is closed after the test.
    """
    contexts = []

    def make(width: int, height: int = 900, dark: bool = False, touch: bool = False,
             reduced_motion: bool = False):
        context = _browser.new_context(
            viewport={"width": width, "height": height},
            color_scheme="dark" if dark else "light",
            reduced_motion="reduce" if reduced_motion else "no-preference",
            has_touch=touch,
            is_mobile=touch,
        )
        contexts.append(context)
        page = context.new_page()
        page.set_default_timeout(10_000)
        return page

    yield make
    for context in contexts:
        context.close()
