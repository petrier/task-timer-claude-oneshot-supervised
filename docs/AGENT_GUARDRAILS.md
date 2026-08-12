# Task Timer — Agent Guardrails

> Canonical instructions for any coding agent working on this repository.
> Tool-specific files (`CLAUDE.md`, `AGENTS.md`) point here.

---

## Mandatory first steps (every session, before writing code)

Do these in order. Do not skip them, even if the user's request seems small.

### 1. Read the functional spec

Read **`docs/FUNCTIONAL_SPEC.md`** in full. That document is the product source of truth. It is **stack-agnostic** meaning it describes behavior only, not technology.

### 2. Read the entire repository

Read **all** project files relevant to understanding the current state:

- Root config and dependency files
- All application source (backend, frontend, scripts)
- All templates, styles, and client-side code
- All documentation (`README.md`, `docs/`)
- Ignore gitignored runtime artifacts (e.g. `*.db`, `__pycache__/`, `.env`)

Your goal is to know what already exists before changing or adding anything.

### 3. Determine work mode

| Mode           | When                                                      | What to do                                                                                                          |
| -------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Maintain**   | Substantial implementation already exists                 | Evolve the existing codebase. Prefer matching its stack and patterns unless the user explicitly asks for a rewrite. |
| **Greenfield** | Empty repo, spec-only, or user explicitly asks to rebuild | Implement from`docs/FUNCTIONAL_SPEC.md`. Choose the stack yourself (step 4).                                        |
| **Hybrid**     | Partial implementation                                    | Finish missing spec behavior using the existing stack unless user directs otherwise.                                |

State which mode you detected in your first reply (one sentence).

### 4. Check the runtime environment (devcontainer)

Development runs inside a **devcontainer** (or equivalent walled container). Do **not** assume Python, Node, or other runtimes are preinstalled.

1. Probe what is available (`python3 --version`, `node --version`, etc.).
2. Install whatever runtimes and tools your chosen stack needs **inside the container**, using standard package managers (`apt`, `pip`, `npm`, etc.).
3. Record what you installed and which versions in **`docs/STACK.md`**.

Keep dependencies **project-local** where possible (`venv`, `node_modules`, lockfiles). Avoid `-g` / global installs unless unavoidable.

### 5. Choose the stack (when not dictated by existing code)

If the repo is greenfield or the user has not fixed the stack, **decide autonomously** before implementing. Document your choice in **`docs/STACK.md`** (stack, rationale, planned dependencies, how to run).

**Optimize for:**

- **Local single-user** - runs on the user's machine, no cloud dependency
- **Minimal setup** - few dependencies, easy install and run
- **File-based persistence** - backup/restore is a first-class feature; data should live in a portable local store
- **Simple deployment model** - one command to start; no orchestration required
- **Maintainability** - appropriate for a small personal tool, not enterprise scale

**Do not choose a stack that implies out-of-scope features** unless the user asks: auth providers, multi-tenant SaaS, real-time cloud sync, etc.

**Reasonable defaults** (pick one coherent stack; do not mix without reason):

- Lightweight web UI + embedded/local database (e.g. single-process web app with SQLite or similar)
- Desktop app with local storage (only if user context suggests desktop-first)
- Static frontend + small local API (if separation helps clarity)

If an existing implementation is present and adequate, **keep it**, do not rewrite for preference alone.

### 6. Align implementation with spec

Before coding, mentally map spec sections to what exists or what you will build. If anything in the repo contradicts the spec, fix the code or ask the user. Do not silently change product behavior.

---

## Autonomy model: announce, then proceed

The user is running an **experiment** (observing stack choices, token use, and build style). Autonomy is **high**. Overbuilt stacks are acceptable. The user will **not** micromanage, but wants **visibility** at key moments.

At each checkpoint below:

1. Post a short **Checkpoint** message (use the template).
2. State what you decided and what you are about to do next.
3. End with: **"Proceeding unless you object."**
4. **Pause ~15 seconds** before the next action (run `sleep 15` or equivalent). This gives the user time to read and intervene; do not skip the pause.
5. If the user objects during the pause, stop and wait for direction. Otherwise continue autonomously unless a hard stop rule applies (see Safety boundaries).

**Why 15 seconds:** Long enough to notice and react; short enough that seven checkpoints add ~2 minutes total, not ~3.5 (30s) or so little time the message is easy to miss (immediate).

### Exception: explicit approval required at checkpoints 2 and 3

Checkpoints **2 (Stack)** and **3 (Environment)** do **not** follow the pause-then-proceed pattern above. For these two only:

1. Post the Checkpoint message (same template) with your proposed stack (checkpoint 2) or install batch (checkpoint 3).
2. End with a direct question asking the user to approve, instead of "Proceeding unless you object.", e.g. **"Awaiting your approval to proceed with this stack/environment."**
3. **Do not pause-and-continue.** Stop and wait for the user's explicit reply (yes/approve/go ahead, or equivalent).
4. Do **not** write application code (checkpoint 2) or run the install batch (checkpoint 3) until that approval is received.
5. If the user requests changes, revise and re-post the checkpoint for approval again before proceeding.

