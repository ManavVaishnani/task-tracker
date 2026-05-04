# Agent Skills for Python TUI Task Tracker (Textual + SQLite)

---

## 1. Project Awareness
- Always read the full project structure before making changes
- Before editing any file, read it completely first
- Never assume file contents — always check
- Keep a mental map of which screen/component owns which responsibility
- `db.py` is the single source of truth for all data access — never write raw SQL outside it

---

## 2. Textual Framework Rules
- Always use `textual>=0.50.0` API — do not use deprecated APIs
- Use `compose()` to build widget trees, not `__init__`
- Use `on_mount()` for post-render initialization (loading data, starting timers)
- Use `reactive()` for any value that should trigger UI re-render when changed
- Use `set_interval(1, callback)` for live timers — never use `asyncio.sleep` loops
- Use `app.push_screen()` / `app.pop_screen()` for navigation between screens
- Use `app.query_one(Selector)` to access widgets — never store direct widget references across screens
- CSS lives in `styles/app.tcss` — no inline styles unless scoped to a single widget
- Always call `self.refresh()` after mutating reactive data that doesn't auto-refresh

---

## 3. SQLite / db.py Rules
- All DB functions must use parameterized queries — never string interpolation in SQL
- Always close cursors explicitly or use context managers (`with conn:`)
- `db.py` must expose clean functions:
  - `init_db()` — create tables if not exists
  - `get_all_tasks(include_archived=False)`
  - `get_task(id)`
  - `create_task(description, link, priority)`
  - `update_task(id, **fields)`
  - `delete_task(id)`
  - `archive_task(id)`
  - `pause_task(id)` — saves elapsed seconds
  - `start_task(id)` — auto-pauses any running task first
  - `complete_task(id)` — saves elapsed, sets ended_at
- `init_db()` must be called at app startup, before any queries

---

## 4. Timer Logic Rules
- Only ONE task can have status='in_progress' at a time — enforce this in `start_task()`
- Elapsed time formula: `total_seconds + (now() - started_at)` when running
- On every pause/complete: compute elapsed, add to `total_seconds`, reset `started_at`
- On startup: scan for any orphaned `in_progress` tasks, reset them to `todo` safely
- Timer tick must only update the time display widget — never re-query or re-render the full list

---

## 5. Screen & Navigation Rules
- List View is the root screen — never pop it
- Detail View and modals are pushed on top, popped on Back/Escape
- After any CRUD action (add/edit/delete/archive), always refresh the List View data
- Pass data between screens via constructor args or `app.query_one()` — not global state
- Confirm dialogs (delete, archive) must be modal — block input to screens below

---

## 6. State Management Rules
- No global mutable state outside the DB
- The running task ID (if any) should be tracked as a reactive on the App class: `app.running_task_id`
- List View must re-read from DB on every mount and after every mutation
- Detail View must re-read the task from DB when it receives focus back (after edit modal closes)

---

## 7. Error Handling Rules
- Wrap all DB calls in try/except — show a Textual notification on failure, never crash
- Validate inputs before hitting the DB:
  - Description: non-empty (no character limit)
  - Link: optional, but if provided must start with http:// or https://
  - Priority: must be one of 'high', 'medium', 'low'
- Show inline validation errors in the form, not as popups

---

## 8. Styling Rules
- Use dark theme: `App.DEFAULT_CSS` or `CSS_PATH = "styles/app.tcss"`
- Color tokens to use consistently:
  - High priority: `red` / `$error`
  - Medium priority: `yellow` / `$warning`
  - Low priority: `blue` / `$accent`
  - In Progress status: `green` / `$success`
  - Done/archived: `grey` / `$text-muted`
- Footer must always show context-sensitive keybindings using `Binding` declarations
- All modals must have a clear title, visible border, and centered layout

---

## 9. File Responsibility Map
| File | Owns |
|------|------|
| `main.py` | App entry, calls `init_db()`, launches app |
| `db.py` | All SQL, data access, timer math |
| `app.py` | App class, global reactive state, screen routing |
| `screens/list_view.py` | DataTable, row selection, keybindings |
| `screens/detail_view.py` | Task detail display, Start/Pause/Done/Archive buttons |
| `screens/task_form.py` | Add/Edit modal, validation |
| `styles/app.tcss` | All visual styling |

---

## 10. Code Quality Rules
- All functions must have type hints and a one-line docstring
- No function longer than 40 lines — split into helpers if needed
- No magic strings — use an `Enum` or constants for status and priority values
- Run `python -m py_compile <file>` mentally before finalizing any file
- Never leave `TODO` or `pass` stubs in final output — implement fully
