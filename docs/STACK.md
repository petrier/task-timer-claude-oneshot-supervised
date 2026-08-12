# Stack

> Agent-authored per `docs/AGENT_GUARDRAILS.md` step 5. Records the stack chosen for the
> greenfield build, why it was chosen, what gets installed, and how to run the app.

**Status:** approved and implemented (2026-08-12). Installed versions recorded in §6.

---

## 1. Chosen stack

| Layer | Choice | Notes |
|-------|--------|-------|
| Runtime | **Python 3.11.2** | Preinstalled in the devcontainer; no runtime install needed |
| Web framework | **Flask 3.x** | The single runtime dependency |
| Templating | **Jinja2** | Ships with Flask; server-rendered pages |
| Database | **SQLite** via Python stdlib `sqlite3` (3.40.1) | Zero install, single portable file |
| Frontend | **Vanilla JS + plain CSS** | No framework, no bundler, no build step |
| Isolation | **`venv`** at `.venv/` | Project-local; no global installs |
| Process model | One process, one command | `python run.py` |

Total third-party runtime dependencies: **one** (Flask, plus its own pinned transitive deps).
No native compilation, no `npm install -g`, no `node_modules`, no build pipeline.

---

## 2. Rationale

### Why a server-owned data model at all

The spec's hardest constraint is not any single screen — it is that **timer state must be
server-side truth**:

- "At any moment, **at most one task** may be actively running across the entire
  application" (§2.4) — a *global* invariant, so it cannot be enforced in one tab's memory.
- "Starting a task auto-stops any other running task and saves its segment" (§4.2, §4.7) —
  a read-modify-write that must be atomic, or a fast double-start races and produces two
  running tasks or a lost segment.
- "Segment timing: persist on stop/end/auto-stop, not only in browser memory" (§2.4).
- "A task that was running when the page was closed or refreshed resumes with a live clock
  if it was still marked as running in storage" (§4.9) — `running_since` outlives the tab.
- "Changes in one tab are reflected in other tabs" (§4.8) — tabs must reconcile against a
  shared authority.

So the server owns `running_since` and performs start/stop/auto-stop inside a single
transaction. The browser renders a clock *derived* from server state; it never owns it.
Cross-tab sync then mostly falls out: every tab polls the same authority, so consistency is
a property of the design rather than a feature bolted on afterward.

### Why Flask

- **Smallest thing that fits the shape of the spec.** The spec describes multi-page
  navigation with persistent nav (§3), sortable tables driven by query params (§5.1, §6.2),
  confirmation dialogs, post-action success/error feedback (§10), and a redirect-with-error
  when a project is missing (§6.2). That is a server-rendered app with flash messages — the
  exact thing Flask is smallest at. An SPA would add a build step and client-side routing to
  reimplement what the framework already gives for free.
- **One dependency.** Guardrails optimize for minimal setup; Flask + stdlib `sqlite3` is
  about as close to zero as a real web app gets.
- **Streaming file download** for backup is a one-liner (`send_file`), and Jinja is already
  present, so no separate template engine decision.

### Why SQLite via stdlib, not an ORM

- **Backup is a first-class feature and the spec defines restore as a file swap:**
  "the user replaces the live data store with a backup copy" (§7.3). With SQLite the entire
  data store *is* one file, so backup = hand the user that file and restore = drop it back.
  Any other store (JSON-per-entity, a server DB) would make §7.3 harder, not easier.
- **`sqlite3.Connection.backup()`** produces a consistent snapshot of a live database
  without mutating the source — which is precisely the non-negotiable "backup must not touch
  live data". This is a stdlib guarantee, not something I hand-roll.
- **The running segment excludes itself for free.** An in-progress segment is not a row yet
  — it exists only as `tasks.running_since`. So "the current running segment is not included
  until Stop is pressed" (§7.2) is a consequence of the persistence model, not special-case
  code in the backup path.
- **No ORM**: the schema is three tables and the queries are simple. SQLAlchemy would be an
  abstraction for one-off use, which the guardrails explicitly rule out.
- Transactions give the atomic auto-stop the single-active-timer rule needs.

