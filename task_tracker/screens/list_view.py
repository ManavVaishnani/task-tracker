from textual.screen import Screen
from textual.widgets import DataTable, Static, Button
from textual.events import Click, Mount
from textual.reactive import reactive
import db

class ConfirmDialog(Screen):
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


class ListView(Screen):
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
        table = self.query_one("#tasks-table", DataTable)
        table.add_columns("ID", "Description", "Priority", "Status", "Time Tracked")
        self.refresh_tasks()
        
        app = self.app
        if hasattr(app, "show_archived"):
            self.show_archived = app.show_archived
        else:
            self.show_archived = False
        
        self.update_footer()

    def refresh_tasks(self):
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
            
            if task["status"] == "in_progress":
                self.running_task = task
                
            table.add_row(
                task["id"],
                task["description"][:50] + ("..." if len(task["description"]) > 50 else ""),
                f"[{priority}]",
                f"[{status}]",
                time_str,
            )
        
        self.update_colors()
        self.start_timer()

    def update_colors(self):
        table = self.query_one("#tasks-table", DataTable)
        rows = list(table.rows.values())
        
        for i, row in enumerate(rows):
            if i < len(self.tasks):
                task = self.tasks[i]
                status = task["status"]
                
                if status == "in_progress":
                    table.stream_styles[row.key, "color"] = "green"
                elif status == "done":
                    table.stream_styles[row.key, "color"] = "grey"
                else:
                    table.stream_styles[row.key, "color"] = "white"

    def start_timer(self):
        if self.timer:
            self.timer.stop()
        
        if self.running_task:
            self.timer = self.set_interval(1, self.tick_timer)
        else:
            self.timer = None

    def tick_timer(self):
        if self.running_task:
            table = self.query_one("#tasks-table", DataTable)
            elapsed = db.get_elapsed_time(self.running_task)
            time_str = db.format_time(elapsed)
            
            row_index = self.tasks.index(self.running_task)
            rows = list(table.rows.values())
            if row_index < len(rows):
                table.update_cell_at(rows[row_index].key, "Time Tracked", time_str)

    def on_data_table_row_selected(self, event: DataTable.RowSelected):
        self.selected_task_id = event.cursor_row_key.value

    def key_n(self):
        self.app.push_screen("task_form", None)

    def key_e(self):
        if self.selected_task_id:
            self.app.push_screen("task_form", self.selected_task_id)

    def key_d(self):
        if self.selected_task_id and not self.show_archived:
            def do_delete():
                db.delete_task(self.selected_task_id)
                self.refresh_tasks()
            
            self.app.push_screen(ConfirmDialog(
                "Delete this task?",
                do_delete,
                lambda: None
            ))

    def key_a(self):
        if self.selected_task_id and not self.show_archived:
            def do_archive():
                db.archive_task(self.selected_task_id)
                self.refresh_tasks()
            
            self.app.push_screen(ConfirmDialog(
                "Archive this task?",
                do_archive,
                lambda: None
            ))

    def key_enter(self):
        if self.selected_task_id:
            self.app.push_screen("detail", self.selected_task_id)

    def key_tab(self):
        app = self.app
        app.show_archived = not app.show_archived
        self.show_archived = app.show_archived
        self.refresh_tasks()
        self.update_footer()

    def key_q(self):
        self.app.exit()

    def update_footer(self):
        if self.show_archived:
            footer_text = "n: new | e: edit | d: delete | a: archive | Enter: details | Tab: switch to Active | q: quit"
        else:
            footer_text = "n: new | e: edit | d: delete | a: archive | Enter: details | Tab: show Archived | q: quit"
        
        self.query_one("#footer-hint", Static).update(footer_text)