# Task Timer — Functional Specification

> **Stack-agnostic.** This document defines product behavior only. It does not prescribe languages, frameworks, databases, or deployment technology.

## 1. Purpose

Task Timer is a **local, single-user time-tracking application** for recording how long work takes, organized by **project** and **task**.

It is designed for work where timing matters at a granular level. For example, logging specific work sessions against named tasks within larger projects. The app supports **pause and resume** on the same task, and keeps a durable record of every timed segment.

The application runs on the user's own machine. All data stays local. There are no accounts, cloud sync, or external services.

---

## 2. Core Concepts

### 2.1 Project

A **project** is a container for related tasks.

| Attribute | Description |
|-----------|-------------|
| Name | Unique label for the project |
| Created date | When the project was created |
| Status | Active (usable for timing) |
| Task count | Number of tasks associated with the project |

Projects can be created from the timer screen and from a dedicated projects management screen.

### 2.2 Task

A **task** is the unit of work being timed. Each task belongs to exactly one project.

| Attribute | Description |
|-----------|-------------|
| Name | Descriptive label for the work |
| Status | **Open** (in progress or paused) or **Closed** (finished) |
| Start time | When the task was first started |
| End time | When the task was formally ended (if closed) |
| Total time | Sum of all recorded segments (set when the task is closed) |

An open task with the same name on the same project is **reused** rather than duplicated. Starting an existing open task resumes it.

### 2.3 Time Segment

A **time segment** is one continuous stretch of timed work on a task, from start to stop.

Segments are created when:

- The user presses **Stop** on a running timer
- Another task is started while one is already running (the current task is stopped automatically)

Segments are the building blocks of total time. A task may have many segments across multiple start/stop cycles before it is ended.

### 2.4 Running State

At any moment, **at most one task** may be actively running across the entire application.

A running task has a live clock. A paused (open but not running) task shows accumulated time from completed segments only. The current in-progress segment is not persisted until stop.

---

## 3. Application Areas

The app has four main areas, accessible from persistent navigation:

| Area | Purpose |
|------|---------|
| **Timer** | Start, stop, and end tasks in real time |
| **Projects** | Create, view, and delete projects |
| **Task Log** | Review historical task records |
| **Backup** | Download a copy of all stored data |

---

## 4. Timer: Detailed Behavior

### 4.1 Layout

The timer screen shows one or more **task rows**. Each row represents a single task the user may work on.

Each row contains:

- **Project selector:** choose an existing project, or create a new one inline
- **Task name:** free-text name for the work
- **Start:** begin or resume timing
- **Stop:** pause and save the current segment
- **End task:** close the task and finalize its total time
- **Live timer display:** elapsed time in `HH:MM:SS`
- **Remove row:** remove the row from the view (does not delete stored data)

A **+ Add task** control adds another row so multiple tasks can be prepared in the same view, even though only one runs at a time.

### 4.2 Starting a Task

To start timing:

1. Select a project (required)
2. Enter a task name (required)
3. Press **Start**, or press **Enter** in the task name field

**On start:**

- If an open task with the same name already exists on that project, it is resumed
- Otherwise a new open task is created
- If another task is currently running, it is stopped first and its segment is saved
- The selected row becomes the active running timer
- Project and task fields are locked while running
- **Stop** is enabled; **End task** is disabled while running

### 4.3 Stopping a Task (Pause)

**Stop** pauses the timer and records one time segment.

**On stop:**

- The elapsed segment is saved
- The display shows total accumulated time (completed segments only)
- The task remains **open**
- **Start** is re-enabled so the user can resume later
- **End task** becomes available

### 4.4 Ending a Task

**End task** marks a task as finished.

**On end:**

- If the timer is still running, it is stopped first (saving the final segment)
- Total time is calculated as the sum of all segments
- The task status becomes **closed**
- The row resets to an empty state, ready for a new task

Ended tasks appear in the Task Log with their final total.

### 4.5 Removing a Row

Removing a row only affects the timer view.

- A running timer cannot be removed; the user must stop it first
- If the row represents an open task that still exists in storage, the user is asked to confirm before removing
- Removing a row does **not** delete the underlying task or its time entries

### 4.6 Inline Project Creation

From any task row, the user can choose **+ New project…**, enter a name, and create the project without leaving the timer screen.

The new project is immediately available in all project selectors. Duplicate project names are rejected.

### 4.7 Multi-Row and Single-Active-Timer Rule

- Multiple rows can exist on the timer screen simultaneously
- Only one timer may run at a time, application-wide
- Starting a task on one row automatically stops any running task on another row

### 4.8 Cross-Tab Synchronization

If the timer is open in more than one browser tab or window:

- Changes in one tab (start, stop, end, new project) are reflected in other tabs
- Open tasks from storage are loaded into the timer view on page load
- Returning to a tab after it was in the background triggers a refresh of timer state

This keeps all timer views consistent with stored data.

### 4.9 Restoring Open Tasks

On load, the timer screen restores all **open** tasks from storage:

- Paused open tasks show accumulated time and can be resumed with **Start**
- A task that was running when the page was closed or refreshed resumes with a live clock if it was still marked as running in storage

---

## 5. Projects: Detailed Behavior

### 5.1 Project List

The projects screen shows all projects in a table with:

| Column | Description |
|--------|-------------|
| ID | Internal identifier |
| Name | Clickable link to that project's task log |
| Created | Creation timestamp |
| Status | Active or other status |
| Tasks | Number of tasks on the project |
| Actions | Delete (when allowed) |

The list supports **sorting** by ID or name, ascending or descending.

### 5.2 Creating a Project

The user enters a project name and submits a create action.

