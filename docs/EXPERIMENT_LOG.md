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

**When:** Start / stop / segment persistence working

**Verified:**

**About to:**

**Notes:**

Proceeding unless you object.

---

## Checkpoint: Complete

**When:** All four spec areas implemented (Timer, Projects, Task Log, Backup)

**Implemented:**

**Gaps / known issues:**

**About to:**

**Notes:**

Proceeding unless you object.

---

## Checkpoint: Verified

**When:** Smoke tests finished

| Test | Result |
|------|--------|
| Start → Stop → Start same task | |
| Start A, then start B (auto-stop) | |
| End task → appears in log | |
| Cross-tab sync | |
| Backup does not alter live data | |
| Duplicate project name rejected | |
| Delete project with tasks blocked | |

**Summary:**

**Total runtime / observations:** _(optional: build time, notable choices, loop near-misses)_

Proceeding unless you object.

---

## Ad hoc notes

_(Optional: surprises, refactors, dependency changes, push failures, user interventions)_
