"""Task Timer — local, single-user time tracking."""

import os
from pathlib import Path

from flask import Flask

from . import db
from .timing import format_duration, format_timestamp


def create_app(database=None):
    app = Flask(__name__)

    default_db = Path(app.root_path).parent / "data" / "timer.db"
    app.config["DATABASE"] = str(
        database or os.environ.get("TASK_TIMER_DB") or default_db
    )
    # Only used to sign flash messages. A fresh key per start is fine for a local
    # single-user tool; the cost is that flashes do not survive a restart.
    app.config["SECRET_KEY"] = os.environ.get("TASK_TIMER_SECRET") or os.urandom(32)

    db.init_db(app)
    app.teardown_appcontext(db.close_db)

    app.jinja_env.filters["duration"] = format_duration
    app.jinja_env.filters["timestamp"] = format_timestamp

    from .views import backup, projects, tasklog, timer

    app.register_blueprint(timer.bp)
    app.register_blueprint(projects.bp)
    app.register_blueprint(tasklog.bp)
    app.register_blueprint(backup.bp)

    return app
