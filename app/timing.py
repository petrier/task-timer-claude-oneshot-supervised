"""Timer business rules.

Every rule from the spec that involves *state changing over time* lives here, so the
invariants are enforced in one place rather than scattered across the views:

- at most one task runs application-wide
- starting a task auto-stops whatever was running and saves its segment
- an open task with the same project + name is resumed, not duplicated
- time is persisted per segment (on stop / auto-stop / end), never continuously
- a task's total is finalized only when the task is ended

The in-progress segment is deliberately *not* a row. It exists only as
``tasks.running_since``, which is why a running task survives a page reload and why the
backup naturally excludes the live segment.
"""

import sqlite3
from contextlib import contextmanager

from .db import from_iso, to_iso, utc_now


class TimerError(Exception):
    """A rule violation that should be shown to the user, not a crash."""


@contextmanager
def transaction(conn):
    """Wrap a mutation so auto-stop + start commit or roll back as one unit.

    IMMEDIATE takes the write lock up front, so two concurrent starts serialize instead
    of racing to leave two tasks running.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except Exception:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


# --- queries ---------------------------------------------------------------


def accumulated_seconds(conn, task_id):
    """Total of completed segments only — excludes any in-progress segment."""
    row = conn.execute(
        "SELECT COALESCE(SUM(duration_seconds), 0) AS total"
        " FROM time_segments WHERE task_id = ?",
        (task_id,),
    ).fetchone()
    return row["total"]


def open_tasks(conn):
    """Open tasks with their accumulated time, for restoring the timer view."""
    rows = conn.execute(
        """
        SELECT t.id, t.name, t.project_id, t.start_time, t.running_since,
               p.name AS project_name,
               COALESCE((SELECT SUM(s.duration_seconds) FROM time_segments s
                         WHERE s.task_id = t.id), 0) AS accumulated_seconds
        FROM tasks t
        JOIN projects p ON p.id = t.project_id
        WHERE t.status = 'open'
        ORDER BY t.id
        """
    ).fetchall()
    return [dict(r) for r in rows]


def running_task(conn):
    row = conn.execute(
        "SELECT * FROM tasks WHERE running_since IS NOT NULL"
    ).fetchone()
    return row


# --- mutations -------------------------------------------------------------


def create_project(conn, name):
    name = (name or "").strip()
    if not name:
        raise TimerError("Project name is required.")
    try:
        cur = conn.execute(
            "INSERT INTO projects (name, created_at, status) VALUES (?, ?, 'active')",
            (name, to_iso(utc_now())),
        )
    except sqlite3.IntegrityError:
        raise TimerError(f"A project named “{name}” already exists.")
    return cur.lastrowid


def delete_project(conn, project_id):
    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    if project is None:
        raise TimerError("Project not found.")
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM tasks WHERE project_id = ?", (project_id,)
    ).fetchone()["n"]
    if count:
        raise TimerError(
            f"“{project['name']}” still has {count} task(s). Delete its tasks first."
        )
    conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    return project["name"]


def delete_task(conn, task_id):
    """Deleting a task removes its segments too (ON DELETE CASCADE)."""
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        raise TimerError("Task not found.")
    conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    return task["name"]


def _write_segment(conn, task, now):
    """Persist the in-progress stretch of `task` as a completed segment."""
    started = from_iso(task["running_since"])
    # Floored, matching the clock the user was watching: stopping at a display of
    # 00:00:02 saves 2s, never 3.
    duration = max(0, int((now - started).total_seconds()))
    conn.execute(
        "INSERT INTO time_segments (task_id, start_time, end_time, duration_seconds)"
        " VALUES (?, ?, ?, ?)",
        (task["id"], task["running_since"], to_iso(now), duration),
    )
    conn.execute("UPDATE tasks SET running_since = NULL WHERE id = ?", (task["id"],))


def stop_running(conn, now):
    """Stop whichever task is running, if any. Returns its id."""
    task = running_task(conn)
    if task is None:
        return None
    _write_segment(conn, task, now)
    return task["id"]


def start(conn, project_id, name):
    """Start or resume a task, auto-stopping any other running task first."""
    name = (name or "").strip()
    if not project_id:
        raise TimerError("Select a project first.")
    if not name:
        raise TimerError("Enter a task name first.")
    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    if project is None:
        raise TimerError("Project not found.")

    now = utc_now()
    stop_running(conn, now)

    # Reuse rather than duplicate: same project + same name + still open.
    existing = conn.execute(
        "SELECT * FROM tasks WHERE project_id = ? AND status = 'open'"
        " AND name = ? COLLATE NOCASE",
        (project_id, name),
    ).fetchone()
    if existing is not None:
        conn.execute(
            "UPDATE tasks SET running_since = ? WHERE id = ?",
            (to_iso(now), existing["id"]),
        )
        return existing["id"]

    cur = conn.execute(
        "INSERT INTO tasks (project_id, name, start_time, status, running_since)"
        " VALUES (?, ?, ?, 'open', ?)",
        (project_id, name, to_iso(now), to_iso(now)),
    )
    return cur.lastrowid


def stop(conn, task_id):
    """Pause a task: save the segment, leave the task open."""
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        raise TimerError("Task not found.")
    if task["status"] == "closed":
        raise TimerError("That task has already been ended.")
    if task["running_since"] is None:
        return task_id  # already paused; nothing to persist
    _write_segment(conn, task, utc_now())
    return task_id


def end(conn, task_id):
    """Close a task: stop it if running, then finalize its total."""
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if task is None:
        raise TimerError("Task not found.")
    if task["status"] == "closed":
        raise TimerError("That task has already been ended.")

    now = utc_now()
    if task["running_since"] is not None:
        _write_segment(conn, task, now)

    total = accumulated_seconds(conn, task_id)
    conn.execute(
        "UPDATE tasks SET status = 'closed', end_time = ?, total_seconds = ?,"
        " running_since = NULL WHERE id = ?",
        (to_iso(now), total, task_id),
    )
    return total


# --- formatting ------------------------------------------------------------


def format_duration(seconds):
    """HH:MM:SS, hours uncapped. Missing/negative reads as 00:00:00."""
    seconds = int(seconds or 0)
    if seconds < 0:
        seconds = 0
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


def format_timestamp(value):
    """Stored UTC rendered in the machine's local time, to the second."""
    if not value:
        return ""
    return from_iso(value).astimezone().strftime("%Y-%m-%d %H:%M:%S")
