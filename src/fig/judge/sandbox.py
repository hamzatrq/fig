"""Railway sandbox client and per-entry command runner for the judge (EN-402, EN-403, C-407)."""

from __future__ import annotations

import json
import shlex
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from fig.judge import checkout

DEFAULT_API = "https://backboard.railway.com"
DEFAULT_SANDBOX_DIR = "/work"
HTTP_TIMEOUT = 60
CREATE_POLL_INTERVAL = 5
CREATE_TIMEOUT_SECONDS = 20 * 60
OUTPUT_LIMIT = 4000

_CREATE_MUTATION = """
mutation SandboxCreate($input: SandboxCreateInput!) {
  sandboxCreate(input: $input) { id status }
}
""".strip()

_STATUS_QUERY = """
query SandboxStatus($environmentId: String!, $id: String!) {
  sandbox(environmentId: $environmentId, id: $id) { id status }
}
""".strip()

_DESTROY_MUTATION = """
mutation SandboxDestroy($environmentId: String!, $id: String!) {
  sandboxDestroy(environmentId: $environmentId, id: $id)
}
""".strip()


class SandboxUnavailable(Exception):
    """The Railway sandbox service could not be reached or refused a request."""


class SandboxCreateFailed(Exception):
    """A sandbox could not be made (FAILED, DESTROYED, or timed out)."""

    def __init__(self, reason: str, sandbox_id: str | None = None):
        super().__init__(reason)
        self.reason = reason
        self.sandbox_id = sandbox_id


@dataclass
class _ShellAuth:
    token: str
    base_url: str
    expires_at: float


