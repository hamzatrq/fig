"""SQLite storage of the board: one file holding spec, targets, cards and history."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager

_SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    repo TEXT,
    branch TEXT NOT NULL DEFAULT 'main',
    delegate INTEGER NOT NULL DEFAULT 0,
    launch INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS project_tokens (
    project_id TEXT NOT NULL,
    role TEXT NOT NULL,
    token_hash TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (project_id, role)
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS targets (
    id TEXT PRIMARY KEY, position INTEGER NOT NULL, item TEXT NOT NULL, kind TEXT NOT NULL,
    module TEXT NOT NULL, deps TEXT NOT NULL, input_hash TEXT NOT NULL, state TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0, worker TEXT, vendor TEXT, lease_expires_at TEXT,
    commit_id TEXT, last_report TEXT, feedback TEXT NOT NULL DEFAULT '[]',
    locks TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, target TEXT NOT NULL, worker TEXT NOT NULL,
    commit_id TEXT NOT NULL, note TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT, kind TEXT NOT NULL, status TEXT NOT NULL,
    target TEXT, worker TEXT, question TEXT NOT NULL, options TEXT NOT NULL,
    recommended TEXT NOT NULL, flip TEXT, blocking INTEGER NOT NULL, detail TEXT,
    answer TEXT, note TEXT, answered_by TEXT, draft TEXT, created_at TEXT NOT NULL, answered_at TEXT);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, kind TEXT NOT NULL,
    target TEXT, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS connections (
    name TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT);
"""

_TARGET_JSON = ("deps", "feedback", "locks")
_CARD_COLUMNS = ("project_id", "kind", "status", "target", "worker", "question", "options", "recommended",
                 "flip", "blocking", "detail", "created_at")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _project(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "repo": row["repo"],
        "branch": row["branch"],
        "delegate": bool(row["delegate"]),
        "launch": bool(row["launch"]),
        "created_at": row["created_at"],
    }


def _target(row: sqlite3.Row) -> dict:
    target = dict(row)
    for key in _TARGET_JSON:
        target[key] = json.loads(target[key])
    target["commit"] = target.pop("commit_id")
    return target


def _card(row: sqlite3.Row) -> dict:
    card = dict(row)
    card.pop("project_id", None)
    card["options"] = json.loads(card["options"])
    card["blocking"] = bool(card["blocking"])
    card["draft"] = json.loads(card["draft"]) if card.get("draft") else None
    return card


