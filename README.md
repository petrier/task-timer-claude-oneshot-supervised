# Task Timer - Claude Code - Greenfield One-Shot (Supervised)

- Greenfield build experiment: a coding agent builds a version of the [pre-refactored monolith version of Task Timer](https://github.com/petrier/Task-Timer-V1/tree/snapshot/monolith) from stack-agnostic, detailed functional specs, with supervised guardrails (checkpoints, safety boundaries, milestone pushes).
- The application was developed further in [Task Timer V1](https://github.com/petrier/Task-Timer-V1) (refactoring, improvements, added functionality). V1 is now closed as well.
- This greenfield one-shot build experiment gave a lot of good improvement ideas for the main app.

This repo documents **what was given to the agent** and **what the agent produced**. See Claude Code's [Comparison with the monolith](#comparison-with-the-monolith) below for how the result stacks up against the original.

In the end of README is a [list of features/improvements](#improvements-adopted-from-the-agent-build) implemented in the main app.

## Baselines

| Reference                   | Location                                                                                                                                                      | Purpose                                                                                                                                                             |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Original monolith** | [`snapshot/monolith`](https://github.com/petrier/Task-Timer-V1/tree/snapshot/monolith)                                                                       | This is the frozen pre-refactor state of the Task Timer app [`Task-Timer-V1`](https://github.com/petrier/Task-Timer-V1). The app has since been developed further. |
| **Pre-agentic spec**  | [`Starting point commit for the agentic run`](https://github.com/petrier/task-timer-claude-oneshot-supervised/tree/24de69110062388fbb2ca9e5cbc82310ed54b9ba) | Exact inputs before the agent planned or wrote application code. Also acts as a revert point.                                                                     |

The monolith snapshot is the **comparison** baseline that can be used as reference.
The pre-agentic specs and guardrails commit includes the foundation of all instructions for the agent.

## Experiment parameters

| Parameter                  | Value                                                                                                                                                                                                   |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Agent / harness**  | Claude Code (devcontainer) running Opus 5                                                                                                                                                               |
| **Run type**         | One-shot greenfield                                                                                                                                                                                     |
| **Supervision**      | Supervised, quick checkpoints with 15s pause, and two checkpoints that require confirmation from the user. (Observation: in the real run the Agent asked for confirmation on almost all of the stages.) |
| **Spec**             | All the specs are derived from monolith (`snapshot/monolith`)                                                                                                                                         |
| **Stack constraint** | None (agent chooses autonomously)                                                                                                                                                                       |
| **Environment**      | Walled devcontainer; runtimes/deps installed inside container                                                                                                                                           |

> [!IMPORTANT]
> **Reopening the devcontainer requires an SSH key that is not part of this repo.**
> During the run, the agent pushed its checkpoint commits using a deploy key scoped to this
> repository only. `.devcontainer/devcontainer.json` bind-mounts that key from
> `%USERPROFILE%\.ssh\github_container` on the host, and the container will not start if the
> file is missing. The original key has since been revoked and deleted.
> To reopen the container, either create your own key at that path (for example, a deploy key
> for your own fork), or remove that line from `mounts`. `setup-ssh.sh` skips SSH setup
> when no key is mounted. The `%USERPROFILE%\.gitconfig` mount likewise expects that file to exist.

## Agent process results, description of chosen stack, app architecture and design choices below. All contributions below by Claude Code running Opus 5.

(The [`EXPERIMENT_LOG`](docs/EXPERIMENT_LOG.md) contains detailed notes of the process)

## Architecture & Design Choices

_Appended by the agent after the Verified checkpoint. Everything above this line is the
original brief and is unmodified._

_Note added later: the sections above have since been edited for links and context; see the git history for the original brief._

### What was built

A local, single-user time tracker implementing all four areas of
`docs/FUNCTIONAL_SPEC.md`: **Timer**, **Projects**, **Task Log**, and **Backup**. It runs
as one process on `127.0.0.1:5000` with no accounts, no network services, and no cloud
dependency.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py          # → http://127.0.0.1:5000
```

### Running outside the devcontainer

_Added after the run; not agent-authored._

The devcontainer sandboxed **the agent**, not the app. There is no application Dockerfile
and no container coupling in the code — no absolute container paths, no `DEVCONTAINER`
checks, and a database path resolved relative to the repo (overridable via
`TASK_TIMER_DB`). The app runs natively with no conversion work.

```bash
git clone https://github.com/petrier/task-timer-claude-oneshot-supervised.git
cd task-timer-claude-oneshot-supervised
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python run.py          # → http://127.0.0.1:5000
```

On Windows-native Python, the venv scripts live in `.venv\Scripts\` rather than
`.venv/bin/`. Any **Python 3.9 or newer** works — that is Flask 3.1's floor, and the
application code uses no syntax newer than it. The build ran on 3.11.2 because that is what
the container image shipped.

**Your data does not travel with the clone.** `data/` is gitignored so live user data is
never committed, so a fresh clone starts with an empty database, created on first run. To
carry real time records to another machine, download a snapshot from the Backup page and
place the file at `data/timer.db` — the same file swap the spec defines as restore (§7.3).

**`.devcontainer/` is inert unless you invoke it.** Opening the folder in VS Code with the
Dev Containers extension installed produces a dismissible "Reopen in Container"
notification ("Don't Show Again" suppresses it permanently); without that extension the
directory never executes. It is kept in the repo because it is part of the experiment
record — reproducing the run conditions documented in `docs/EXPERIMENT_LOG.md` requires the
same walled environment.

**What working natively gives up.** `.devcontainer/init-firewall.sh` restricts outbound
network to an allowlist, and the workspace bind-mount confines the agent's filesystem reach
to `/workspace`. Together those are what make a high-autonomy agent run safe. Outside the
container an agent has the same reach the user does. That is a fair trade for supervised,
per-command-approved work; it is not one for unattended runs.

### Stack, and why

| Layer         | Choice                                                            |
| ------------- | ----------------------------------------------------------------- |
| Runtime       | Python 3.9+ (3.11.2 in the build environment)                     |
| Web framework | Flask 3.1.3 — the **only** third-party runtime dependency  |
| Database      | SQLite via the standard-library `sqlite3` module                |
| Views         | Server-rendered Jinja templates                                   |
| Timer client  | ~250 lines of vanilla JS; no framework, no bundler, no build step |

The stack was chosen autonomously (the brief fixed nothing). The reasoning, including why
Node was considered and set aside, is in `docs/STACK.md`; the short version is that the
spec's shape — multi-page navigation, query-param sorting, confirmation flows, flash
feedback, redirect-on-missing-project — is what a server-rendered app is smallest at, and
that SQLite makes the spec's backup and restore rules true almost by construction.

### The decision everything else follows from

The spec's hardest requirement is not any individual screen. It is that **timer state must
be server-side truth**:

- at most one task may run _across the entire application_ (§2.4)
- starting a task auto-stops whatever was running and saves its segment (§4.2, §4.7)
- a task still marked running survives a page reload and resumes with a live clock (§4.9)
- changes in one tab appear in others (§4.8)

None of that can live in a browser tab. So the server owns the timer, and the browser is a
renderer. Three consequences shaped the code:

**1. The in-progress segment is deliberately not a row.** While a task runs, its elapsed
time exists only as `tasks.running_since`. A `time_segments` row is written _only_ on Stop,
auto-stop, or End. This single choice satisfies several spec rules at once: time is
persisted per segment rather than continuously (§2.4), a running task can be restored after
a refresh because `running_since` outlived the tab (§4.9), and a backup taken mid-run
excludes the live segment (§7.2) without the backup code containing any special case for it.

**2. Single-active-timer is enforced by the database, not by application code.** `tasks`
carries a virtual generated column that is `1` exactly when `running_since IS NOT NULL`,
with a unique index over it. Since SQLite treats `NULL`s as distinct, any number of stopped
tasks coexist while a _second_ running task is rejected by the storage engine itself. A bug
in the Python layer cannot produce two running timers. Start/stop/auto-stop additionally run
inside a `BEGIN IMMEDIATE` transaction, so two rapid starts serialize instead of racing.

**3. Clocks are drawn from server time.** `/api/state` returns `server_now`; the client
measures its offset and renders elapsed time from that. A skewed browser clock therefore
cannot make the displayed time disagree with what was persisted.

### Key files

| Path                      | Role                                                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `run.py`                | Entry point; binds loopback only                                                                               |
| `app/__init__.py`       | App factory, blueprint registration, Jinja filters                                                             |
| `app/db.py`             | Connection handling and schema, including the single-running-task index                                        |
| `app/timing.py`         | **All** timer business rules — start/resume, stop, auto-stop, end, deletion guards, duration formatting |
| `app/views/timer.py`    | Timer page and its JSON API                                                                                    |
| `app/views/projects.py` | Project list, creation, delete-when-empty                                                                      |
| `app/views/tasklog.py`  | Global and per-project logs, task deletion                                                                     |
| `app/views/backup.py`   | Consistent snapshot download                                                                                   |
| `app/static/timer.js`   | Timer client: rows, clocks, cross-tab sync                                                                     |
| `data/timer.db`         | Runtime database (gitignored; never committed)                                                                 |

Every rule that changes state over time lives in `app/timing.py` rather than being spread
across views, so the invariants can be read in one place.

### Notable decisions and trade-offs

- **Mutations return the full timer state.** Each of `/api/start|stop|end` responds with a
  complete snapshot that the client applies wholesale, rather than patching local state.
  Slightly more data per request, in exchange for a client that cannot drift out of sync.
- **Cross-tab sync is layered.** A `BroadcastChannel` gives instant propagation between
  tabs, a 5-second poll is the backstop if it is unavailable, and `visibilitychange`
  refreshes a tab returning from the background. The poll alone would satisfy the spec; the
  channel is what makes it feel immediate.
- **Backup is the database file itself.** `sqlite3.Connection.backup()` snapshots a live
  database without writing to the source, which is what makes "download must not modify
  live data" a property of the standard library rather than of my code. It also makes the
  spec's manual restore (§7.3) literally a file swap. The trade-off is that the backup is
  binary rather than human-readable JSON.
- **Timestamps are stored UTC at full precision, displayed local to the second.** An early
  version truncated stored timestamps to whole seconds; verification caught that this
  computed each segment from two rounded endpoints, so a 2.2-second segment could be saved
  as 3 seconds. Durations are now floored once, at the point of measurement, which also
  matches the clock the user was watching when they pressed Stop.
- **Project names are unique case-insensitively**, enforced by a database index rather than
  a read-then-write check, so two tabs submitting the same name cannot both succeed. Task
  reuse (same project + same name + still open) matches case-insensitively for the same
  reason.
- **Removing a timer row hides it for that view only.** The hidden set is kept in memory,
  not persisted, so a reload restores every open task — which is what §4.9 asks for.
- **No ORM and no frontend framework.** Three tables and one dynamic screen did not justify
  either; both would have added abstraction without removing work.

### Verification

Verified by driving a real HTTP server against isolated databases — 54 checks, all passing:
19 on core timer behavior, 28 across Projects / Task Log / Backup, and the guardrails'
7-step verification list. Results are recorded in `docs/EXPERIMENT_LOG.md`.

One item could not be fully exercised: the **in-browser** half of cross-tab sync
(`BroadcastChannel` delivery, `visibilitychange`, the repainting clock). No browser is
installed in the devcontainer and adding one would have required a new dependency approval.
The server-side half is verified — two independent clients each observe the other's
start/stop — and the browser events trigger the same `refresh()` path that the verified
polling path uses. Confirming it end to end needs a manual two-tab check in a browser.

### Scope

Deliberately not built, per the spec's out-of-scope list: authentication, multi-user
support, cloud sync, reporting or export beyond raw backup, editing recorded times, and
production hardening for network exposure. The app assumes a trusted single-user machine.

## Comparison with the monolith

_Added after the run; not agent-authored._

Full writeup in [`docs/COMPARISON.md`](docs/COMPARISON.md). Short version: of the three axes
proposed for a fair comparison (not modularity — see that doc for why), only one actually
differs. The monolith enforces "at most one running task" in application code, re-checked on
every start call; this build enforces it with a unique index over a database-generated column,
so a second running task is rejected by SQLite itself rather than relying on every code path
remembering to check. That makes it more robust in one specific, narrow sense: a future
regression that skips the check fails loudly here instead of silently corrupting state. The
other two axes — how elapsed time is persisted, and what a backup actually is — converged on
the same design in both codebases and are not evidence of anything.

---

(Description below is a note from the iterative human/agent main app development, and not written by the Claude Code harness.)

## Improvements adopted from the agent build

Kept the monolith’s stack and UX, but pulled over **invariants and data-layer patterns** from the greenfield build, not its file layout.

* **Single active timer:** still auto-stop in app code, plus SQLite `running_flag` **unique index** so a missed code path fails loudly instead of allowing two runners.
* **Timer rules in one module**: start/stop/end, segments, auto-stop, **stop-other-first** ordering and `BEGIN IMMEDIATE` transactions.
* **Stronger SQLite setup:** `foreign_keys=ON`, **WAL**, request-scoped connections, `ON DELETE CASCADE` on time entries, **case-insensitive** project names and task resume.
* **Schema designed upfront:** final v2 schema (incl. `running_since`, `running_flag`) instead of incremental `ALTER TABLE` migrations.
* **Small robustness fixes:** **end task** saves a running segment server-side before totaling; task delete is a single `DELETE` (CASCADE handles entries).

**Not adopted:** Flask blueprints/app factory, table renames (`time_segments`), dependency pinning, or a full restructure.


## License

Copyright © 2026 Petri Ilmari Hoffrén (formerly Ruikka). All rights reserved.

The source is public for viewing only. Beyond what GitHub's Terms of Service allow (viewing and forking on GitHub), no permission is granted to use, copy, modify, or distribute it.
