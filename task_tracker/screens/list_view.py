"""List View screen - displays all tasks in a DataTable."""

import db
from textual.binding import Binding
from textual.reactive import reactive
from textual.screen import Screen, ModalScreen
from textual.widgets import Button, DataTable, Static


class ConfirmDialog(ModalScreen):
    """Modal confirmation dialog."""

    BINDINGS = [
        Binding("enter", "confirm", "Confirm"),
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self, message: str, on_confirm, on_cancel):
        super().__init__()
        self.message = message
        self.on_confirm = on_confirm
        self.on_cancel = on_cancel

    def compose(self):
        yield Static(self.message, id="confirm-message")
        with Static(id="confirm-buttons"):
            yield Button("Yes", id="yes", variant="primary")
            yield Button("No", id="no", variant="default")

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "yes":
            self.on_confirm()
        self.on_cancel()
        self.app.pop_screen()

    def action_confirm(self):
        self.on_confirm()
        self.on_cancel()
        self.app.pop_screen()

    def action_cancel(self):
        self.on_cancel()
        self.app.pop_screen()


class ListView(Screen):
    """Main list view showing all non-archived tasks."""

    BINDINGS = [
        Binding("n", "new_task", "New Task"),
        Binding("e", "edit_task", "Edit Task"),
        Binding("d", "delete_task", "Delete"),
        Binding("a", "archive_task", "Archive"),
        Binding("enter", "view_details", "Details"),
        Binding("s", "start_task", "Start Task"),
        Binding("p", "pause_task", "Pause Task"),
        Binding("m", "mark_done", "Mark Done"),
        Binding("tab", "toggle_archived", "Toggle Archived"),
        Binding("q", "quit", "Quit"),
    ]

    tasks = reactive([])
    show_archived = reactive(False)
    selected_task_id = reactive(None)

    def __init__(self):
        super().__init__()
        self.running_task = None
        self.timer = None

    def compose(self):
        yield DataTable(id="tasks-table")
        yield Static("", id="footer-hint")

    def on_mount(self):
        """Load tasks from DB on mount."""
        table = self.query_one("#tasks-table", DataTable)
        table.add_columns("ID", "Description", "Priority", "Status", "Time", "Link")
        table.cursor_type = "row"
        self.refresh_tasks()

        app = self.app
        if hasattr(app, "show_archived"):
            self.show_archived = app.show_archived

        self.update_footer()

    def refresh_tasks(self):
        """Re-read tasks from DB and refresh the table."""
        app = self.app
        if hasattr(app, "show_archived"):
            self.show_archived = app.show_archived

        self.tasks = db.get_all_tasks(include_archived=self.show_archived)

        table = self.query_one("#tasks-table", DataTable)
        table.clear()

        self.running_task = None

        for task in self.tasks:
            elapsed = db.get_elapsed_time(task)
            time_str = db.format_time(elapsed)
            priority = task["priority"].upper()
            status = task["status"].upper().replace("_", " ")
            link = task.get("link") or ""

            if task["status"] == "in_progress":
                self.running_task = task

            desc = task["description"][:50] + ("..." if len(task["description"]) > 50 else "")
            link_display = link[:30] + ("..." if len(link) > 30 else "") if link else ""

            table.add_row(
                str(task["id"]),
                desc,
                priority,
                status,
                time_str,
                link_display,
                key=task["id"],
            )

        self.start_timer()
        self.update_footer()

    def start_timer(self):
        """Start or stop the live timer."""
        if self.timer:
            self.timer.stop()

        if self.running_task:
            self.timer = self.set_interval(1, self.tick_timer)
        else:
            self.timer = None

    def tick_timer(self):
        """Update the running task's time display."""
        if self.running_task:
            self.refresh_tasks()

    def on_data_table_row_selected(self, event: DataTable.RowSelected):
        key = getattr(event.cursor_row_key, "value", event.cursor_row_key)
        if key:
            self.selected_task_id = int(key)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted):
        if hasattr(event, 'row_key') and event.row_key:
            key = getattr(event.row_key, "value", event.row_key)
            if key:
                self.selected_task_id = int(key)

    def _get_selected_id(self):
        """Get selected task ID from cursor or stored selection."""
        if self.selected_task_id:
            return self.selected_task_id
        table = self.query_one("#tasks-table", DataTable)
        cursor_row = table.cursor_row
        if cursor_row is not None and cursor_row < len(self.tasks):
            return self.tasks[cursor_row]["id"]
        return None

    def action_start_task(self):
        """Start the selected task (if any)."""
        task_id = self._get_selected_id()
        if not task_id:
            self.app.notify("Select a task first", severity="warning")
            return
        db.start_task(task_id)
        self.app.notify("Task started")
        self.refresh_tasks()

    def action_pause_task(self):
        """Pause the selected task (if any)."""
        task_id = self._get_selected_id()
        if not task_id:
            self.app.notify("Select a task first", severity="warning")
            return
        db.pause_task(task_id)
        self.app.notify("Task paused")
        self.refresh_tasks()

    def action_mark_done(self):
        """Mark the selected task as done."""
        task_id = self._get_selected_id()
        if not task_id:
            self.app.notify("Select a task first", severity="warning")
            return
        db.complete_task(task_id)
        self.app.notify("Task completed")
        self.refresh_tasks()

    def action_new_task(self):
        self.app.push_screen("task_form", None)

    def action_edit_task(self):
        task_id = self._get_selected_id()
        if task_id:
            self.app.push_screen("task_form", task_id)
        else:
            self.app.notify("Select a task first", severity="warning")

    def action_delete_task(self):
        task_id = self._get_selected_id()
        if self.show_archived:
            self.app.notify("Cannot delete archived tasks", severity="warning")
            return
        if not task_id:
            self.app.notify("Select a task first", severity="warning")
            return

        def do_delete():
            db.delete_task(task_id)
            self.app.notify("Task deleted")
            self.refresh_tasks()

        self.app.push_screen(
            ConfirmDialog("Delete this task?", do_delete, lambda: None)
        )

    def action_archive_task(self):
        task_id = self._get_selected_id()
        if self.show_archived:
            self.app.notify("Task already archived", severity="warning")
            return
        if not task_id:
            self.app.notify("Select a task first", severity="warning")
            return

        def do_archive():
            db.archive_task(task_id)
            self.app.notify("Task archived")
            self.refresh_tasks()

        self.app.push_screen(
            ConfirmDialog("Archive this task?", do_archive, lambda: None)
        )

    def action_view_details(self):
        task_id = self._get_selected_id()
        if task_id:
            self.app.push_screen("detail", task_id)
        else:
            self.app.notify("Select a task first", severity="warning")

    def action_toggle_archived(self):
        app = self.app
        app.show_archived = not app.show_archived
        self.show_archived = app.show_archived
        self.refresh_tasks()

    def action_quit(self):
        self.app.exit()

    def update_footer(self):
        """Update the footer with context-sensitive hints."""
        if self.show_archived:
            footer_text = "n: new | e: edit | d: delete | a: archive | Enter: details | s: start | p: pause | m: done | Tab: active | q: quit"
        else:
            footer_text = "n: new | e: edit | d: delete | a: archive | Enter: details | s: start | p: pause | m: done | Tab: archived | q: quit"

        self.query_one("#footer-hint", Static).update(footer_text)
