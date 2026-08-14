"""Timer screen and its JSON API.

Every mutation returns the full timer state. That keeps the client dumb (it re-renders
from a snapshot rather than patching its own state) and means any tab that refreshes
converges on the same truth.
"""

from flask import Blueprint, jsonify, render_template, request

from .. import timing
from ..db import get_db, to_iso, utc_now
from ..timing import TimerError

bp = Blueprint("timer", __name__)


@bp.get("/")
def index():
    return render_template("timer.html")


def _state(conn, active_row_task_id=None):
    projects = [
        dict(r)
        for r in conn.execute(
            "SELECT id, name FROM projects ORDER BY name COLLATE NOCASE"
        )
    ]
    return jsonify(
        {
            # The client derives its live clock from this, so a skewed browser clock
            # cannot make the displayed elapsed time drift from what was persisted.
            "server_now": to_iso(utc_now()),
            "projects": projects,
            "tasks": timing.open_tasks(conn),
            "task_id": active_row_task_id,
        }
    )


@bp.get("/api/state")
def api_state():
    return _state(get_db())


def _mutate(fn):
    """Run a mutation in one transaction; report rule violations as 400 + message."""
    conn = get_db()
    try:
        with timing.transaction(conn):
            result = fn(conn)
    except TimerError as exc:
        return jsonify({"error": str(exc)}), 400
    return _state(conn, result)


@bp.post("/api/start")
def api_start():
    data = request.get_json(silent=True) or {}
    project_id = data.get("project_id")
    project_id = int(project_id) if project_id else None
    return _mutate(lambda conn: timing.start(conn, project_id, data.get("name")))


@bp.post("/api/stop")
def api_stop():
    data = request.get_json(silent=True) or {}
    return _mutate(lambda conn: timing.stop(conn, data.get("task_id")))


@bp.post("/api/end")
def api_end():
    data = request.get_json(silent=True) or {}

    def run(conn):
        timing.end(conn, data.get("task_id"))
        return None  # the row resets, so it binds to no task

    return _mutate(run)


@bp.post("/api/projects")
def api_create_project():
    """Inline project creation from a task row (spec §4.6)."""
    data = request.get_json(silent=True) or {}
    conn = get_db()
    try:
        with timing.transaction(conn):
            project_id = timing.create_project(conn, data.get("name"))
    except TimerError as exc:
        return jsonify({"error": str(exc)}), 400
    response = _state(conn)
    payload = response.get_json()
    payload["project_id"] = project_id
    return jsonify(payload)
