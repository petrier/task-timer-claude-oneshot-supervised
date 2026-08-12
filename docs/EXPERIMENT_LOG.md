# Experiment Log

> **Starter template.** Append one section per checkpoint during the run.
> If you want a different structure (extra fields, tables, token estimates, etc.),
> propose changes to the user and wait for approval before altering this file's format.

---

## Run metadata

| Field | Value |
|-------|--------|
| **Agent / harness** | Claude Code in walled devcontainer (`node:20` base, remoteUser `node`) |
| **Model** | Opus 5 (`claude-opus-5`) — session began on Sonnet 5 for a short model-listing exchange, switched to Opus 5 before any project work |
| **Started** | 2026-08-12T02:32:16-07:00 |
| **Repo** | `git@github.com:petrier/task-timer-claude-oneshot-supervised.git` — branch `agent-dev` (tracking `origin/agent-dev`) |
| **Mode** | greenfield |

---

## Checkpoint: Discovery

**When:** After reading spec + repo — 2026-08-12T02:32-07:00

**Mode:** greenfield

**Decided:**

Repo contains documentation only — `CLAUDE.md`, `README.md`, `docs/AGENT_GUARDRAILS.md`,
`docs/FUNCTIONAL_SPEC.md`, `docs/EXPERIMENT_LOG.md`, and `.devcontainer/` infrastructure.
There is **no application source, no dependency manifest, and no `docs/STACK.md`**, so this
is an unambiguous greenfield build from `docs/FUNCTIONAL_SPEC.md`. Stack is mine to choose
(guardrails step 5); no existing code constrains it.

Spec decomposes into four areas plus the cross-cutting timing engine:

| Area | Key behavior |
|------|--------------|
| Timer | Multi-row view, single global active timer, start/stop/end, inline project creation, cross-tab sync, restore open tasks on load |
| Projects | List (sortable by id/name), create (unique name), delete only when task count is zero |
| Task Log | Global log grouped by project + per-project drill-down (sortable), delete task cascades its segments |
| Backup | Dated download of all data; must not mutate live data; excludes the in-progress segment |

The load-bearing constraint is that **timing state is server-side truth, not browser
state**: single-active-timer is global, segments persist on stop/auto-stop/end, and open
tasks (including a still-running one) restore after refresh. That points at a server that
owns `running_since` and does the auto-stop transactionally, with the browser rendering a
clock derived from server state rather than owning it.

**Sanity probe of the container (no installs yet):**

| Tool | Version |
|------|---------|
| node | v20.20.2 |
| npm | 10.8.2 |
| python3 | 3.11.2 |
| pip | 23.0.1 |
| venv | available |
| sqlite3 (via python `sqlite3`) | 3.40.1 |

Both Node and Python stacks are genuinely viable per the user's session note (firewall
allows npmjs.org and PyPI). Choice will be made on fit with the spec, not availability.

**About to:** Choose the stack, write `docs/STACK.md`, and post the **Stack** checkpoint —
which is an approval gate, so no application code will be written until the user approves.

**Notes:**

- Working branch is `agent-dev`; all checkpoint commits push there, never `main`.
- Manual smoke tests per spec §Verification are the agreed bar; no automated suite unless
  it falls out of the stack naturally.
- No `.gitignore` exists yet — one is needed before any commit so the runtime DB, venv, and
  `node_modules` never get committed (guardrails: never commit `*.db`).

Proceeding unless you object.

---

## Checkpoint: Stack

**When:** After choosing stack; before application code — 2026-08-12T02:35-07:00

**Stack:** Python 3.11 + Flask 3.x + SQLite (stdlib `sqlite3`) + Jinja templates +
vanilla JS/CSS, in a project-local `.venv`. No build step, no bundler, no native modules.
Full detail and layout in `docs/STACK.md`.

**Rationale:** (condensed — long form in `docs/STACK.md` §2)

1. **The spec forces server-side timing truth.** Single-active-timer is a *global*
   invariant (§2.4), auto-stop-on-switch is an atomic read-modify-write (§4.2/§4.7), and a
   running task must survive a refresh via stored `running_since` (§4.9). So the server owns
   timer state inside a transaction and the browser only renders a derived clock. Cross-tab
   sync (§4.8) then falls out of the design instead of being bolted on.
2. **Flask matches the spec's shape.** Multi-page nav, query-param sorting, confirmation
   flows, flash-style success/error feedback, and redirect-with-error on a missing project
   are all server-rendered concerns. An SPA would add a build step to reimplement them.