- Name is required
- Names must be unique
- Success and error feedback is shown after the action

### 5.3 Deleting a Project

A project may be deleted only when it has **zero tasks**.

- If tasks exist, deletion is blocked with an explanatory message
- Deletion requires confirmation

---

## 6. Task Log: Detailed Behavior

### 6.1 Global Task Log

The main task log shows **all projects**, each with its tasks listed underneath.

For every task, the log displays:

| Field | Description |
|-------|-------------|
| ID | Task identifier |
| Task | Task name |
| Start | When the task was first started |
| End | When the task was ended (blank if still open) |
| Total Time | Formatted duration (`HH:MM:SS`) |
| Status | Open or closed |
| Actions | Delete |

Project names link to a dedicated project log page.

If no data exists, an empty state message is shown.

### 6.2 Project-Specific Task Log

Clicking a project name opens a filtered view showing only that project's tasks.

This view includes:

- Breadcrumb navigation back to the global log
- The same task table as the global log
- **Sortable columns** for task ID and task name (ascending/descending)

If the project does not exist, the user is redirected to the global log with an error message.

### 6.3 Deleting a Task

Any task (open or closed) can be deleted from the log.

- Deletion removes the task and **all** of its time segments
- Confirmation is required
- After deletion from a project-specific view, sort order is preserved

---

## 7. Backup: Detailed Behavior

### 7.1 Purpose

Backup lets the user download a complete copy of all stored data for safekeeping or restoration.

### 7.2 Download

The user can download a dated backup file containing all projects, tasks, and time segments.

**Important behaviors:**

- Download does **not** modify or delete live data
- **Completed segments** (after Stop) are always included
- **Paused open tasks** are fully included with their saved segments
- The **current running segment** (time since last Start without a matching Stop) is **not** included until Stop is pressed

The backup screen explains these rules and recommends stopping active timers before downloading if the in-progress segment should be captured.

### 7.3 Restoration

Restoration is manual: the user replaces the live data store with a backup copy.

After restoration, open tasks reappear on the timer screen with their logged time, and can be resumed normally.

---

## 8. Business Rules Summary

| Rule | Behavior |
|------|----------|
| Single active timer | Only one task may run at a time, globally |
| Auto-stop on switch | Starting a new task stops the currently running one |
| Task reuse | Same project + same name + open status → resume existing task |
| Segment on stop | Time is persisted per segment, not continuously |
| Total on end | Total time is finalized only when a task is ended |
| Unique project names | No two projects may share a name |
| Project deletion guard | Projects with tasks cannot be deleted |
| Open vs. closed | Open tasks can be resumed; closed tasks are read-only in the log |
| Row remove ≠ delete | Removing a timer row does not delete stored task data |
| Local-only | No authentication; intended for single user on own machine |

---

## 9. Data Model (Logical)

```
Project
├── id
├── name (unique)
├── created_at
├── status
└── Tasks[]
    ├── id
    ├── name
    ├── start_time
    ├── end_time (nullable)
    ├── total_seconds (set on close)
    ├── status (open | closed)
    ├── running_since (nullable; indicates active timer)
    └── TimeSegments[]
        ├── id
        ├── start_time
        ├── end_time
        └── duration_seconds
```

**Relationships:**

- One project has many tasks
- One task has many time segments
- Total task time = sum of segment durations (computed at end)

---

## 10. User Feedback and Validation

| Situation | Feedback |
|-----------|----------|
| Start without project | Prompt to select a project |
| Start without task name | Prompt to enter a task name |
| Create project with empty name | Error: name required |
| Duplicate project name | Error: name already exists |
| Delete project with tasks | Error: delete tasks first |
| Delete task | Confirmation dialog |
| Delete project | Confirmation dialog |
| Remove row with open task | Confirmation dialog |
| Remove row while running | Blocked: stop timer first |
| Backup failure | Error message; live data unchanged |
| Project not found (log) | Error message; redirect to global log |

---

## 11. Time Display

- Live timer and stored durations use **hours:minutes:seconds** (`HH:MM:SS`)
- Timestamps in logs show date and time (precision to the second)
- Zero or missing duration displays as `00:00:00`

---

## 12. Scope and Constraints

### In scope

- Local single-user time tracking
- Unlimited projects and tasks
- Segment-based pause/resume
- Historical log with per-project drill-down
- Sortable project and task lists
- Data backup and manual restore
- Multi-tab timer consistency

### Out of scope

- User accounts or authentication
- Multi-user or collaborative tracking
- Cloud sync or remote access
- Reporting, invoicing, or export beyond raw backup
- Editing task names or times after recording
- Archiving or deactivating projects (beyond delete-when-empty)
- Network or shared deployment hardening

### Intended use

A personal productivity tool run locally on the user's machine. It assumes a trusted, single-user environment rather than a shared or internet-facing service.

---

## 13. Typical User Flows

### Flow A: Time a new piece of work

1. Open Timer
2. Select or create a project
3. Enter task name → Start
4. Work
5. Stop (pause) or End task (finish)
6. Review in Task Log

### Flow B: Resume work later

1. Open Timer (open task appears automatically, or user starts same name on same project)
2. Start to resume
3. Stop or End task when done

### Flow C: Switch between tasks

1. Task A is running
2. User starts Task B on another row
3. Task A is auto-stopped and its segment saved
4. Task B runs

### Flow D: Review and clean up history

1. Open Task Log
2. Drill into a project
3. Sort tasks as needed
4. Delete obsolete tasks

### Flow E: Protect data

1. Stop any running timer (to capture current segment)
2. Open Backup → Download
3. Store file externally; restore manually if needed
