# Experiment Log

> **Starter template.** Append one section per checkpoint during the run.
> If you want a different structure (extra fields, tables, token estimates, etc.),
> propose changes to the user and wait for approval before altering this file's format.

---

## Run metadata

| Field | Value |
|-------|--------|
| **Agent / harness** | _(e.g. Claude Code in devcontainer)_ |
| **Model** | _(if known)_ |
| **Started** | _(ISO timestamp)_ |
| **Repo** | _(origin URL or name)_ |
| **Mode** | _(maintain \| greenfield \| hybrid — fill after Discovery)_ |

---

## Checkpoint: Discovery

**When:** After reading spec + repo

**Mode:**

**Decided:**

**About to:**

**Notes:**

Proceeding unless you object.

---

## Checkpoint: Stack

**When:** After choosing stack; before application code

**Stack:**

**Rationale:**

**Planned dependencies:**

**About to:**

**Notes:**

Proceeding unless you object.

---

## Checkpoint: Environment

**When:** Before first install batch

**Runtimes / tools to install:**

**Package batch** (`apt` / `pip` / `npm`):

**About to:**

**Notes:**

Proceeding unless you object.

---

## Checkpoint: Scaffold

**When:** First runnable skeleton

**What works:**

**How to run:**

**About to:**

**Notes:**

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
