"""SQLite storage of the board: one file holding projects, specs, targets, cards, sessions and history."""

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
CREATE TABLE IF NOT EXISTS project_meta (
    project_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (project_id, key)
);
CREATE TABLE IF NOT EXISTS targets (
    project_id TEXT NOT NULL,
    id TEXT NOT NULL,
    position INTEGER NOT NULL,
    item TEXT NOT NULL,
    kind TEXT NOT NULL,
    module TEXT NOT NULL,
    deps TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    state TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    worker TEXT,
    vendor TEXT,
    lease_expires_at TEXT,
    commit_id TEXT,
    last_report TEXT,
    feedback TEXT NOT NULL DEFAULT '[]',
    locks TEXT NOT NULL DEFAULT '{}',
    PRIMARY KEY (project_id, id)
);
CREATE TABLE IF NOT EXISTS submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT,
    target TEXT NOT NULL,
    worker TEXT NOT NULL,
    commit_id TEXT NOT NULL,
    note TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    target TEXT,
    worker TEXT,
    question TEXT NOT NULL,
    options TEXT NOT NULL,
    recommended TEXT NOT NULL,
    flip TEXT,
    blocking INTEGER NOT NULL,
    detail TEXT,
    answer TEXT,
    note TEXT,
    answered_by TEXT,
    draft TEXT,
    created_at TEXT NOT NULL,
    answered_at TEXT
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT,
    at TEXT NOT NULL,
    kind TEXT NOT NULL,
    target TEXT,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS connections (
    name TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    vendor TEXT NOT NULL,
    worker TEXT NOT NULL,
    sandbox TEXT,
    token_hash TEXT UNIQUE NOT NULL,
    started_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    ended_at TEXT,
    exit_code INTEGER,
    tail TEXT
);
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    at TEXT NOT NULL,
    kind TEXT NOT NULL,
    card INTEGER,
    text TEXT NOT NULL
);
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
    target.pop("project_id", None)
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


def _submission(row: sqlite3.Row) -> dict:
    sub = dict(row)
    sub["commit"] = sub.pop("commit_id")
    return sub


def _session(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "project": row["project_id"],
        "vendor": row["vendor"],
        "worker": row["worker"],
        "sandbox": row["sandbox"],
        "started_at": row["started_at"],
        "ends_at": row["ends_at"],
        "ended_at": row["ended_at"],
        "exit_code": row["exit_code"],
        "tail": row["tail"],
    }


def _action(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "at": row["at"],
        "kind": row["kind"],
        "card": row["card"],
        "text": row["text"],
    }


