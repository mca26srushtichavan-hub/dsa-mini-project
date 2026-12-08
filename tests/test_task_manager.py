import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from database.database import Database
from backend.task_manager import TaskManager


class TaskManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.temp.name) / "test.db")
        self.manager = TaskManager(self.db)

    def tearDown(self): self.temp.cleanup()

    def test_crud_undo_search_filter_sort_queue(self):
        first = self.manager.add_task("Assignment", "Essay", "College", "High", "2030-02-01")
        second = self.manager.add_task("Groceries", "", "Shopping", "Low", "")
        self.assertEqual(self.manager.get_task(first["id"])["title"], "Assignment")
        edited = self.manager.edit_task(second["id"], "Market", "milk", "Personal", "Medium", "")
        self.assertEqual(edited["title"], "Market")
        self.assertEqual([t["title"] for t in self.manager.query("mark", category="Personal")], ["Market"])
        self.assertEqual(self.manager.next_pending()["id"], first["id"])
        self.assertEqual(self.manager.process_next()["id"], first["id"])
        self.assertEqual(self.manager.next_pending()["id"], second["id"])
        self.manager.complete_task(first["id"])
        self.assertEqual(self.manager.dashboard()["completed"], 1)
        self.assertTrue(self.manager.delete_task(first["id"]))
        self.assertTrue(self.manager.delete_task(second["id"]))
        restored = self.manager.undo_delete()
        self.assertEqual(restored["title"], "Market")
        self.assertEqual(self.manager.undo_delete()["title"], "Assignment")

    def test_validation_and_persistence(self):
        with self.assertRaises(ValueError): self.manager.add_task("  ")
        with self.assertRaises(ValueError): self.manager.add_task("Bad date", due_date="yesterday")
        task = self.manager.add_task("Repeat")
        restarted = TaskManager(Database(self.db.db_path))
        self.assertEqual(restarted.get_task(task["id"])["title"], "Repeat")
        with self.assertRaises(KeyError): restarted.complete_task(99999)

    def test_due_date_time_validation_and_edit(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        with self.assertRaises(ValueError): self.manager.add_task("Past date", due_date=yesterday)
        with self.assertRaises(ValueError): self.manager.add_task("Time without date", due_time="12:00")
        with self.assertRaises(ValueError): self.manager.add_task("Bad time", due_date="2030-02-01", due_time="25:00")
        task = self.manager.add_task("Timed", due_date="2030-02-01", due_time="09:30")
        self.assertEqual(task["due_time"], "09:30")
        edited = self.manager.edit_task(task["id"], "Timed task", due_date="2030-02-01", due_time="10:30")
        self.assertEqual(edited["due_time"], "10:30")


