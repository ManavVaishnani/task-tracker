"""Task Form modal - add/edit tasks with TextArea and modern layout."""

import db
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import Button, TextArea, Label, Select, Static

PRIORITY_OPTIONS = [
    ("High", "high"),
    ("Medium", "medium"),
    ("Low", "low"),
]
STATUS_OPTIONS = [
    ("To Do", "todo"),
    ("In Progress", "in_progress"),
    ("Done", "done"),
    ("Archived", "archived"),
]


class TaskForm(ModalScreen):
    """Add/Edit task modal with form inputs."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
        Binding("ctrl+s", "save", "Save"),
    ]

    def __init__(self, task_id: int = None):
        super().__init__()
        self.task_id = task_id
        self.is_edit = task_id is not None
        self._priority = "medium"
        self._status = "todo"

    def compose(self):
        yield Static("━" * 40, id="form-header-deco")
        yield Static("  NEW TASK  " if not self.is_edit else "  EDIT TASK  ", id="form-title")
        yield Static("━" * 40, id="form-footer-deco")
        with Static(id="form-container"):
            yield Static("Description:", id="label-desc")
            yield TextArea(
                id="input-description",
                placeholder="Enter task description...",
                show_line_numbers=False,
                language=None,
            )
            yield Static("Link (optional):", id="label-link")
            yield TextArea(
                id="input-link",
                placeholder="https://...",
                show_line_numbers=False,
                language=None,
            )
            with Static(id="row-priority"):
                yield Static("Priority:", id="label-priority")
                yield Select(PRIORITY_OPTIONS, id="select-priority")
            with Static(id="row-status"):
                yield Static("Status:", id="label-status")
                yield Select(STATUS_OPTIONS, id="select-status")
            yield Label("", id="form-error")
            with Static(id="button-row"):
                yield Button("  Save  ", id="btn-save", variant="primary")
                yield Button("Cancel", id="btn-cancel", variant="default")

    def on_mount(self):
        if self.is_edit:
            task = db.get_task_by_id(self.task_id)
            if task:
                self.query_one("#input-description", TextArea).text = task.get(
                    "description", ""
                )
                self.query_one("#input-link", TextArea).text = task.get("link") or ""
                self._priority = task.get("priority", "medium")
                self._status = task.get("status", "todo")
        else:
            self._priority = "medium"
            self._status = "todo"
        self.query_one("#select-priority", Select).value = self._priority
        self.query_one("#select-status", Select).value = self._status
        self.query_one("#input-description", TextArea).focus()
        self.query_one("#form-error", Label).update("")

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "btn-cancel":
            self.action_cancel()
            return
        if event.button.id == "btn-save":
            self.action_save()

    def action_save(self):
        desc_input = self.query_one("#input-description", TextArea)
        link_input = self.query_one("#input-link", TextArea)
        priority_select = self.query_one("#select-priority", Select)
        status_select = self.query_one("#select-status", Select)
        error_label = self.query_one("#form-error", Label)

        desc = desc_input.text.strip()
        link = link_input.text.strip() if link_input.text.strip() else None
        priority = priority_select.value
        status = status_select.value

        if not desc:
            error_label.update("Description cannot be empty!")
            return
        if link and not link.startswith(("http://", "https://")):
            error_label.update("Link must start with http:// or https://")
            return
        if priority not in {"high", "medium", "low"}:
            error_label.update("Invalid priority value.")
            return
        if status not in {"todo", "in_progress", "done", "archived"}:
            error_label.update("Invalid status value.")
            return

        try:
            if self.is_edit:
                db.update_task(self.task_id, desc, link, priority)
                task = db.get_task_by_id(self.task_id)
                if task and task.get("status") != status:
                    if status == "in_progress":
                        db.start_task(self.task_id)
                    elif status == "todo":
                        db.pause_task(self.task_id)
                    elif status == "done":
                        db.complete_task(self.task_id)
                    elif status == "archived":
                        db.archive_task(self.task_id)
                self.app.notify("Task updated", severity="information")
            else:
                new_id = db.create_task(desc, link, priority)
                if status == "in_progress":
                    db.start_task(new_id)
                elif status == "done":
                    db.complete_task(new_id)
                elif status == "archived":
                    db.archive_task(new_id)
                self.app.notify("Task created", severity="information")
            self.app.pop_screen()
            app = self.app
            if hasattr(app, "refresh_list"):
                app.refresh_list()
        except Exception as e:
            error_label.update(f"Error: {str(e)}")

    def action_cancel(self):
        self.app.pop_screen()