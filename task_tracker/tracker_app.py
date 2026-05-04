from textual.app import App, ComposeResult
from textual.driver import Driver
from textual.screen import Screen
from textual import work
import db
from screens.list_view import ListView
from screens.detail_view import DetailView
from screens.task_form import TaskForm

class TaskTrackerApp(App):
    CSS_PATH = "styles/app.tcss"
    SCREENS = {
        "list": ListView,
        "detail": DetailView,
        "task_form": TaskForm,
    }

    def __init__(self, driver_class: type[Driver] | None = None, **kwargs):
        super().__init__(driver_class, **kwargs)
        self.show_archived = False

    def on_mount(self) -> None:
        db.init_db()
        db.fix_in_progress_on_startup()
        self.push_screen("list")

    def push_screen(self, screen: str | Screen, *args, **kwargs) -> Screen:
        if isinstance(screen, str):
            screen_class = self.SCREENS.get(screen)
            if screen_class:
                screen = screen_class(*args, **kwargs)
            else:
                raise ValueError(f"Unknown screen: {screen}")
        return super().push_screen(screen)

    def switch_mode(self, show_archived: bool):
        self.show_archived = show_archived
        try:
            current = self.screen
            if isinstance(current, ListView):
                current.refresh_tasks()
        except:
            pass