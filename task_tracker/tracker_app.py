"""Task Tracker App - Main application class."""
from textual.app import App
from textual.screen import Screen
from textual.reactive import reactive
import db
from screens.list_view import ListView
from screens.detail_view import DetailView
from screens.task_form import TaskForm

class TaskTrackerApp(App):
    """Main application class for the Task Tracker TUI."""
    CSS_PATH = "styles/app.tcss"
    SCREENS = {
        "list": ListView,
        "detail": DetailView,
        "task_form": TaskForm,
    }

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.show_archived = False
        self.running_id: int | None = None

    def on_mount(self) -> None:
        """Initialize app on startup - heals stale state."""
        db.init_db()
        db.fix_in_progress_on_startup()
        self.running_id = db.get_running_task_id()
        self.set_interval(1, self._tick_timer)
        self.push_screen("list")

    def _tick_timer(self) -> None:
        """Live-update timer for running task."""
        if self.running_id is not None:
            try:
                from screens.list_view import ListView
                current = self.screen
                if isinstance(current, ListView):
                    current.refresh_tasks()
            except Exception:
                pass

    def push_screen(self, screen: str | Screen, *args, **kwargs) -> Screen:
        """Push a screen by name or instance."""
        if isinstance(screen, str):
            screen_class = self.SCREENS.get(screen)
            if screen_class:
                screen = screen_class(*args, **kwargs)
            else:
                raise ValueError(f"Unknown screen: {screen}")
        return super().push_screen(screen)

    def switch_mode(self, show_archived: bool) -> None:
        """Switch between active and archived views."""
        self.show_archived = show_archived
        try:
            current = self.screen
            if isinstance(current, ListView):
                current.refresh_tasks()
        except Exception:
            pass

    def refresh_list(self) -> None:
        """Refresh the list view after CRUD operations."""
        try:
            current = self.screen
            if isinstance(current, ListView):
                current.refresh_tasks()
        except Exception:
            pass