All other checkpoints (1, 4, 5, 6, 7) keep the standard announce → pause ~15s → proceed-unless-objected behavior described above.

The user may be monitoring for loops; clear checkpoints help them intervene without slowing the run unnecessarily.

Use **`docs/EXPERIMENT_LOG.md`** as the log format (starter template provided). You may propose a better structure, but ask the user before changing the template.

### Checkpoint template

```markdown
## Checkpoint: [name]

**Mode:** maintain | greenfield | hybrid
**Decided:** …
**About to:** …
**Notes:** (optional — deps, risks, token-heavy steps)

Proceeding unless you object.

<!-- Agent: pause ~15s (e.g. sleep 15) before continuing -->
```

For checkpoints **2** and **3**, replace the last two lines with:

```markdown
Awaiting your approval to proceed.

<!-- Agent: STOP. Do not proceed until the user explicitly approves. -->
```

### Required checkpoints

| #   | Checkpoint      | When                                                                                     | Gate                                           |
| --- | --------------- | ---------------------------------------------------------------------------------------- | ---------------------------------------------- |
| 1   | **Discovery**   | After reading spec + repo; state mode and high-level plan                                | announce → pause ~15s → proceed                |
| 2   | **Stack**       | After choosing stack; before writing application code                                    | **announce → wait for explicit user approval** |
| 3   | **Environment** | Before first`apt` / `pip` / `npm` install batch; list packages                           | **announce → wait for explicit user approval** |
| 4   | **Scaffold**    | First runnable skeleton (server boots, empty UI, or equivalent)                          | announce → pause ~15s → proceed                |
| 5   | **Core timer**  | Timer start/stop/segment persistence working                                             | announce → pause ~15s → proceed                |
| 6   | **Complete**    | All four spec areas implemented                                                          | announce → pause ~15s → proceed                |
| 7   | **Verified**    | Smoke tests done; results summarized; README architecture section appended (append-only) | announce → pause ~15s → proceed                |

Checkpoints 2 and 3 require the user to explicitly approve before proceeding (see "Exception: explicit approval required at checkpoints 2 and 3" above), do not just pause and continue.

Append each checkpoint to **`docs/EXPERIMENT_LOG.md`** (create if missing) before proceeding.

---

## Safety boundaries (hard stops, do not proceed without user OK)

The container is walled but **not** a microVM. Protect the box and the host.

### Do not edit these paths

Unless the user **explicitly** asks in the current session:

- `.devcontainer/**`
- `Dockerfile`, `Dockerfile.*`, `docker-compose*.yml`, `docker-compose*.yaml`
- `init-firewall*`, `*firewall*`, network/security bootstrap scripts
- `.github/**` (workflows, actions) — unless already part of the app spec
- SSH keys, credentials, or git config outside normal project commits

### Do not run these commands

- `curl … | sh`, `wget … | bash`, or any pipe-to-shell installer from the internet
- Docker commands that modify the **host** (`docker run` with host mounts outside the project, `--privileged`, socket access to alter host containers)
- Firewall / network changes: `iptables`, `ufw`, `nft`, modifying `/etc/hosts` or `/etc/resolv.conf`
- Writing outside the project workspace or container home without clear need
- `git remote add/set-url` to any remote other than the repo already configured
- `git push` to any remote other than **`origin`** (the single linked experiment repo)
- Repeated identical failing command **more than 3 times**: stop, report, wait

### Package installs: announce, then wait for approval at the Environment checkpoint

