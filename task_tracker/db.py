"""Database module for Task Tracker - all SQL and data access."""
import sqlite3
from datetime import datetime
from typing import Optional
from contextlib import contextmanager

DATABASE_PATH = "tasks.db"

@contextmanager
def get_connection():
    """Get a database connection with auto-commit."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db() -> None:
    """Create tables if not exists."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                link TEXT,
                status TEXT NOT NULL DEFAULT 'todo',
                priority TEXT NOT NULL DEFAULT 'medium',
                created_at DATETIME NOT NULL,
                started_at DATETIME,
                ended_at DATETIME,
                total_seconds INTEGER DEFAULT 0
            )
        """)

def fix_in_progress_on_startup() -> None:
    """Reset orphaned in_progress tasks to todo on startup."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, started_at, total_seconds FROM tasks WHERE status = 'in_progress'")
        running_tasks = cursor.fetchall()
        for task in running_tasks:
            if task["started_at"]:
                started = datetime.fromisoformat(task["started_at"])
                now = datetime.now()
                elapsed = int((now - started).total_seconds())
                total = (task["total_seconds"] or 0) + elapsed
                cursor.execute("""
                    UPDATE tasks 
                    SET status = 'todo', total_seconds = ?
                    WHERE id = ?
                """, (total, task["id"]))

def get_all_tasks(include_archived: bool = False) -> list[dict]:
    """Get all tasks, optionally including archived ones."""
    with get_connection() as conn:
        cursor = conn.cursor()
        if include_archived:
            cursor.execute("SELECT * FROM tasks ORDER BY created_at DESC")
        else:
            cursor.execute("SELECT * FROM tasks WHERE status != 'archived' ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]

def get_task(task_id: int) -> Optional[dict]:
    """Get a single task by ID."""
    return get_task_by_id(task_id)

def get_task_by_id(task_id: int) -> Optional[dict]:
    """Get a single task by ID."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

def create_task(description: str, link: Optional[str] = None, priority: str = "medium") -> int:
    """Create a new task. Returns the new task ID."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (description, link, priority, created_at, status)
            VALUES (?, ?, ?, ?, 'todo')
        """, (description, link, priority, datetime.now().isoformat()))
        return cursor.lastrowid

def update_task(task_id: int, description: str, link: Optional[str] = None, priority: str = "medium") -> None:
    """Update an existing task."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks
            SET description = ?, link = ?, priority = ?
            WHERE id = ?
        """, (description, link, priority, task_id))

def delete_task(task_id: int) -> None:
    """Delete a task by ID."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

def archive_task(task_id: int) -> None:
    """Archive a task."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'archived' WHERE id = ?", (task_id,))

def unarchive_task(task_id: int) -> None:
    """Unarchive a task (mark as done)."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET status = 'done' WHERE id = ?", (task_id,))

def start_task(task_id: int) -> None:
    """Start a task, auto-pausing any running task first."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM tasks WHERE status = 'in_progress'")
        running = cursor.fetchone()
        if running:
            pause_task(running["id"])
        
        cursor.execute("""
            UPDATE tasks
            SET status = 'in_progress', started_at = ?
            WHERE id = ?
        """, (datetime.now().isoformat(), task_id))

def pause_task(task_id: int) -> None:
    """Pause a running task, saving elapsed seconds."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT started_at, total_seconds FROM tasks WHERE id = ?", (task_id,))
        task = cursor.fetchone()
        if task and task["started_at"]:
            started = datetime.fromisoformat(task["started_at"])
            elapsed = int((datetime.now() - started).total_seconds())
            total = (task["total_seconds"] or 0) + elapsed
            cursor.execute("""
                UPDATE tasks
                SET status = 'todo', started_at = NULL, total_seconds = ?
                WHERE id = ?
            """, (total, task_id))

def complete_task(task_id: int) -> None:
    """Complete a task, saving elapsed and setting ended_at."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT started_at, total_seconds FROM tasks WHERE id = ?", (task_id,))
        task = cursor.fetchone()
        if task and task["started_at"]:
            started = datetime.fromisoformat(task["started_at"])
            elapsed = int((datetime.now() - started).total_seconds())
            total = (task["total_seconds"] or 0) + elapsed
            cursor.execute("""
                UPDATE tasks
                SET status = 'done', ended_at = ?, started_at = NULL, total_seconds = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), total, task_id))
        else:
            cursor.execute("""
                UPDATE tasks
                SET status = 'done', ended_at = ?
                WHERE id = ?
            """, (datetime.now().isoformat(), task_id))

def format_time(seconds: int) -> str:
    """Format seconds as HH:MM:SS."""
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

def get_elapsed_time(task: dict) -> int:
    """Get elapsed time for a task (includes current session if running)."""
    total = task.get("total_seconds", 0) or 0
    if task.get("status") == "in_progress" and task.get("started_at"):
        started = datetime.fromisoformat(task["started_at"])
        elapsed = int((datetime.now() - started).total_seconds())
        total += elapsed
    return total

def get_running_task_id() -> int | None:
    """Get the ID of the currently running task, if any."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM tasks WHERE status = 'in_progress' LIMIT 1")
        row = cursor.fetchone()
        return row["id"] if row else None