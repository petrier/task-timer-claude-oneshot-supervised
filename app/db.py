"""SQLite connection handling and schema.

The database is the single source of truth for timer state. See timing.py for why
that matters (the single-active-timer rule is global and must survive page reloads).
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT NOT NULL,
    created_at TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'active'
);

-- Project names are unique case-insensitively, enforced by the DB rather than by a
-- read-then-write check, so two tabs submitting the same name cannot both succeed.
CREATE UNIQUE INDEX IF NOT EXISTS idx_projects_name_unique
    ON projects (name COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS tasks (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id    INTEGER NOT NULL REFERENCES projects (id),
    name          TEXT NOT NULL,
    start_time    TEXT NOT NULL,
    end_time      TEXT,
    total_seconds INTEGER,
    status        TEXT NOT NULL DEFAULT 'open',
    running_since TEXT,
    -- Virtual column that is 1 only while the task is running. The unique index below
    -- then enforces "at most one running task application-wide" at the storage layer:
    -- SQLite treats NULLs as distinct, so any number of stopped tasks coexist while a
    -- second running task is rejected outright.
    running_flag  INTEGER GENERATED ALWAYS AS (
                      CASE WHEN running_since IS NOT NULL THEN 1 END
                  ) VIRTUAL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_tasks_single_running ON tasks (running_flag);
CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks (project_id);

CREATE TABLE IF NOT EXISTS time_segments (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    task_id          INTEGER NOT NULL REFERENCES tasks (id) ON DELETE CASCADE,
    start_time       TEXT NOT NULL,
    end_time         TEXT NOT NULL,
    duration_seconds INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_segments_task ON time_segments (task_id);
"""


def get_db():
    """Connection for the current request, created on first use."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def connect(path):
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # WAL lets a backup read while the app writes; both are local and single-user.
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    conn = connect(app.config["DATABASE"])
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()


def utc_now():
    """Timestamps are stored as UTC ISO-8601 so durations stay correct across DST.

    Full precision is kept on purpose. Rounding to whole seconds here would compute
    each segment from two already-rounded endpoints, so a 2.2s segment could be saved
    as 3s. Durations are floored once, at the point they are measured; display is
    formatted to the second separately.
    """
    return datetime.now(timezone.utc)


def to_iso(dt):
    return dt.isoformat()


def from_iso(value):
    return datetime.fromisoformat(value)
