"""Projects screen: list (sortable), create, delete-when-empty."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from .. import timing
from ..db import get_db
from ..timing import TimerError

bp = Blueprint("projects", __name__)

SORT_COLUMNS = {"id": "p.id", "name": "p.name COLLATE NOCASE"}


def _sort_params():
    sort = request.args.get("sort", "id")
    direction = request.args.get("dir", "asc")
    if sort not in SORT_COLUMNS:
        sort = "id"
    if direction not in ("asc", "desc"):
        direction = "asc"
    return sort, direction


@bp.get("/projects")
def index():
    sort, direction = _sort_params()
    rows = get_db().execute(
        f"""
        SELECT p.id, p.name, p.created_at, p.status,
               (SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id) AS task_count
        FROM projects p
        ORDER BY {SORT_COLUMNS[sort]} {direction.upper()}
        """
    ).fetchall()
    return render_template("projects.html", projects=rows, sort=sort, dir=direction)


@bp.post("/projects")
def create():
    sort, direction = _sort_params()
    conn = get_db()
    name = (request.form.get("name") or "").strip()
    try:
        with timing.transaction(conn):
            timing.create_project(conn, name)
        flash(f"Project “{name}” created.", "success")
    except TimerError as exc:
        flash(str(exc), "error")
    return redirect(url_for("projects.index", sort=sort, dir=direction))


@bp.post("/projects/<int:project_id>/delete")
def delete(project_id):
    sort, direction = _sort_params()
    conn = get_db()
    try:
        with timing.transaction(conn):
            name = timing.delete_project(conn, project_id)
        flash(f"Project “{name}” deleted.", "success")
    except TimerError as exc:
        flash(str(exc), "error")
    return redirect(url_for("projects.index", sort=sort, dir=direction))
