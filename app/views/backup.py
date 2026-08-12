"""Backup: download a consistent copy of the live database.

The download is strictly read-only with respect to live data. `sqlite3.Connection.backup`
copies from the source connection without writing to it, so nothing about the user's data
changes as a side effect of taking a backup.

The in-progress segment is excluded for free: while a task runs, its elapsed time exists
only as `tasks.running_since`, and no segment row is written until Stop. So a backup taken
mid-run contains every completed segment and none of the live one.
"""

import io
import os
import sqlite3
import tempfile
from datetime import datetime

from flask import Blueprint, current_app, flash, redirect, render_template, send_file, url_for

from ..db import get_db
from ..timing import running_task

bp = Blueprint("backup", __name__)


@bp.get("/backup")
def index():
    return render_template("backup.html", running=running_task(get_db()))


@bp.get("/backup/download")
def download():
    source = get_db()
    handle, temp_path = tempfile.mkstemp(suffix=".db")
    os.close(handle)
    try:
        destination = sqlite3.connect(temp_path)
        try:
            source.backup(destination)
        finally:
            destination.close()
        with open(temp_path, "rb") as fh:
            payload = io.BytesIO(fh.read())
    except Exception:
        current_app.logger.exception("backup failed")
        flash("Backup failed. Your live data has not been changed.", "error")
        return redirect(url_for("backup.index"))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

    stamp = datetime.now().strftime("%Y-%m-%d")
    return send_file(
        payload,
        mimetype="application/vnd.sqlite3",
        as_attachment=True,
        download_name=f"task-timer-backup-{stamp}.db",
    )
