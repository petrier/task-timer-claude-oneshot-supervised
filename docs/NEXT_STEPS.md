# Next Steps

> Written at the end of the 2026-08-12 agent build run. Picks up where
> `docs/EXPERIMENT_LOG.md` leaves off.

---

## Planned: compare this build against the original monolith

The point of the experiment is the comparison, and it has **not** been done yet. The agent
build was produced from `docs/FUNCTIONAL_SPEC.md` alone — the original implementation was
never read, which is what keeps the comparison meaningful.

### Access constraint (read this first)

The baseline is `petrier/Task_Timer` at tag `snapshot/monolith`, a **private** repo. It is
**not reachable from this devcontainer**, verified by probe on 2026-08-12:

| Probe | Result |
|-------|--------|
| `gh auth status` | not logged into any GitHub host |
| `git ls-remote git@github.com:petrier/Task_Timer.git` | `ERROR: Repository not found` |

SSH authenticated to GitHub successfully — the mounted key is a **per-repo deploy key**
scoped to `task-timer-claude-oneshot-supervised`, so other repos in the account are
invisible to the container. (GitHub reports private repos you cannot see as "not found"
rather than "forbidden", hence that error rather than a permission one.)

This is the container's containment working as designed. The practical consequence: an
agent session cannot fetch the monolith. Before starting the comparison, the source has to
be brought into reach by other means — for example copying the snapshot into a directory the
container can read, or running the comparison outside the walled container.

### Suggested axes

Most of the architecture follows from three choices, so start there:

1. **Where the single-active-timer rule is enforced** — database constraint, application
   code, or browser state. This build uses a unique index over a virtual generated column,
   so a second running task is rejected by SQLite itself.
2. **How elapsed time is persisted** — continuously, or per completed segment. This build
   writes a `time_segments` row only on stop / auto-stop / end; the in-progress segment
   exists solely as `tasks.running_since`.
3. **What a backup actually is** — a copy of the data store, or a serialization. This build
   downloads the SQLite file via `sqlite3.Connection.backup()`, which is what makes "backup
   must not modify live data" a standard-library guarantee.

Worth also comparing: schema shape, total dependency count, lines of code per spec area, and
which spec rules each implementation got wrong (this build shipped one rounding bug that
only measurement caught — see the Verified section of `docs/EXPERIMENT_LOG.md`).

---

## Optional follow-ups on the app itself

Not required by the spec; listed only so they are not rediscovered from scratch.

- **Automated browser test for cross-tab sync.** The in-browser half (BroadcastChannel,
  `visibilitychange`, clock repaint) was verified manually by the user, not automatically —
  no browser is installed in the container. Adding one would need a new dependency approval.
- **Restore-from-backup as an in-app action.** The spec defines restore as a manual file
  swap (§7.3) and the app follows that. An in-app restore would be a scope change, not a
  gap.
