"""Railway sandbox API client (EN-402, EN-403), using only the Python standard library."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

DEFAULT_API = "https://backboard.railway.com"
HTTP_TIMEOUT = 60
CREATE_POLL_INTERVAL = 5
CREATE_TIMEOUT_SECONDS = 20 * 60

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
    """Create, destroy and run commands in Railway sandboxes."""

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

    def create_sandbox(self, instructions: list[str] | None = None,
                       variables: dict[str, str] | None = None) -> str:
        """Create a sandbox and wait until it is RUNNING (EN-402)."""
        inp: dict = {"environmentId": self.environment_id, "idleTimeoutMinutes": 30}
        if instructions:
            inp["template"] = {"instructions": list(instructions)}
        if variables:
            inp["variables"] = dict(variables)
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
        """Destroy a sandbox (EN-402)."""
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
    """Run, inspect, feed stdin to, read logs of, and kill commands in one sandbox (EN-403)."""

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
              env: dict[str, str] | None = None, timeout_sec: int | None = None,
              wait: bool = False, stdin: bool = False) -> tuple[int, dict]:
        payload: dict = {"sessionName": session_name, "command": command}
        if cwd is not None:
            payload["cwd"] = cwd
        if env:
            payload["env"] = env
        if timeout_sec is not None:
            payload["timeoutSec"] = timeout_sec
        if wait:
            payload["wait"] = True
        if stdin:
            payload["stdin"] = True
        return self._json_call("POST", "/http/exec", payload)

    def send_stdin(self, session_name: str, data: bytes, close: bool = True) -> None:
        suffix = "?close=true" if close else ""
        self._call("POST", f"/http/exec/{urllib.parse.quote(session_name, safe='')}/stdin{suffix}",
                   body=data, content_type="application/octet-stream")

    def status(self, session_name: str, wait: bool = False) -> dict:
        suffix = "?wait=true" if wait else ""
        _, data = self._json_call("GET", f"/http/exec/{urllib.parse.quote(session_name, safe='')}{suffix}")
        return data

    def wait_exit(self, session_name: str) -> dict:
        while True:
            info = self.status(session_name, wait=True)
            if not info.get("running", False):
                return info

    def kill(self, session_name: str, signal_name: str = "TERM") -> None:
        self._json_call("POST", f"/http/exec/{urllib.parse.quote(session_name, safe='')}/kill",
                        {"signal": signal_name})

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
            env: dict[str, str] | None = None, timeout_sec: int | None = None,
            stdin_bytes: bytes | None = None) -> tuple[int, str]:
        """Run a command to completion and return (exit_code, combined_output)."""
        if stdin_bytes is not None:
            self.start(session_name, command, cwd=cwd, env=env, timeout_sec=timeout_sec,
                       wait=False, stdin=True)
            self.send_stdin(session_name, stdin_bytes, close=True)
            info = self.wait_exit(session_name)
            output, log_code = self.logs(session_name)
            code = info.get("exitCode") if info.get("exitCode") is not None else log_code
            return int(code if code is not None else 1), output

        code_http, body = self.start(session_name, command, cwd=cwd, env=env,
                                     timeout_sec=timeout_sec, wait=True)
        if code_http == 200 and not body.get("running", False):
            output = str(body.get("stdout", "")) + str(body.get("stderr", ""))
            return int(body.get("exitCode", 0)), output
        info = self.wait_exit(session_name)
        output, log_code = self.logs(session_name)
        code = info.get("exitCode") if info.get("exitCode") is not None else log_code
        return int(code if code is not None else 1), output
