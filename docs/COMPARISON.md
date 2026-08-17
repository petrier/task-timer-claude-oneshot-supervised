# Comparison: agent build vs. the original monolith

> Renamed from `docs/NEXT_STEPS.md`, which tracked this as a planned follow-up during the
> 2026-08-12 agent build run. The comparison is now done; this doc records the result and is
> frozen alongside the `snapshot/agent-build` tag. Ongoing feature work for this app is
> tracked elsewhere, not in this file.

The agent build was produced from `docs/FUNCTIONAL_SPEC.md` alone — the original
implementation was never read by the agent, which is what keeps the comparison meaningful.
The baseline is [`Task_Timer`](https://github.com/petrier/Task_Timer) at tag
`snapshot/monolith`: the original app, hand-built simple and then developed further with an
agent iteratively in Cursor.

## How to read this comparison

**Modularity is not the relevant factor.** The agent build is split into an app factory, a
single `timing.py` owning the state rules, and per-area view blueprints; the monolith is one
long file. That difference is **not** evidence about model or stack capability.

Two reasons, and the second matters more than the first:

1. **Process, not capability.** The monolith grew incrementally, feature by feature, with
   each addition individually too small to justify restructuring. A build that starts from a
   complete spec can see all four areas before writing a line, so module boundaries are
   visible from the first commit. Either process could have produced either structure; only
   one of them was ever offered the choice up front.
2. **The spec is downstream of the iterative work.** `docs/FUNCTIONAL_SPEC.md` was derived
   from the finished monolith — a specification this detailed (segment semantics, auto-stop
   behavior, exact backup inclusion rules) is very hard to write before building something,
   and in practice was not written before it. So this is **not** a contest between two rival
   methods: the one-shot run consumed an artifact the iterative run produced, and could not
   have run without it.

What the pairing *can* support is narrower and still useful: given a complete spec, what does
an agent choose, and where does it get the rules right or wrong.

## The one real discriminator: where the single-active-timer rule is enforced

This is the one axis of the three originally proposed that actually differs between the two
codebases.

| | Monolith | Agent build |
|---|---|---|
| Mechanism | `stop_other_running_tasks()` queries every row with `running_since IS NOT NULL` and stops them, called at the top of each start path | A virtual generated column (`running_flag`, `1` iff `running_since IS NOT NULL`) with a `UNIQUE INDEX` over it |
| Enforced by | Application code, on every call site that starts a task | SQLite itself, at the storage layer |
| Failure mode if a code path forgets to call it | Two tasks silently end up running at once — no error, just wrong state | A second concurrent `running_since` write is rejected outright (`UNIQUE constraint failed`); the bug surfaces immediately as a loud error instead of silent corruption |

This makes the agent build's version **more robust**, not because SQLite is smarter than
Python, but because the invariant no longer depends on every future code path remembering to
call the right function. A regression that skips the check fails loudly in the agent build and
fails silently in the monolith.

## Axes that turned out not to discriminate

Two of the three axes originally proposed for comparison converged on essentially the same
design in both codebases — worth recording as "checked, not different" rather than skipping:

- **How elapsed time is persisted.** Both are segment-based, not continuous: a row is written
  only on stop / auto-stop / end, and the in-progress period lives only as an in-memory /
  `running_since` marker until then.
- **What a backup actually is.** Both use `sqlite3.Connection.backup()` — a live, non-mutating
  copy of the database file — rather than a serialization. Both get "backup must not touch live
  data" as a standard-library guarantee, and both exclude the in-progress segment for free
  because it is not a row yet.

## Secondary differences (worth recording, not evidence of anything)

| Aspect | Monolith | Agent build |
|---|---|---|
| Connection lifecycle | New raw connection opened per call to `get_db()`, no request-scoped cleanup | Flask `g` + `teardown_appcontext`; one connection per request |
| Task deletion cascade | Manual: delete `time_entries` rows, then the `tasks` row | `ON DELETE CASCADE` on `time_segments.task_id` |
| `PRAGMA foreign_keys` | Not set (default off) | `ON` |
| Journal mode | Default rollback journal | `WAL` — chosen so a backup read doesn't block a concurrent write |
| Transaction handling | Default `isolation_level` | `isolation_level=None` + explicit `BEGIN IMMEDIATE`, so two rapid starts serialize instead of racing |
| Project-name uniqueness | Case-sensitive `UNIQUE` | Case-insensitive, via `COLLATE NOCASE` unique index |
| Dependency pinning | `requirements.txt` has one unpinned line (`flask>=3.0`) | 7 packages pinned exactly — same actual dependency footprint, just explicit |
| Schema history | `migrate_db()` runs an `ALTER TABLE tasks ADD COLUMN running_since` — physical evidence the schema evolved from an earlier continuous-time design | Schema is final from the first commit — expected, since the full spec was available up front |

## Process note: the one bug the agent build shipped and caught

The agent build's first verification run failed 3 of 7 checks: identical ~2.2-second sleeps
produced segments of 3s and 2s. Cause: `utc_now()` truncated stored timestamps to whole
seconds, so each segment's duration was computed from two already-rounded endpoints and could
drift by up to a second. Fixed by storing full precision and flooring the duration once, at the
point it's measured. Full detail in `docs/EXPERIMENT_LOG.md`. Recorded here because it's the
kind of error that measurement caught and code review would not have — relevant to the
verification methodology, not to which build is "better."

## Follow-ups noted during the original run (not comparison-related)

Kept here only so they aren't rediscovered from scratch; not part of the comparison itself.

- **Automated browser test for cross-tab sync.** The in-browser half (`BroadcastChannel`,
  `visibilitychange`, clock repaint) was verified manually, not automatically — no browser was
  installed in the build container.
- **Restore-from-backup as an in-app action.** The spec defines restore as a manual file swap
  (§7.3) and the app follows that; an in-app restore would be a scope change, not a gap.