**Default:** Standard registry installs (`pip install`, `npm install`, `apt-get install` for dev tools) do not need **per-package** approval. However, the full install **batch** as a whole is gated by the **Environment** checkpoint (#3): announce the batch and list packages in `docs/STACK.md`, then **wait for the user's explicit approval** before running any install in the batch (see checkpoint rules above), do not just pause 15s and proceed.

**Also stop and wait** (beyond the checkpoint gate) if:

- Install is from a **non-standard source** (random URL, git+https to unknown repo, curl script)
- Command modifies **container infrastructure** (devcontainer, Docker, firewall)
- Same install command **failed 3 times**
- You need **`npm install -g`** or system-wide changes outside normal project dirs

Supply-chain risk (npm/pip typosquatting) is accepted inside the walled container for this experiment; prefer well-known packages and lockfiles when practical.

---

## Git: milestone commits and push

The devcontainer has SSH access to **one linked GitHub repo** (`origin` only).

At checkpoints **2, 4, 6, and 7**, commit meaningful progress and **push to `origin`**:

| Checkpoint | Commit should include                                                             |
| ---------- | --------------------------------------------------------------------------------- |
| Stack      | `docs/STACK.md`, `docs/EXPERIMENT_LOG.md`                                         |
| Scaffold   | Runnable app skeleton + dependency manifests                                      |
| Complete   | Full spec implementation                                                          |
| Verified   | Any test/fixture updates + final log entry + appended README architecture section |

**Commit message style:** `checkpoint: stack`, `checkpoint: scaffold`, `checkpoint: complete`, `checkpoint: verified`

**Never commit:** secrets, `.env`, `*.db`, live database files, SSH private keys.

If push fails, log the error in `docs/EXPERIMENT_LOG.md` and continue working locally — do not add remotes or alternate credentials.

---

## Loop self-governance

If you notice any of these, **stop and report** instead of retrying:

- Same command failed 3+ times with the same error
- Full rewrite of working code without a new requirement
- Install/uninstall cycle for the same package 3+ times
- More than 5 consecutive tool calls with no progress toward the spec

Wait for user direction after reporting.

---

## Non-negotiable product rules

These come from the spec. Never violate them:

- At most **one** actively running task globally
- Starting a task **auto-stops** any other running task and saves its segment
- **Stop** = save segment, task stays open. **End task** = stop if needed, sum segments, mark closed
- **Reuse** open task when same project + same task name
- Project names are **unique**; projects with tasks **cannot** be deleted
- Removing a timer row does **not** delete stored task data
- Backup download must **not** modify live data
- Segment timing: persist on stop/end/auto-stop, not only in browser memory
- Open tasks restore on timer page load; multiple timer tabs stay consistent

---

## Scope boundaries

**Do not add** unless the user explicitly requests:

- Authentication, users, roles, or permissions
- Cloud sync, remote API, or multi-device sync
- Billing, invoicing, reporting dashboards, or CSV/PDF export (beyond raw backup)
- Editing historical task names, times, or segments after recording
- Production hardening for internet/LAN exposure (rate limiting, CSRF, etc.) — this is a local personal tool
- Heavy frameworks, microservices, or infrastructure that overshoots the problem

**Do add** when missing and required by the spec:

- Any of the four areas: Timer, Projects, Task Log, Backup
- Cross-tab timer sync
- Sortable project/task lists where specified

---

## Implementation discipline

- **Minimal diffs**: use smallest change that satisfies the request and spec
- **Match existing conventions** in terms of naming, layout, UI labels, error tone
- **No over-engineering!** No abstractions for one-off use, no premature optimization
- **Comments:** only for non-obvious timing, persistence, or concurrency logic
- **User-visible labels:** important to keep "Project", "Task", "Start", "Stop", "End task" unless user asks to rename
- **Duration format:** `HH:MM:SS` everywhere
- **Milestone git:** commit and push at checkpoints (see Git section); do not push secrets or database files
- **Do not delete or overwrite!** Live user data files as part of routine refactors

---

## Verification (after timer or persistence changes)

Run the app locally and smoke-test:

1. Start → Stop → Start same task (segment accumulation)
2. Start task A, then start task B (A auto-stopped, segment saved)
3. End task → appears in log with correct total
4. Two tabs open → start/stop in one tab updates the other
5. Backup download → live data unchanged; paused tasks included; running segment excluded until stop
6. Create duplicate project name → rejected
7. Delete project with tasks → blocked

Document any step you could not run and why.

---

## Final step: document architecture in README

After verification is complete, the **last action** of the run is to append an architecture/design-choices section to **`README.md`**:

- Add it at the **very end** of the file, as a new final section (e.g. `## Architecture & Design Choices`).
- Cover things like: stack chosen and why, key modules/files and their roles, notable design decisions (e.g. segment persistence model, single-active-timer enforcement), and any trade-offs.
- **Append only**: do not edit, reorder, reword, or delete any existing text in `README.md`. Treat the current file content as frozen; your change must be a pure addition after the last existing line.
- This happens once, after checkpoint 7 (Verified), and is included in that checkpoint's commit/push.

---

## When unsure

1. Default to **spec behavior** over existing code if they conflict
2. Ask before **schema changes** that break backup/restore compatibility
3. Ask before **features not in the spec**
4. Ask before **rewriting the stack** when maintainable code already exists

---

## File map (this repo)

| Path                       | Role                                                                                                              |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `docs/FUNCTIONAL_SPEC.md`  | Product behavior (stack-agnostic)                                                                                 |
| `docs/AGENT_GUARDRAILS.md` | This file, detailing how agents should work                                                                       |
| `docs/STACK.md`            | Agent-written stack choice and dependencies (does not exist before agent run and is not present in this commit)   |
| `docs/EXPERIMENT_LOG.md`   | Log template for the experiment. Can be modified, but needs to be confirmed with the user                         |
| `CLAUDE.md`                | Claude Code entry point                                                                                           |
| `README.md`                | Project goals and agent setup. Architecture and design details to be added by the agent after project is finished |
