---
name: tui
description: >
  Build terminal user interface (TUI) applications in Python using the Textual framework.
  Use this skill whenever the user wants to create any kind of TUI, terminal app, CLI dashboard,
  interactive terminal tool, or text-based UI — even if they don't say "Textual" explicitly.
  Covers full app architecture, screen/view routing, reactive state, live timers, data tables,
  modals, forms, keybindings, SQLite persistence, and dark-theme styling with Textual CSS.
  Trigger for phrases like: "TUI", "terminal app", "terminal UI", "CLI tool with UI",
  "text-based interface", "curses app", "rich dashboard", "interactive terminal".
---

# TUI Skill — Python Textual Framework

This skill covers building production-quality TUI applications with **Textual** (`>=0.50.0`).
Always use Textual unless the user explicitly requests a different library (e.g. `curses`, `urwid`).

---

## Quick Decision Tree

| User wants... | Use |
|---|---|
| Interactive multi-screen app | Textual `Screen` + `push_screen()` |
| Live-updating display (timers, feeds) | `reactive` + `set_interval()` |
| Tabular data | `DataTable` widget |
| Form inputs | `Input` + `Select` widgets |
| Confirmation / modal dialogs | `ModalScreen` |
| Persistent data | `sqlite3` via `db.py` helper |
| Styling | `.tcss` Textual CSS file |

For detailed API patterns → read `references/textual-patterns.md`
For SQLite integration → read `references/sqlite-patterns.md`
For styling guide → read `references/styling-guide.md`

---

## Project Structure (Standard)

```
project/
├── main.py              # Entry point — calls init_db(), launches App
├── db.py                # All SQL: init, CRUD, business logic helpers
├── app.py               # App class, global reactive state, screen routing
├── screens/
│   ├── list_view.py     # Primary list/table screen
│   ├── detail_view.py   # Detail/single-item screen
│   └── form_modal.py    # Add/Edit modal (ModalScreen)
├── styles/
│   └── app.tcss         # All Textual CSS — dark theme base
└── requirements.txt     # textual>=0.50.0
```

Adapt structure to the app's needs — this is the proven baseline for CRUD-style TUIs.

---

## Core Rules (Always Follow)

### App Lifecycle
- `compose()` → builds widget tree; never do data loading here
- `on_mount()` → post-render init: load data, start timers, set focus
- `init_db()` must be called **before** `app.run()` in `main.py`
- On startup: heal any corrupted state (e.g. reset stale 'running' statuses)

### Navigation
- `app.push_screen(Screen())` → navigate forward
- `app.pop_screen()` → go back (never pop the root screen)
- Pass data to screens via constructor args
- After any mutation, always refresh the screen that owns that data

### Reactivity
```python
# Declare reactive
timer_seconds: reactive[int] = reactive(0)

# Watch for changes
def watch_timer_seconds(self, value: int) -> None:
    self.query_one("#timer-label", Label).update(format_time(value))
```
- Use `reactive` for anything that drives UI updates
- Use `set_interval(1, self._tick)` for live timers — never `asyncio.sleep` loops
- Only update the specific widget that changed — avoid full-screen refreshes

### Widgets
- `DataTable` → tabular lists; use `add_column()` / `add_row()` / `clear()`
- `Input` → text fields; validate in `on_input_submitted` or button handler
- `Select` → dropdowns; initialize with `[(label, value), ...]`
- `Label` → display text; update via `.update(new_text)`
- `Button` → actions; handle via `on_button_pressed(event)`
- `ModalScreen` → blocking dialogs; yield widgets in `compose()`

### Keybindings
```python
BINDINGS = [
    Binding("n", "new_task", "New"),
    Binding("e", "edit", "Edit"),
    Binding("d", "delete", "Delete"),
    Binding("escape", "app.pop_screen", "Back"),
    Binding("q", "app.quit", "Quit"),
]
```
Always declare `BINDINGS` on Screen classes. Footer auto-renders them.

---

## Data Layer Rules

- **All SQL lives in `db.py`** — never write raw queries in screen files
- Always use parameterized queries: `cursor.execute("SELECT * FROM t WHERE id=?", (id,))`
- Use context managers: `with sqlite3.connect(DB_PATH) as conn:`
- Expose clean typed functions per entity (see `references/sqlite-patterns.md`)
- Use `Enum` or module-level constants for status/priority values — no magic strings

---

## Timer Pattern (Single Active Item)

```python
# In App class
running_id: reactive[int | None] = reactive(None)

def on_mount(self) -> None:
    self.set_interval(1, self._tick_timer)

def _tick_timer(self) -> None:
    if self.running_id is not None:
        # Update only the timer widget, not the whole screen
        try:
            label = self.query_one("#live-timer", Label)
            elapsed = db.get_elapsed(self.running_id)
            label.update(format_time(elapsed))
        except NoMatches:
            pass
```

Enforce single-active rule in `db.py`:
```python
def start_task(task_id: int) -> None:
    """Start timer; auto-pauses any currently running task."""
    with sqlite3.connect(DB_PATH) as conn:
        # Pause any running task first
        running = conn.execute(
            "SELECT id FROM tasks WHERE status='in_progress'"
        ).fetchone()
        if running:
            pause_task(running[0])  # saves elapsed, resets started_at
        conn.execute(
            "UPDATE tasks SET status='in_progress', started_at=? WHERE id=?",
            (datetime.now().isoformat(), task_id)
        )
```

---

## Elapsed Time Math

```python
from datetime import datetime

def get_elapsed(task_id: int) -> int:
    """Returns total elapsed seconds including current running session."""
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT status, started_at, total_seconds FROM tasks WHERE id=?",
            (task_id,)
        ).fetchone()
    if not row:
        return 0
    status, started_at, total_seconds = row
    if status == 'in_progress' and started_at:
        delta = (datetime.now() - datetime.fromisoformat(started_at)).seconds
        return total_seconds + delta
    return total_seconds

def format_time(seconds: int) -> str:
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
```

---

## Validation Rules

Always validate before hitting the DB:
- **Required text fields**: non-empty, strip whitespace
- **URLs**: must start with `http://` or `https://` if provided
- **Enum fields**: must be one of the declared values
- Show errors **inline** in the form (update a `Label` below the field), not as popups

---

## Error Handling

```python
try:
    db.create_task(description, link, priority)
    self.app.pop_screen()
except Exception as e:
    self.app.notify(f"Error: {e}", severity="error")
```

- Wrap all DB calls in `try/except`
- Use `self.app.notify(msg, severity="error")` for runtime errors
- Never let an unhandled exception crash the TUI

---

## Code Quality Standards

- All functions: type hints + one-line docstring
- Max 40 lines per function — split into helpers
- No `TODO` / `pass` stubs in final output — implement fully
- Use `Enum` for all status/priority values
- Run a mental `py_compile` check before finalizing any file

---

## Reference Files

| File | When to read |
|---|---|
| `references/textual-patterns.md` | Detailed Textual widget/screen API examples |
| `references/sqlite-patterns.md` | Full db.py template with CRUD + timer helpers |
| `references/styling-guide.md` | Textual CSS variables, dark theme, color tokens |

Read the relevant reference file(s) before writing code for that domain.
