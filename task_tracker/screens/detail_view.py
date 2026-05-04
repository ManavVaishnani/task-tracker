from textual.screen import Screen
from textual.widgets import Static, Button
from textual.events import Click
from textual.reactive import reactive
import db

class DetailView(Screen):
    task_id = reactive(None)
    task = reactive(None)
    
    def __init__(self, task_id: int):
        super().__init__()
        self.task_id = task_id
        self.timer = None

    def compose(self):
        yield Static("", id="detail-description")
        yield Static("", id="detail-link")
        yield Static("", id="detail-priority")
        yield Static("", id="detail-status")
        yield Static("", id="detail-created")
        yield Static("", id="detail-started")
        yield Static("", id="detail-ended")
        yield Static("", id="detail-time")
        with Static(id="button-row"):
            yield Button("Start", id="btn-start")
            yield Button("Pause", id="btn-pause")
            yield Button("Mark Done", id="btn-done")
            yield Button("Archive", id="btn-archive")
            yield Button("Unarchive", id="btn-unarchive")
            yield Button("Edit", id="btn-edit")
            yield Button("Back", id="btn-back")

    def on_mount(self):
        self.load_task()
        
    def load_task(self):
        self.task = db.get_task_by_id(self.task_id)
        if self.task:
            self.update_display()
            self.update_buttons()
            self.start_timer()

    def update_display(self):
        task = self.task
        
        self.query_one("#detail-description", Static).update(
            f"Description:\n{task['description']}"
        )
        
        link = task.get("link") or "N/A"
        self.query_one("#detail-link", Static).update(f"Link: {link}")
        
        priority = task["priority"].upper()
        self.query_one("#detail-priority", Static).update(f"Priority: [{priority}]")
        
        status = task["status"].upper().replace("_", " ")
        self.query_one("#detail-status", Static).update(f"Status: [{status}]")
        
        created = task.get("created_at", "N/A")
        self.query_one("#detail-created", Static).update(f"Created: {created}")
        
        started = task.get("started_at") or "N/A"
        self.query_one("#detail-started", Static).update(f"Started: {started}")
        
        ended = task.get("ended_at") or "N/A"
        self.query_one("#detail-ended", Static).update(f"Ended: {ended}")
        
        elapsed = db.get_elapsed_time(task)
        time_str = db.format_time(elapsed)
        self.query_one("#detail-time", Static).update(f"Time Tracked: {time_str}")

    def update_buttons(self):
        task = self.task
        status = task["status"]
        
        btn_start = self.query_one("#btn-start", Button)
        btn_pause = self.query_one("#btn-pause", Button)
        btn_done = self.query_one("#btn-done", Button)
        btn_archive = self.query_one("#btn-archive", Button)
        btn_unarchive = self.query_one("#btn-unarchive", Button)
        btn_edit = self.query_one("#btn-edit", Button)
        
        if status == "archived":
            btn_start.display = False
            btn_pause.display = False
            btn_done.display = False
            btn_archive.display = False
            btn_unarchive.display = True
            btn_edit.display = True
        elif status == "done":
            btn_start.display = False
            btn_pause.display = False
            btn_done.display = False
            btn_archive.display = True
            btn_unarchive.display = False
            btn_edit.display = True
        elif status == "in_progress":
            btn_start.display = False
            btn_pause.display = True
            btn_done.display = True
            btn_archive.display = False
            btn_unarchive.display = False
            btn_edit.display = True
        else:
            btn_start.display = True
            btn_pause.display = False
            btn_done.display = True
            btn_archive.display = False
            btn_unarchive.display = False
            btn_edit.display = True

    def start_timer(self):
        if self.timer:
            self.timer.stop()
        
        if self.task and self.task["status"] == "in_progress":
            self.timer = self.set_interval(1, self.tick_timer)
        else:
            self.timer = None

    def tick_timer(self):
        if self.task and self.task["status"] == "in_progress":
            self.task = db.get_task_by_id(self.task_id)
            self.update_display()

    def on_button_pressed(self, event: Button.Pressed):
        button_id = event.button.id
        
        if button_id == "btn-back":
            self.app.pop_screen()
            return
        
        if not self.task:
            return
        
        task_id = self.task_id
        
        if button_id == "btn-start":
            db.start_task(task_id)
        elif button_id == "btn-pause":
            db.pause_task(task_id)
        elif button_id == "btn-done":
            db.complete_task(task_id)
        elif button_id == "btn-archive":
            db.archive_task(task_id)
        elif button_id == "btn-unarchive":
            db.unarchive_task(task_id)
        elif button_id == "btn-edit":
            self.app.push_screen("task_form", task_id)
            return
        
        self.task = db.get_task_by_id(task_id)
        self.update_display()
        self.update_buttons()
        self.start_timer()
        
        try:
            from screens.list_view import ListView
            list_screen = self.app.screen_stack[0]
            if isinstance(list_screen, ListView):
                list_screen.refresh_tasks()
        except:
            pass

    def key_escape(self):
        self.app.pop_screen()