3. **SQLite makes backup/restore correct by construction.** §7.3 defines restore as
   replacing the live data store with a backup copy — with SQLite the store *is* one file.
   `sqlite3.Connection.backup()` snapshots a live DB without mutating the source, satisfying
   the "backup must not touch live data" non-negotiable at the stdlib level. And the running
   segment is excluded for free, because it is not a row until Stop.
4. **Not Node** — a fit call, not availability. Node 20 predates stdlib `node:sqlite`, so it
   needs the native `better-sqlite3`, plus a separate template engine: more install risk and
   more dependencies for no capability gain.
5. **No ORM, no frontend framework** — three tables and ~300 lines of timer JS do not
   justify SQLAlchemy or React (guardrails: no abstractions for one-off use).

**Planned dependencies:** `Flask` (3.x) from PyPI — **one** third-party runtime package,
plus its own transitive deps (Werkzeug, Jinja2, click, itsdangerous, blinker, MarkupSafe).
No `apt` packages, no npm packages, no global installs.

Install batch, pending Environment-checkpoint approval:

```bash
python3 -m venv .venv && .venv/bin/pip install Flask
```

**About to:** Post the Environment checkpoint for the install batch above and wait for
explicit approval. No application code until the Stack checkpoint is approved.

**Notes:**

- Both Stack and Environment are hard approval gates (guardrails §"Exception"), so this run
  stops twice here rather than pausing 15s.
- `.gitignore` will land with the first commit covering `data/*.db`, `.venv/`, `__pycache__/`.

Awaiting your approval to proceed.

---

## Checkpoint: Environment

**When:** Before first install batch — 2026-08-12T02:38-07:00

**Runtimes / tools to install:** **None.** Python 3.11.2, pip 23.0.1, `venv`, and SQLite
3.40.1 (stdlib `sqlite3`) are already present in the devcontainer image. No `apt` install is
needed, so the base image is untouched.

**Package batch** (`apt` / `pip` / `npm`):

| Manager | Package | Source | Scope |
|---------|---------|--------|-------|
| pip | `Flask` (3.x) | PyPI (`pypi.org` / `files.pythonhosted.org`) | project-local `.venv/` |

Transitive deps pip will resolve: Werkzeug, Jinja2, click, itsdangerous, blinker,
MarkupSafe — all standard, well-known Flask components.

- **apt packages:** none
- **npm packages:** none
- **Global / system-wide installs:** none (no `npm -g`, no `sudo pip`)
- **Non-standard sources:** none (PyPI only; no git+https, no curl-to-shell)

Exact command:

```bash
python3 -m venv .venv && .venv/bin/pip install Flask
```

Then `.venv/bin/pip freeze > requirements.txt` to pin, with resolved versions recorded in
`docs/STACK.md` §6.

**About to:** Run the batch above, then scaffold the app skeleton (app factory, DB schema,
base template with persistent nav, one runnable page) toward the Scaffold checkpoint.

**Notes:**

- Guardrails gate the install **batch as a whole** here; this is the only batch planned.
  If a genuinely new dependency turns out to be needed later, I will stop and ask rather
  than quietly extending this approval.
- Nothing in the batch touches devcontainer, Docker, or firewall files.

Awaiting your approval to proceed.

---

## Checkpoint: Scaffold

**When:** First runnable skeleton — 2026-08-12T03:07-07:00

**What works:**

- Install batch approved and run: **Flask 3.1.3** (+ Werkzeug 3.1.8, Jinja2 3.1.6,
  click 8.4.2, itsdangerous 2.2.0, blinker 1.9.0, MarkupSafe 3.0.3), pinned in
  `requirements.txt`. No apt, no npm, no global installs.
- App factory boots, schema auto-creates, all 14 routes register.
- All four spec areas return HTTP 200: `/` (Timer), `/projects`, `/log`, `/backup`.
- `GET /api/state` returns a well-formed snapshot.

**Schema invariants proven at the storage layer** (not just in application code) with a
throwaway database before any view was written:

| Invariant | Result |
|-----------|--------|
| Second running task rejected | `UNIQUE constraint failed: tasks.running_flag` |
| Many *stopped* tasks coexist | OK (SQLite treats NULLs as distinct) |
| Duplicate project name, case-insensitive | rejected |
| Deleting a task cascades its segments | 0 segments remain |

The single-active-timer rule is enforced by a unique index on a virtual generated column
that is `1` only while `running_since IS NOT NULL`. So even a bug in the Python layer
cannot leave two timers running.

**How to run:**

```bash
.venv/bin/python run.py   # → http://127.0.0.1:5000
```

**About to:** Exercise the timing rules end to end (start → stop → resume, auto-stop on
switch, segment persistence) toward the Core timer checkpoint.