### Why not Node

Node 20.20.2 is present and Express would also work, but it comes out behind on this spec:

- Node 20 has no stdlib SQLite (`node:sqlite` landed in Node 22), so the DB layer needs
  `better-sqlite3` — a **native module** requiring a prebuilt binary or a `node-gyp`
  toolchain. That is strictly more install risk than "already in the standard library".
- Dependency count goes from 1 to ~2 plus a native build, for no capability gain.
- Server-rendered templating in Node means picking *another* dependency (EJS/Pug); Flask
  bundles Jinja.

This is a fit judgment, not an availability one — the firewall allows both registries.

### Why no frontend framework

The only genuinely dynamic screen is the Timer. Its JS responsibilities are: tick a clock,
POST an action, re-render rows from a JSON snapshot, and listen on a `BroadcastChannel`.
That is well under 300 lines of vanilla JS. React would add a build step and a
`node_modules` tree to a one-command local tool — squarely the "overshoots the problem"
case the guardrails warn about.

---

## 3. Planned dependencies

Installed into a project-local `.venv/`, pinned in `requirements.txt`:

| Package | Source | Why |
|---------|--------|-----|
| `Flask` (3.x) | PyPI | Web framework; brings Werkzeug, Jinja2, click, itsdangerous, blinker, MarkupSafe |

Nothing else. No `apt` install is required — Python 3.11, pip, venv, and SQLite are already
in the image. No `npm` packages. No global (`-g` / system-wide) installs.

**Install batch (single command, gated on Environment-checkpoint approval):**

```bash
python3 -m venv .venv && .venv/bin/pip install Flask
```

Exact resolved versions get frozen to `requirements.txt` and recorded in §6 below.

---

## 4. Data model

Three tables mirroring the spec's logical model (§9), with SQLite `FOREIGN KEY` enforcement
on:

```
projects(id, name UNIQUE, created_at, status)
tasks(id, project_id → projects.id, name, start_time, end_time,
      total_seconds, status, running_since)
time_segments(id, task_id → tasks.id ON DELETE CASCADE,
              start_time, end_time, duration_seconds)
```

Invariants enforced server-side:

- **At most one row** application-wide has `tasks.running_since IS NOT NULL`.
- A segment row is written only on stop / auto-stop / end — never for the live segment.
- `tasks.total_seconds` is finalized only when a task is closed (§8).
- Deleting a task cascades its segments (§6.3); deleting a project is blocked while it has
  any tasks (§5.3).
- Project names are unique via a DB-level constraint, so the duplicate check cannot be
  raced past by two tabs.

---

## 5. Layout and how to run

```
run.py                  entry point — python run.py
requirements.txt        pinned dependencies
app/
  __init__.py           app factory, blueprint registration
  db.py                 connection handling + schema
  timing.py             timer business rules (single-active-timer, segments)
  views/
    timer.py            Timer page + JSON API
    projects.py         Projects page
    tasklog.py          Global + per-project task log
    backup.py           Backup page + file download
  templates/            Jinja templates, shared base with persistent nav
  static/               style.css, timer.js
data/timer.db           runtime database (gitignored, never committed)
```

**Run:**

```bash
python3 -m venv .venv          # first time only
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py        # → http://127.0.0.1:5000
```

The database is created automatically on first run. Local-only: binds `127.0.0.1`, no auth,
consistent with the spec's single-user, trusted-environment scope.

**Never committed:** `data/*.db`, `.venv/`, `__pycache__/` — enforced by `.gitignore`.

---

## 6. Installed versions

Resolved by pip and pinned in `requirements.txt`: Flask 3.1.3, Werkzeug 3.1.8, Jinja2 3.1.6,
click 8.4.2, itsdangerous 2.2.0, blinker 1.9.0, MarkupSafe 3.0.3.

| Component | Version | How obtained |
|-----------|---------|--------------|
| Python | 3.11.2 | preinstalled in devcontainer image |
| SQLite | 3.40.1 | stdlib `sqlite3`, preinstalled |
| pip | 23.0.1 | preinstalled |
| Flask | 3.1.3 | PyPI, into `.venv/` |