class Store:
    """All reads and writes of the database file. Callers hold the transaction."""

    def __init__(self, path: str):
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        cols = {row["name"] for row in self._db.execute("PRAGMA table_info(cards)")}
        if "draft" not in cols:
            self._db.execute("ALTER TABLE cards ADD COLUMN draft TEXT")
        if "project_id" not in cols:
            self._db.execute("ALTER TABLE cards ADD COLUMN project_id TEXT")
        self._default_project_id = "main"

    @contextmanager
    def transaction(self):
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("COMMIT")

    # ---- projects --------------------------------------------------------

    def projects(self) -> list[dict]:
        rows = self._db.execute("SELECT * FROM projects ORDER BY seq").fetchall()
        return [_project(row) for row in rows]

    def project(self, project_id: str) -> dict | None:
        row = self._db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return _project(row) if row else None

    def create_project(self, project_id: str, name: str, repo: str | None, branch: str, now: str) -> dict:
        self._db.execute(
            "INSERT INTO projects (id, name, repo, branch, delegate, launch, created_at)"
            " VALUES (?, ?, ?, ?, 0, 0, ?)",
            (project_id, name, repo, branch, now),
        )
        return self.project(project_id)

    def ensure_first_project(self, project_id: str, now: str) -> dict:
        existing = self.projects()
        first = existing[0] if existing else self.create_project(project_id, project_id, None, "main", now)
        self._default_project_id = first["id"]
        self._db.execute("UPDATE cards SET project_id = ? WHERE project_id IS NULL", (first["id"],))
        return first

    def set_project_token(self, project_id: str, role: str, token: str, now: str) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO project_tokens (project_id, role, token_hash, created_at)"
            " VALUES (?, ?, ?, ?)",
            (project_id, role, hash_token(token), now),
        )

    def lookup_token(self, token: str) -> tuple[str, str] | None:
        row = self._db.execute(
            "SELECT role, project_id FROM project_tokens WHERE token_hash = ?",
            (hash_token(token),),
        ).fetchone()
        return (row["role"], row["project_id"]) if row else None

    # ---- meta ------------------------------------------------------------

    def get_meta(self, key: str) -> str | None:
        row = self._db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self._db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))

    # ---- targets ---------------------------------------------------------

    def targets(self) -> list[dict]:
        rows = self._db.execute("SELECT * FROM targets ORDER BY position").fetchall()
        return [_target(row) for row in rows]

    def target(self, target_id: str) -> dict | None:
        row = self._db.execute("SELECT * FROM targets WHERE id = ?", (target_id,)).fetchone()
        return _target(row) if row else None

    def insert_target(self, definition: dict, position: int, state: str) -> None:
        self._db.execute(
            "INSERT INTO targets (id, position, item, kind, module, deps, input_hash, state)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (definition["id"], position, definition["item"], definition["kind"],
             definition["module"], json.dumps(definition["deps"]), definition["input_hash"], state))

    def update_target(self, target_id: str, **fields) -> None:
        columns = []
        values = []
        for key, value in fields.items():
            columns.append("commit_id" if key == "commit" else key)
            values.append(json.dumps(value) if key in _TARGET_JSON else value)
        sets = ", ".join(f"{column} = ?" for column in columns)
        self._db.execute(f"UPDATE targets SET {sets} WHERE id = ?", (*values, target_id))

    def delete_target(self, target_id: str) -> None:
        self._db.execute("DELETE FROM targets WHERE id = ?", (target_id,))

    # ---- submissions -----------------------------------------------------

    def add_submission(self, target: str, worker: str, commit: str, note: str | None, now: str) -> dict:
        cursor = self._db.execute(
            "INSERT INTO submissions (target, worker, commit_id, note, status, created_at)"
            " VALUES (?, ?, ?, ?, 'pending', ?)", (target, worker, commit, note, now))
        return self.submission(cursor.lastrowid)

    def submission(self, submission_id: int) -> dict | None:
        row = self._db.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,)).fetchone()
        return self._submission(row) if row else None

    def pending_submissions(self, target: str | None = None) -> list[dict]:
        sql = "SELECT * FROM submissions WHERE status = 'pending'"
        args: tuple = ()
        if target is not None:
            sql += " AND target = ?"
            args = (target,)
        return [self._submission(row) for row in self._db.execute(sql + " ORDER BY id", args)]

    def set_submission_status(self, submission_id: int, status: str) -> None:
        self._db.execute("UPDATE submissions SET status = ? WHERE id = ?", (status, submission_id))

    @staticmethod
    def _submission(row: sqlite3.Row) -> dict:
        submission = dict(row)
        submission["commit"] = submission.pop("commit_id")
        return submission

    # ---- cards -----------------------------------------------------------

    def add_card(self, **fields) -> dict:
        fields.setdefault("project_id", self._default_project_id)
        fields.setdefault("status", "open")
        fields["options"] = json.dumps(fields["options"])
        names = ", ".join(_CARD_COLUMNS)
        marks = ", ".join("?" for _ in _CARD_COLUMNS)
        cursor = self._db.execute(f"INSERT INTO cards ({names}) VALUES ({marks})",
                                  tuple(fields.get(column) for column in _CARD_COLUMNS))
        return self.card(cursor.lastrowid)

    def card(self, card_id: int, project_id: str | None = None) -> dict | None:
        if project_id is None:
            row = self._db.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
        else:
            row = self._db.execute(
                "SELECT * FROM cards WHERE id = ? AND project_id = ?", (card_id, project_id),
            ).fetchone()
        return _card(row) if row else None

    def cards(self, status: str | None = None) -> list[dict]:
        if status is None:
            rows = self._db.execute("SELECT * FROM cards ORDER BY id")
        else:
            rows = self._db.execute("SELECT * FROM cards WHERE status = ? ORDER BY id", (status,))
        return [_card(row) for row in rows]

    def draft_card(self, card_id: int, draft: dict) -> dict:
        self._db.execute("UPDATE cards SET draft = ? WHERE id = ?", (json.dumps(draft), card_id))
        return self.card(card_id)

    def answer_card(self, card_id: int, answer: str, note: str | None, answered_by: str, now: str) -> dict:
        self._db.execute(
            "UPDATE cards SET status = 'answered', answer = ?, note = ?, answered_by = ?,"
            " answered_at = ? WHERE id = ?", (answer, note, answered_by, now, card_id))
        return self.card(card_id)

    def count_cards(self, kind: str) -> int:
        return self._db.execute("SELECT COUNT(*) FROM cards WHERE kind = ?", (kind,)).fetchone()[0]

    # ---- activity --------------------------------------------------------

    def log(self, at: str, kind: str, target: str | None, text: str) -> None:
        self._db.execute("INSERT INTO activity (at, kind, target, text) VALUES (?, ?, ?, ?)",
                         (at, kind, target, text))

    def recent_activity(self, limit: int) -> list[dict]:
        rows = self._db.execute(
            "SELECT at, kind, target, text FROM activity ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in rows]

    # ---- connections -----------------------------------------------------

    def connections(self) -> dict[str, dict]:
        rows = self._db.execute("SELECT name, value, updated_at FROM connections").fetchall()
        return {row["name"]: {"value": row["value"], "updated_at": row["updated_at"]} for row in rows}

    def set_connection(self, name: str, value: str, now: str) -> dict:
        self._db.execute(
            "INSERT OR REPLACE INTO connections (name, value, updated_at) VALUES (?, ?, ?)",
            (name, value, now),
        )
        return {"value": value, "updated_at": now}

    def delete_connection(self, name: str, now: str) -> dict:
        self._db.execute(
            "INSERT OR REPLACE INTO connections (name, value, updated_at) VALUES (?, NULL, ?)",
            (name, now),
        )
        return {"value": None, "updated_at": now}