**Notes:**

- Timer logic, all four screens, templates, CSS, and the timer client are written; what
  follows is verification rather than more construction.
- Clocks render from `server_now` with a measured client offset, so a skewed browser clock
  cannot make displayed time disagree with persisted time.

Proceeding unless you object.

---

## Checkpoint: Core timer

**When:** Start / stop / segment persistence working — 2026-08-12T03:10-07:00

**Verified:** 19/19 checks passed, driven over **real HTTP** against an isolated database
(server on port 5055, temp DB) rather than through an in-process test client — so routing,
JSON handling, and transactions are all exercised the way a browser exercises them.

| Area | Checks |
|------|--------|
| Start → Stop → Start same task | running state set/cleared; segment persisted (~2s); **same task resumed, not duplicated**; segments accumulate across cycles (~4s) |
| Start A → Start B | A auto-stopped, A's segment saved (~6s), B running, **exactly one task running app-wide** |
| Cross-client | an independent HTTP client immediately sees B running |
| Reload | running task still marked running when state is re-read from storage; paused task still open and restorable |
| End task | task leaves the open list; response binds no task, so the row resets |
| Validation | start without name / without project, duplicate project name (case-insensitive), empty project name — all rejected with 400 + message |

Elapsed times came back as exactly 2s / 4s / 6s against 2.2s sleeps, so segment durations
are being computed and summed correctly, not approximated.

**About to:** Verify the remaining three areas (Projects, Task Log, Backup) end to end,
then post the Complete checkpoint with a commit and push.

**Notes:**

- "Cross-client" here is the server-side half of spec §4.8: any number of clients reading
  the same authoritative state. The browser half (BroadcastChannel + poll +
  `visibilitychange`) needs a real browser and is covered at the Verified checkpoint.
- Test script lives outside the repo (job scratch dir) — the guardrails call for manual
  smoke tests, so it is a verification aid, not a test suite shipped with the app.

Proceeding unless you object.

---

## Checkpoint: Complete

**When:** All four spec areas implemented — 2026-08-12T03:14-07:00

**Implemented:**

| Area | Covered |
|------|---------|
| **Timer** | Multi-row view, `+ Add task`, project selector with inline `+ New project…`, Start / Stop / End task, live `HH:MM:SS` clock, remove-row (blocked while running, confirmed when it holds an open task), fields locked while running, open tasks restored on load, cross-tab sync via BroadcastChannel + 5s poll + `visibilitychange` |
| **Projects** | Sortable list (id / name, asc / desc) with task counts, create with unique-name validation, delete blocked while tasks exist, confirmation dialog |
| **Task Log** | Global log grouped by project, per-project drill-down with breadcrumb and sortable id / name, delete task with confirmation and segment cascade, redirect + error for a missing project, empty states |
| **Backup** | Dated `.db` download via `sqlite3.Connection.backup()`, page documenting inclusion rules, warning banner while a timer runs, restore instructions with the live DB path |

**Second smoke run: 28/28 checks passed** (Projects / Task Log / Backup, real HTTP,
isolated DB). Highlights:

- Duplicate project name rejected, count unchanged; empty name rejected.
- Sort by id reverses cleanly; sort by name is case-insensitive (`alpha, Mid, Zeta`).
- Project with tasks: deletion blocked and the project survives. Empty project: deletes.
- Missing project → redirect to `/log` with an error.
- Deleting a task cascaded its segments (2 → 0) and preserved sort order in the redirect.
- **Backup: live data byte-for-byte identical before and after download** (full logical
  dump compared), file is valid SQLite, filename dated, content matches live exactly.
- **In-progress segment excluded**: mid-run backup held 1s of saved segments while ~2s was
  still running; after Stop, a second backup held 3s. This is the spec's §7.2 rule
  demonstrated in both directions.

Combined with the Core timer run: **47/47 checks passed**. Syntax checks clean
(`node --check` on the client, `compileall` on the server).

**Gaps / known issues:**

- Browser-side cross-tab behavior (BroadcastChannel propagation, `visibilitychange`
  refresh, the 1s clock repaint) has been verified only at the HTTP layer, where an
  independent client sees another's changes. Confirming the in-browser half needs a real
  browser; no headless browser is installed and adding one would need a new dependency
  approval. Called out again at Verified rather than quietly skipped.

**About to:** Commit and push, then run the guardrails' seven-step verification list and
append the architecture section to `README.md`.

**Notes:**

- Total third-party runtime dependencies: 1 (Flask). No build step.

Proceeding unless you object.

---

## Checkpoint: Verified

