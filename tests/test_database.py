import tempfile
import unittest
from pathlib import Path
from database.database import Database


class DatabaseTests(unittest.TestCase):
    def test_create_insert_update_delete(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Database(Path(folder) / "tasks.db")
            task = db.add_task({"title": "Test", "description": "", "category": "Other", "priority": "Medium", "due_date": "", "status": "Pending", "created_at": "2026-01-01T00:00:00", "completed_at": None})
            self.assertEqual(db.get_task(task["id"])["title"], "Test")
            task["title"] = "Changed"; self.assertTrue(db.update_task(task["id"], task))
            self.assertEqual(db.get_all_tasks()[0]["title"], "Changed")
            self.assertTrue(db.delete_task(task["id"])); self.assertEqual(db.get_all_tasks(), [])

    def test_old_database_is_migrated_with_due_time(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "old.db"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT, category TEXT, priority TEXT, due_date TEXT, status TEXT, created_at TEXT, completed_at TEXT)")
            connection.commit(); connection.close()
            db = Database(path)
            with db.connect() as connection:
                columns = {row["name"] for row in connection.execute("PRAGMA table_info(tasks)")}
            self.assertIn("due_time", columns)

    def test_old_game_score_table_is_migrated(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "old_scores.db"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE game_scores (id INTEGER PRIMARY KEY AUTOINCREMENT, player_name TEXT NOT NULL, score INTEGER NOT NULL, played_at TEXT NOT NULL)")
            connection.execute("INSERT INTO game_scores (player_name, score, played_at) VALUES ('Classic', 10, '2026-01-01T00:00:00')")
            connection.commit(); connection.close()
            db = Database(path)
            scores = db.get_game_scores("Word Chain")
            self.assertEqual(len(scores), 1)
            self.assertEqual(scores[0]["player_name"], "Classic")

