from textual.screen import Screen
from textual.widgets import Static, Input, Select, Button
from textual.events import Click
import db

class TaskForm(Screen):
    def __init__(self, task_id: int = None):
        super().__init__()
        self.task_id = task_id
        self.is_edit = task_id is not None

    def compose(self):
        title = "Edit Task" if self.is_edit else "New Task"
        yield Static(title, id="form-title")
        yield Input(placeholder="Description", id="input-description")
        yield Input(placeholder="Link (optional)", id="input-link")
        yield Static("Select Priority:", id="label-priority")
        yield Select(
            options=[("High", "high"), ("Medium", "medium"), ("Low", "low")],
            value="medium",
            id="select-priority"
        )
        yield Static("", id="error-message")
        with Static(id="button-group"):
            yield Button("Save", id="btn-save", variant="primary")
            yield Button("Cancel", id="btn-cancel", variant="default")

    def on_mount(self):
        if self.is_edit:
            task = db.get_task_by_id(self.task_id)
            if task:
                self.query_one("#input-description", Input).value = task["description"]
                self.query_one("#input-link", Input).value = task.get("link") or ""
                self.query_one("#select-priority", Select).value = task.get("priority", "medium")

    def on_button_pressed(self, event: Button.Pressed):
        button_id = event.button.id
        
        if button_id == "btn-cancel":
            self.app.pop_screen()
            return
        
        if button_id == "btn-save":
            self.save_task()

    def save_task(self):
        desc_input = self.query_one("#input-description", Input)
        link_input = self.query_one("#input-link", Input)
        priority_select = self.query_one("#select-priority", Select)
        
        description = desc_input.value.strip()
        link = link_input.value.strip() or None
        priority = priority_select.value or "medium"
        
        error_msg = self.query_one("#error-message", Static)
        
        if not description:
            error_msg.update("Description cannot be empty")
            error_msg.display = True
            return
        
        error_msg.display = False
        
        if self.is_edit:
            db.update_task(self.task_id, description, link, priority)
        else:
            new_id = db.create_task(description, link, priority)
        
        try:
            from screens.list_view import ListView
            list_screen = self.app.screen_stack[0]
            if isinstance(list_screen, ListView):
                list_screen.refresh_tasks()
        except:
            pass
        
        self.app.pop_screen()

    def key_escape(self):
        self.app.pop_screen()