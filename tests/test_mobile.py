import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from frontend import mobile_app
from database.database import Database
from backend.task_manager import TaskManager


class MobilePageTests(unittest.TestCase):
    def test_responsive_page_has_task_form_and_countdown(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = TaskManager(Database(Path(folder) / "mobile.db"))
            manager.add_task("Phone task", category="Personal", priority="High", due_date="2030-02-01", due_time="09:15")
            with patch.object(mobile_app, "manager", manager):
                html = mobile_app.render()
            self.assertIn('name="due_date"', html)
            self.assertIn('name="due_time"', html)
            self.assertIn("Phone task", html)
            self.assertIn("setInterval(tick,1000)", html)
            self.assertIn("viewport", html)