class ProjectStore:
    """A project-scoped view of Store with the interface Lifecycle and views use."""

    def __init__(self, store: Store, project_id: str):
        self._store = store
        self._db = store._db
        self.project_id = project_id

    # ---- per-project meta ------------------------------------------------

    def get_meta(self, key: str) -> str | None:
        row = self._db.execute(
            "SELECT value FROM project_meta WHERE project_id = ? AND key = ?",
            (self.project_id, key),
        ).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO project_meta (project_id, key, value) VALUES (?, ?, ?)",
            (self.project_id, key, value),
        )

    # ---- targets ---------------------------------------------------------

    def targets(self) -> list[dict]:
        rows = self._db.execute(
            "SELECT * FROM targets WHERE project_id = ? ORDER BY position",
            (self.project_id,),
        ).fetchall()
        return [_target(row) for row in rows]

    def target(self, target_id: str) -> dict | None:
        row = self._db.execute(
            "SELECT * FROM targets WHERE project_id = ? AND id = ?",
            (self.project_id, target_id),
        ).fetchone()
        return _target(row) if row else None

    def insert_target(self, definition: dict, position: int, state: str) -> None:
        self._db.execute(
            "INSERT INTO targets (project_id, id, position, item, kind, module, deps, input_hash, state)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (self.project_id, definition["id"], position, definition["item"], definition["kind"],
             definition["module"], json.dumps(definition["deps"]), definition["input_hash"], state),
        )

    def update_target(self, target_id: str, **fields) -> None:
        columns = []
        values = []
        for key, value in fields.items():
            columns.append("commit_id" if key == "commit" else key)
            values.append(json.dumps(value) if key in _TARGET_JSON else value)
        sets = ", ".join(f"{column} = ?" for column in columns)
        self._db.execute(
            f"UPDATE targets SET {sets} WHERE project_id = ? AND id = ?",
            (*values, self.project_id, target_id),
        )

    def delete_target(self, target_id: str) -> None:
        self._db.execute(
            "DELETE FROM targets WHERE project_id = ? AND id = ?",
            (self.project_id, target_id),
        )

    # ---- submissions -----------------------------------------------------

    def add_submission(self, target: str, worker: str, commit: str, note: str | None, now: str) -> dict:
        cursor = self._db.execute(
            "INSERT INTO submissions (project_id, target, worker, commit_id, note, status, created_at)"
            " VALUES (?, ?, ?, ?, ?, 'pending', ?)",
            (self.project_id, target, worker, commit, note, now),
        )
        return self.submission(cursor.lastrowid)

    def submission(self, submission_id: int) -> dict | None:
        row = self._db.execute(
            "SELECT * FROM submissions WHERE id = ? AND project_id = ?",
            (submission_id, self.project_id),
        ).fetchone()
        return _submission(row) if row else None

    def pending_submissions(self, target: str | None = None) -> list[dict]:
        sql = "SELECT * FROM submissions WHERE project_id = ? AND status = 'pending'"
        args: list = [self.project_id]
        if target is not None:
            sql += " AND target = ?"
            args.append(target)
        return [_submission(row) for row in self._db.execute(sql + " ORDER BY id", args)]

    def set_submission_status(self, submission_id: int, status: str) -> None:
        self._db.execute("UPDATE submissions SET status = ? WHERE id = ?", (status, submission_id))

    # ---- cards -----------------------------------------------------------

    def add_card(self, **fields) -> dict:
        fields["project_id"] = self.project_id
        fields.setdefault("status", "open")
        fields["options"] = json.dumps(fields["options"])
        names = ", ".join(_CARD_COLUMNS)
        marks = ", ".join("?" for _ in _CARD_COLUMNS)
        cursor = self._db.execute(
            f"INSERT INTO cards ({names}) VALUES ({marks})",
            tuple(fields.get(column) for column in _CARD_COLUMNS),
        )
        return self.card(cursor.lastrowid)

    def card(self, card_id: int) -> dict | None:
        row = self._db.execute(
            "SELECT * FROM cards WHERE id = ? AND project_id = ?",
            (card_id, self.project_id),
        ).fetchone()
        return _card(row) if row else None

    def cards(self, status: str | None = None) -> list[dict]:
        if status is None:
            rows = self._db.execute(
                "SELECT * FROM cards WHERE project_id = ? ORDER BY id",
                (self.project_id,),
            )
        else:
            rows = self._db.execute(
                "SELECT * FROM cards WHERE project_id = ? AND status = ? ORDER BY id",
                (self.project_id, status),
            )
        return [_card(row) for row in rows]

    def draft_card(self, card_id: int, draft: dict) -> dict:
        self._db.execute(
            "UPDATE cards SET draft = ? WHERE id = ? AND project_id = ?",
            (json.dumps(draft), card_id, self.project_id),
        )
        return self.card(card_id)

    def answer_card(self, card_id: int, answer: str, note: str | None, answered_by: str, now: str) -> dict:
        self._db.execute(
            "UPDATE cards SET status = 'answered', answer = ?, note = ?, answered_by = ?,"
            " answered_at = ? WHERE id = ? AND project_id = ?",
            (answer, note, answered_by, now, card_id, self.project_id),
        )
        return self.card(card_id)

    def count_cards(self, kind: str) -> int:
        return self._db.execute(
            "SELECT COUNT(*) FROM cards WHERE project_id = ? AND kind = ?",
            (self.project_id, kind),
        ).fetchone()[0]

    # ---- activity --------------------------------------------------------

    def log(self, at: str, kind: str, target: str | None, text: str) -> None:
        self._db.execute(
            "INSERT INTO activity (project_id, at, kind, target, text) VALUES (?, ?, ?, ?, ?)",
            (self.project_id, at, kind, target, text),
        )

    def recent_activity(self, limit: int) -> list[dict]:
        rows = self._db.execute(
            "SELECT at, kind, target, text FROM activity WHERE project_id = ? ORDER BY id DESC LIMIT ?",
            (self.project_id, limit),
        )
        return [dict(row) for row in rows]

    # ---- actions ---------------------------------------------------------

    def add_action(self, at: str, kind: str, card: int | None, text: str) -> dict:
        cursor = self._db.execute(
            "INSERT INTO actions (project_id, at, kind, card, text) VALUES (?, ?, ?, ?, ?)",
            (self.project_id, at, kind, card, text),
        )
        row = self._db.execute("SELECT * FROM actions WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _action(row)

    def actions(self) -> list[dict]:
        rows = self._db.execute(
            "SELECT * FROM actions WHERE project_id = ? ORDER BY id DESC",
            (self.project_id,),
        ).fetchall()
        return [_action(row) for row in rows]


class Store:
    """All reads and writes of the database file. Callers hold the transaction."""

    def __init__(self, path: str):
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        self._ensure_columns()

    def _ensure_columns(self) -> None:
        card_cols = {row["name"] for row in self._db.execute("PRAGMA table_info(cards)")}
        if "draft" not in card_cols:
            self._db.execute("ALTER TABLE cards ADD COLUMN draft TEXT")
        if "project_id" not in card_cols:
            self._db.execute("ALTER TABLE cards ADD COLUMN project_id TEXT")
        sub_cols = {row["name"] for row in self._db.execute("PRAGMA table_info(submissions)")}
        if "project_id" not in sub_cols:
            self._db.execute("ALTER TABLE submissions ADD COLUMN project_id TEXT")
        act_cols = {row["name"] for row in self._db.execute("PRAGMA table_info(activity)")}
        if "project_id" not in act_cols:
            self._db.execute("ALTER TABLE activity ADD COLUMN project_id TEXT")

    @contextmanager
    def transaction(self):
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("COMMIT")

    def for_project(self, project_id: str) -> ProjectStore:
        return ProjectStore(self, project_id)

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

    def update_project(self, project_id: str, **fields) -> dict:
        if fields:
            columns = []
            values = []
            for key, value in fields.items():
                columns.append(key)
                values.append(int(value) if key in ("delegate", "launch") else value)
            sets = ", ".join(f"{column} = ?" for column in columns)
            self._db.execute(f"UPDATE projects SET {sets} WHERE id = ?", (*values, project_id))
        return self.project(project_id)

    def ensure_first_project(self, project_id: str, now: str) -> dict:
        existing = self.projects()
        first = existing[0] if existing else self.create_project(project_id, project_id, None, "main", now)
        first_id = first["id"]

        # Migrate pre-projects `targets` table lacking `project_id` column.
        target_cols = {row["name"] for row in self._db.execute("PRAGMA table_info(targets)")}
        if "project_id" not in target_cols:
            self._db.execute(
                """CREATE TABLE targets_new (
                    project_id TEXT NOT NULL, id TEXT NOT NULL, position INTEGER NOT NULL,
                    item TEXT NOT NULL, kind TEXT NOT NULL, module TEXT NOT NULL,
                    deps TEXT NOT NULL, input_hash TEXT NOT NULL, state TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0, worker TEXT, vendor TEXT,
                    lease_expires_at TEXT, commit_id TEXT, last_report TEXT,
                    feedback TEXT NOT NULL DEFAULT '[]', locks TEXT NOT NULL DEFAULT '{}',
                    PRIMARY KEY (project_id, id))"""
            )
            self._db.execute(
                """INSERT INTO targets_new (
                    project_id, id, position, item, kind, module, deps, input_hash, state,
                    attempts, worker, vendor, lease_expires_at, commit_id, last_report, feedback, locks)
                SELECT ?, id, position, item, kind, module, deps, input_hash, state,
                    attempts, worker, vendor, lease_expires_at, commit_id, last_report, feedback, locks
                FROM targets""",
                (first_id,),
            )
            self._db.execute("DROP TABLE targets")
            self._db.execute("ALTER TABLE targets_new RENAME TO targets")

        # Migrate pre-projects spec metadata (`files`, `revision`) to `project_meta`.
        pstore = self.for_project(first_id)
        for key in ("files", "revision"):
            if pstore.get_meta(key) is None:
                legacy = self.get_meta(key)
                if legacy is not None:
                    pstore.set_meta(key, legacy)

        # Backfill NULL project_ids on legacy rows.
        self._db.execute("UPDATE submissions SET project_id = ? WHERE project_id IS NULL", (first_id,))
        self._db.execute("UPDATE cards SET project_id = ? WHERE project_id IS NULL", (first_id,))
        self._db.execute("UPDATE activity SET project_id = ? WHERE project_id IS NULL", (first_id,))
        return first

    def set_project_token(self, project_id: str, role: str, token: str, now: str) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO project_tokens (project_id, role, token_hash, created_at)"
            " VALUES (?, ?, ?, ?)",
            (project_id, role, hash_token(token), now),
        )

    def lookup_token(self, token: str, now: str) -> tuple[str, str, str | None, str | None] | None:
        digest = hash_token(token)
        row = self._db.execute(
            "SELECT role, project_id FROM project_tokens WHERE token_hash = ?",
            (digest,),
        ).fetchone()
        if row is not None:
            return (row["role"], row["project_id"], None, None)
        srow = self._db.execute(
            "SELECT project_id, vendor, worker, ends_at, ended_at FROM sessions WHERE token_hash = ?",
            (digest,),
        ).fetchone()
        if srow is not None and srow["ended_at"] is None and srow["ends_at"] > now:
            return ("worker", srow["project_id"], srow["worker"], srow["vendor"])
        return None

    # ---- board-wide meta & submissions -----------------------------------

    def get_meta(self, key: str) -> str | None:
        row = self._db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self._db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))

    def submission(self, submission_id: int) -> dict | None:
        row = self._db.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,)).fetchone()
        return _submission(row) if row else None

    def all_pending_submissions(self) -> list[dict]:
        rows = self._db.execute("SELECT * FROM submissions WHERE status = 'pending' ORDER BY id").fetchall()
        return [_submission(row) for row in rows]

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

    # ---- sessions --------------------------------------------------------

    def create_session(self, project_id: str, vendor: str, token: str, started_at: str, ends_at: str) -> dict:
        prefix = "claude" if vendor == "anthropic" else "codex"
        cursor = self._db.execute(
            "INSERT INTO sessions (project_id, vendor, worker, sandbox, token_hash, started_at, ends_at)"
            " VALUES (?, ?, '', NULL, ?, ?, ?)",
            (project_id, vendor, hash_token(token), started_at, ends_at),
        )
        session_id = cursor.lastrowid
        worker = f"{prefix}-{session_id}"
        self._db.execute("UPDATE sessions SET worker = ? WHERE id = ?", (worker, session_id))
        return self.session(session_id)

    def session(self, session_id: int) -> dict | None:
        row = self._db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return _session(row) if row else None

    def set_session_sandbox(self, session_id: int, sandbox: str) -> dict:
        self._db.execute("UPDATE sessions SET sandbox = ? WHERE id = ?", (sandbox, session_id))
        return self.session(session_id)

    def end_session(self, session_id: int, exit_code: int | None, tail: str | None, ended_at: str) -> dict:
        self._db.execute(
            "UPDATE sessions SET ended_at = ?, exit_code = ?, tail = ? WHERE id = ?",
            (ended_at, exit_code, tail, session_id),
        )
        return self.session(session_id)

    def sessions(self, running_at: str | None = None) -> list[dict]:
        if running_at is None:
            rows = self._db.execute("SELECT * FROM sessions ORDER BY id").fetchall()
        else:
            rows = self._db.execute(
                "SELECT * FROM sessions WHERE ended_at IS NULL AND ends_at > ? ORDER BY id",
                (running_at,),
            ).fetchall()
        return [_session(row) for row in rows]
