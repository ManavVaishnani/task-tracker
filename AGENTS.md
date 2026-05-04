# AGENTS.md — Task Tracker (Python TUI)

## How to run
- `cd task_tracker && python main.py` — entrypoint is `main.py`, **must** run from inside `task_tracker/` (imports are bare `import db`, `import tracker_app`).
- `pip install -r requirements.txt` — only dependency is `textual>=0.50.0`.
- No tests, no linter, no formatter configured.

## Architecture
```
task_tracker/
  main.py            — creates TaskTrackerApp, calls app.run()
  tracker_app.py     — App class, registered screens, timer tick, archived toggle
  db.py              — ALL SQL lives here. SQLite DB = tasks.db (relative to CWD).
  screens/
    list_view.py     — DataTable root screen, keybindings, ConfirmDialog
    detail_view.py   — Single task view with action buttons, live timer
    task_form.py     — ModalScreen for add/edit
  styles/app.tcss    — All Textual CSS
  tasks.db           — Created on first run
```

## Critical rules
- **Never write SQL outside `db.py`**. All screens import `db` and call its functions.
- **Only one task can be `in_progress` at a time**. `db.start_task()` auto-pauses any running task first.
- `db.init_db()` and `db.fix_in_progress_on_startup()` are called in `TaskTrackerApp.on_mount()` before the list screen is pushed.
- Screen routing uses named screens via `TaskTrackerApp.SCREENS` dict. Use `app.push_screen("list")`, `app.push_screen("detail", task_id)`, `app.push_screen("task_form", task_id)`.
- After any mutation, call `app.refresh_list()` which delegates to `ListView.refresh_tasks()`.

## Timer behavior
- `TaskTrackerApp._tick_timer()` fires every 1s when `app.running_id` is set → calls `ListView.refresh_tasks()` (full re-query).
- `ListView.tick_timer()` also runs its own interval when a task is in_progress → updates only the time cell.
- Elapsed time = `total_seconds + (now - started_at)` for running tasks. See `db.get_elapsed_time()`.

## Validation (in `task_form.py`)
- Description: non-empty after strip.
- Link: optional, but must start with `http://` or `https://`.
- Priority: one of `high`, `medium`, `low`.
- Errors shown inline via `#form-error` Label, not popups.

## Style conventions (from SKILL.md)
- Type hints + one-line docstring on all functions.
- Max 40 lines per function.
- No magic strings — use constants or enums for status/priority.
- Color tokens: high=red, medium=yellow, low=blue, in_progress=green, done/archived=grey.

## Existing instruction sources
- `SKILL.md` — comprehensive coding rules for this project (authoritative).
- `TUI_SKILL.md` — generic Textual framework patterns and templates.