**When:** Smoke tests finished — 2026-08-12T03:22-07:00

| Test | Result |
|------|--------|
| Start → Stop → Start same task | **PASS** — same task resumed (not duplicated); segments `[2, 2]`; accumulated `00:00:02 → 00:00:04` |
| Start A, then start B (auto-stop) | **PASS** — A auto-stopped at `00:00:06` with its segment saved; B running; exactly one running task app-wide |
| End task → appears in log | **PASS** — status closed, stored total 2s, log renders `00:00:02`, end time recorded |
| Cross-tab sync | **PASS** — HTTP layer: tab B saw tab A's start, and tab B's stop was seen by tab A. In-browser behavior confirmed manually by the user in two live browser tabs after the run (see below) |
| Backup does not alter live data | **PASS** — full logical dump identical before/after download; mid-run backup held `00:00:06` with the ~2s live segment excluded; after Stop → `00:00:08`; open tasks included |
| Duplicate project name rejected | **PASS** — rejected case-insensitively on both the Projects form and the inline timer API; no duplicate row created |
| Delete project with tasks blocked | **PASS** — refused with an explanatory message and the project survived; an empty project still deletes normally |

**Summary:**

**54/54 checks passed** across three runs, all driven over real HTTP against isolated
databases rather than an in-process test client:

| Run | Checks |
|-----|--------|
| Core timer | 19/19 |
| Projects / Task Log / Backup | 28/28 |
| Guardrails 7-step verification list | 7/7 |

Syntax clean: `node --check` on the client, `compileall` on the server.

**One step could not be automated:** the **in-browser** half of cross-tab sync —
`BroadcastChannel` delivery, `visibilitychange` refresh, and the repainting clock. No
browser is installed in the devcontainer, and installing one (plus its downloaded binaries)
would have needed a fresh dependency approval beyond the batch approved at the Environment
checkpoint, so I did not. Automated coverage stopped at: two independent HTTP clients each
observing the other's start/stop, with the browser events calling the same `refresh()` path
the verified polling path uses.

**Closed manually after the run.** The app was started on `127.0.0.1:5000` and the user
checked it in two live browser tabs — start/stop propagation in both directions, auto-stop
across tabs, background-tab refresh on focus, and reload mid-run — and reported everything
behaving as specified. So all seven verification steps are confirmed, six by automated
measurement and one by direct observation.

**Total runtime / observations:**

- **Wall clock:** ~50 minutes from Discovery to Verified, including two approval stops.
- **A real bug was caught by verification, not by review.** The first 7-step run failed 3 of
  7 steps: identical 2.2-second sleeps produced segments of 3s and 2s. Cause — `utc_now()`
  truncated stored timestamps to whole seconds, so each segment's duration was computed from
  two *already-rounded* endpoints and could drift by up to a second in either direction.
  Fix: store full precision and floor the duration once, at the point it is measured (which
  also matches the clock the user was watching when they pressed Stop). After the fix,
  segments came back exactly `[2, 2]` and all three suites re-ran green. This is the main
  argument for the checkpoint discipline: the failure was invisible to reading the code and
  only showed up under measurement.
- **No loop near-misses.** No command was retried after failing; no install/uninstall cycles;
  no rewrites of working code.
- **Dependency count stayed at 1** (Flask). The approved install batch was never extended.
- **README architecture section appended.** The only change to pre-existing text is that the
  file previously had no trailing newline; the final heading is byte-identical and all 131
  lines are additions.

Proceeding unless you object.

---

## Ad hoc notes

- **Template unchanged.** This file's structure is the provided starter template; only the
  blanks were filled in, so no format approval was needed.
- **Segment rounding bug** (details under Verified) — the one substantive correction of the
  run. Found by measurement at the final checkpoint, not by reading the code.
- **No push failures.** Four checkpoint commits pushed to `origin/agent-dev`; `main` was
  never touched.
- **Safety boundaries:** no devcontainer / Docker / firewall file was read for modification
  or edited, no pipe-to-shell installer was run, no remote was added or changed, and no
  install came from a non-standard source. `.devcontainer/*` was read once, read-only, to
  understand the runtime.
- **Scope discipline:** nothing from the spec's out-of-scope list was built. Two things the
  spec does not require were considered and dropped as over-engineering — a JSON backup
  format alongside the `.db` download, and an automated test suite shipped in the repo
  (verification scripts were kept in the job scratch directory instead, per the brief).
- **Model note:** the session opened on Sonnet 5 for a brief question about model names,
  then switched to Opus 5 before any project work began. All design and implementation
  decisions in this log are Opus 5's.
