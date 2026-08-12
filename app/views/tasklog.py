"""Task Log: global view grouped by project, plus per-project drill-down."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import timing
from ..db import get_db
from ..timing import TimerError

bp = Blueprint("tasklog", __name__)

SORT_COLUMNS = {"id": "t.id", "name": "t.name COLLATE NOCASE"}

# An open task has no finalized total, so fall back to the sum of its saved segments.
TASK_FIELDS = """
    t.id, t.name, t.start_time, t.end_time, t.status, t.project_id,
    COALESCE(t.total_seconds,
             (SELECT SUM(s.duration_seconds) FROM time_segments s WHERE s.task_id = t.id),
             0) AS display_seconds
"""


def _sort_params():
    sort = request.args.get("sort", "id")
    direction = request.args.get("dir", "asc")
    if sort not in SORT_COLUMNS:
        sort = "id"
    if direction not in ("asc", "desc"):
        direction = "asc"
    return sort, direction


@bp.get("/log")
def index():
    conn = get_db()
    projects = conn.execute(
        "SELECT id, name FROM projects ORDER BY name COLLATE NOCASE"
    ).fetchall()
    tasks_by_project = {}
    for project in projects:
        tasks_by_project[project["id"]] = conn.execute(
            f"SELECT {TASK_FIELDS} FROM tasks t WHERE t.project_id = ? ORDER BY t.id",
            (project["id"],),
        ).fetchall()
    return render_template(
        "log.html", projects=projects, tasks_by_project=tasks_by_project
    )


@bp.get("/log/project/<int:project_id>")
def project_log(project_id):
    sort, direction = _sort_params()
    conn = get_db()
    project = conn.execute(
        "SELECT * FROM projects WHERE id = ?", (project_id,)
    ).fetchone()
    if project is None:
        flash("That project no longer exists.", "error")
        return redirect(url_for("tasklog.index"))

    tasks = conn.execute(
        f"SELECT {TASK_FIELDS} FROM tasks t WHERE t.project_id = ?"
        f" ORDER BY {SORT_COLUMNS[sort]} {direction.upper()}",
        (project_id,),
    ).fetchall()
    return render_template(
        "project_log.html", project=project, tasks=tasks, sort=sort, dir=direction
    )


@bp.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    conn = get_db()
    try:
        with timing.transaction(conn):
            name = timing.delete_task(conn, task_id)
        flash(f"Task “{name}” and its time entries were deleted.", "success")
    except TimerError as exc:
        flash(str(exc), "error")

    # Return to wherever the delete came from, keeping the chosen sort order.
    project_id = request.form.get("project_id")
    if project_id:
        return redirect(
            url_for(
                "tasklog.project_log",
                project_id=int(project_id),
                sort=request.form.get("sort", "id"),
                dir=request.form.get("dir", "asc"),
            )
        )
    return redirect(url_for("tasklog.index"))