class SandboxClient:
    """Create, destroy, and run commands in Railway sandboxes using stdlib only."""

    def __init__(self, token: str, environment_id: str, api_url: str = DEFAULT_API):
        self.token = token
        self.environment_id = environment_id
        self.api_url = api_url.rstrip("/")

    def _request(self, method: str, url: str, headers: dict[str, str],
                 body: bytes | None = None, timeout: float = HTTP_TIMEOUT) -> tuple[int, bytes]:
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except OSError:
                err_body = str(exc.reason)
            raise SandboxUnavailable(f"HTTP {exc.code}: {err_body}") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise SandboxUnavailable(f"cannot reach {url}: {exc}") from exc

    def _graphql(self, query: str, variables: dict) -> dict:
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        headers = {
            "Project-Access-Token": self.token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        status, raw = self._request("POST", f"{self.api_url}/graphql/v2", headers, payload)
        if status != 200:
            raise SandboxUnavailable(f"GraphQL HTTP {status}")
        try:
            data = json.loads(raw.decode("utf-8"))
        except ValueError as exc:
            raise SandboxUnavailable(f"invalid JSON from GraphQL: {exc}") from exc
        if not isinstance(data, dict) or data.get("errors"):
            raise SandboxUnavailable(f"GraphQL error: {data.get('errors') if isinstance(data, dict) else data}")
        return data.get("data") or {}

    def create_sandbox(self, instructions: list[str] | None = None) -> str:
        """Create a sandbox with template instructions and no variables (EN-402, C-407)."""
        inp: dict = {"environmentId": self.environment_id, "idleTimeoutMinutes": 30}
        if instructions:
            inp["template"] = {"instructions": list(instructions)}
        data = self._graphql(_CREATE_MUTATION, {"input": inp})
        created = data.get("sandboxCreate")
        if not isinstance(created, dict) or not created.get("id"):
            raise SandboxUnavailable(f"unexpected sandboxCreate response: {data}")
        sandbox_id = str(created["id"])
        status = str(created.get("status") or "")
        deadline = time.monotonic() + CREATE_TIMEOUT_SECONDS
        while status != "RUNNING":
            if status in ("FAILED", "DESTROYED"):
                raise SandboxCreateFailed(f"sandbox status is {status}", sandbox_id=sandbox_id)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SandboxCreateFailed("timed out waiting for sandbox to start", sandbox_id=sandbox_id)
            time.sleep(min(CREATE_POLL_INTERVAL, remaining))
            polled = self._graphql(_STATUS_QUERY, {"environmentId": self.environment_id, "id": sandbox_id})
            sb = polled.get("sandbox")
            if not isinstance(sb, dict):
                raise SandboxUnavailable(f"unexpected sandbox status response: {polled}")
            status = str(sb.get("status") or "")
        return sandbox_id

    def destroy_sandbox(self, sandbox_id: str) -> None:
        self._graphql(_DESTROY_MUTATION, {"environmentId": self.environment_id, "id": sandbox_id})

    def open_shell(self, sandbox_id: str) -> "ShellSession":
        return ShellSession(self, sandbox_id)

    def _new_shell_auth(self, sandbox_id: str) -> _ShellAuth:
        payload = json.dumps({
            "environmentId": self.environment_id,
            "instanceId": sandbox_id,
            "kind": "sandbox",
            "scope": "shell",
        }).encode("utf-8")
        headers = {
            "Project-Access-Token": self.token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        status, raw = self._request("POST", f"{self.api_url}/api/v1/shell-sessions", headers, payload)
        if status != 200:
            raise SandboxUnavailable(f"shell-sessions HTTP {status}")
        try:
            body = json.loads(raw.decode("utf-8"))
            tok = str(body["token"])
            base_url = str(body["baseUrl"]).rstrip("/")
            expires_in = float(body.get("expiresInSec", 300))
        except (ValueError, KeyError, TypeError) as exc:
            raise SandboxUnavailable(f"bad shell-sessions answer: {exc}") from exc
        return _ShellAuth(token=tok, base_url=base_url, expires_at=time.monotonic() + expires_in)


class ShellSession:
    """Run commands in a sandbox through Railway's HTTP exec API (EN-403)."""

    def __init__(self, client: SandboxClient, sandbox_id: str):
        self._client = client
        self.sandbox_id = sandbox_id
        self._auth: _ShellAuth | None = None

    def _ensure_auth(self) -> _ShellAuth:
        if self._auth is None or time.monotonic() >= self._auth.expires_at - 30:
            self._auth = self._client._new_shell_auth(self.sandbox_id)
        return self._auth

    def _call(self, method: str, path: str, body: bytes | None = None,
              content_type: str | None = "application/json",
              timeout: float = HTTP_TIMEOUT) -> tuple[int, bytes]:
        auth = self._ensure_auth()
        headers = {"Authorization": f"Bearer {auth.token}"}
        if content_type is not None:
            headers["Content-Type"] = content_type
        return self._client._request(method, f"{auth.base_url}{path}", headers, body, timeout=timeout)

    def _json_call(self, method: str, path: str, payload: dict | None = None,
                   timeout: float = HTTP_TIMEOUT) -> tuple[int, dict]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        status, raw = self._call(method, path, body,
                                 content_type="application/json" if body is not None else None,
                                 timeout=timeout)
        try:
            data = json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError as exc:
            raise SandboxUnavailable(f"invalid JSON from {path}: {exc}") from exc
        return status, data

    def start(self, session_name: str, command: str, *, cwd: str | None = None,
              timeout_sec: int | None = None, wait: bool = False,
              stdin: bool = False) -> tuple[int, dict]:
        payload: dict = {"sessionName": session_name, "command": command}
        if cwd is not None:
            payload["cwd"] = cwd
        if timeout_sec is not None:
            payload["timeoutSec"] = timeout_sec
        if wait:
            payload["wait"] = True
        if stdin:
            payload["stdin"] = True
        http_timeout = max(HTTP_TIMEOUT, (timeout_sec or 0) + 30)
        return self._json_call("POST", "/http/exec", payload, timeout=http_timeout)

    def send_stdin(self, session_name: str, data: bytes, close: bool = True) -> None:
        suffix = "?close=true" if close else ""
        self._call("POST", f"/http/exec/{urllib.parse.quote(session_name, safe='')}/stdin{suffix}",
                   body=data, content_type="application/octet-stream")

    def wait_exit(self, session_name: str) -> dict:
        while True:
            _, info = self._json_call(
                "GET", f"/http/exec/{urllib.parse.quote(session_name, safe='')}?wait=true",
                timeout=HTTP_TIMEOUT + 30,
            )
            if not info.get("running", False):
                return info

    def logs(self, session_name: str) -> tuple[str, int | None]:
        _, raw = self._call("GET", f"/http/exec/{urllib.parse.quote(session_name, safe='')}/logs",
                            content_type=None)
        chunks: list[str] = []
        exit_code: int | None = None
        for line in raw.decode("utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            kind = record.get("type")
            if kind in ("stdout", "stderr"):
                chunks.append(str(record.get("data", "")))
            elif kind == "exit" and "exitCode" in record:
                exit_code = record["exitCode"]
        return "".join(chunks), exit_code

    def run(self, session_name: str, command: str, *, cwd: str | None = None,
            timeout_sec: int | None = None,
            stdin_bytes: bytes | None = None) -> tuple[int, str, bool]:
        """Run a command to completion and return (exit_code, output, timed_out)."""
        if stdin_bytes is not None:
            self.start(session_name, command, cwd=cwd, timeout_sec=timeout_sec, wait=False, stdin=True)
            self.send_stdin(session_name, stdin_bytes, close=True)
            info = self.wait_exit(session_name)
            output, log_code = self.logs(session_name)
            code = info.get("exitCode") if info.get("exitCode") is not None else log_code
            return int(code if code is not None else 1), output, bool(info.get("timedOut", False))

        code_http, body = self.start(session_name, command, cwd=cwd, timeout_sec=timeout_sec, wait=True)
        if code_http == 200 and not body.get("running", False):
            output = str(body.get("stdout", "")) + str(body.get("stderr", ""))
            return int(body.get("exitCode", 0)), output, bool(body.get("timedOut", False))
        info = self.wait_exit(session_name)
        output, log_code = self.logs(session_name)
        code = info.get("exitCode") if info.get("exitCode") is not None else log_code
        return int(code if code is not None else 1), output, bool(info.get("timedOut", False))


class EntrySandbox:
    """Lazily creates one sandbox before the entry's first command and always destroys it."""

    def __init__(self, client: SandboxClient, repo: Path, commit: str,
                 sandbox_dir: str = DEFAULT_SANDBOX_DIR):
        self._client = client
        self._repo = repo
        self._commit = commit
        self._sandbox_dir = sandbox_dir
        self._sandbox_id: str | None = None
        self._shell: ShellSession | None = None
        self._cmd_count = 0

    def _ensure_ready(self, setup: list[str]) -> ShellSession:
        if self._shell is not None:
            return self._shell
        try:
            self._sandbox_id = self._client.create_sandbox(instructions=setup)
        except SandboxCreateFailed as exc:
            if exc.sandbox_id is not None:
                self._sandbox_id = exc.sandbox_id
            raise
        shell = self._client.open_shell(self._sandbox_id)
        archive = checkout.git(self._repo, "archive", "--format=tar", self._commit)
        if archive.returncode != 0:
            raise RuntimeError(f"git archive failed: {archive.stderr.decode(errors='replace').strip()}")
        rc, out, _ = shell.run(
            "upload",
            f"mkdir -p {shlex.quote(self._sandbox_dir)} && tar -xf - -C {shlex.quote(self._sandbox_dir)}",
            timeout_sec=300,
            stdin_bytes=archive.stdout,
        )
        if rc != 0:
            raise SandboxCreateFailed(f"copying commit files failed (exit {rc}): {out.strip()}",
                                      sandbox_id=self._sandbox_id)
        self._shell = shell
        return shell

    def run_command(self, command: str, _root: Path, timeout: float, setup: list[str]) -> tuple[bool, str]:
        shell = self._ensure_ready(setup)
        self._cmd_count += 1
        rc, output, timed_out = shell.run(
            f"cmd-{self._cmd_count}",
            command,
            cwd=self._sandbox_dir,
            timeout_sec=int(timeout),
        )
        if timed_out:
            output = output + f"\ntimed out after {timeout} seconds\n"
        ok = (rc == 0) and not timed_out
        return ok, f"$ {command}\n{output[-OUTPUT_LIMIT:]}"

    def destroy(self) -> None:
        if self._sandbox_id is not None:
            sid = self._sandbox_id
            self._sandbox_id = None
            self._shell = None
            try:
                self._client.destroy_sandbox(sid)
            except SandboxUnavailable:
                pass
