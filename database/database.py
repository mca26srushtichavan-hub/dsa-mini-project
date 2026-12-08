"""SQLite persistence layer. The database is created automatically."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager


class Database:
    def __init__(self, db_path=None):
        self.db_path = str(db_path or Path(__file__).resolve().parent.parent / "todo_manager.db")
        self.initialize()

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        with self.connect() as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL, description TEXT, category TEXT,
                priority TEXT, due_date TEXT, due_time TEXT DEFAULT '', status TEXT, created_at TEXT,
                completed_at TEXT)""")
            connection.execute("""CREATE TABLE IF NOT EXISTS game_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                game_name TEXT NOT NULL DEFAULT 'Word Chain',
                played_at TEXT NOT NULL)""")
            connection.execute("""CREATE TABLE IF NOT EXISTS used_word_puzzles (
                word TEXT PRIMARY KEY,
                last_seen TEXT NOT NULL)""")
            score_columns = {row["name"] for row in connection.execute("PRAGMA table_info(game_scores)")}
            if "game_name" not in score_columns:
                connection.execute("ALTER TABLE game_scores ADD COLUMN game_name TEXT NOT NULL DEFAULT 'Word Chain'")
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(tasks)")}
            if "due_time" not in columns:
                connection.execute("ALTER TABLE tasks ADD COLUMN due_time TEXT DEFAULT ''")

    @staticmethod
    def _task(row): return dict(row) if row else None

    def add_task(self, task):
        fields = ("title", "description", "category", "priority", "due_date", "due_time", "status", "created_at", "completed_at")
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO tasks (title, description, category, priority, due_date, due_time, status, created_at, completed_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                tuple(task.get(field) for field in fields))
            task_id = cursor.lastrowid
        return self.get_task(task_id)

    def get_task(self, task_id):
        with self.connect() as connection:
            return self._task(connection.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone())

    def get_all_tasks(self):
        with self.connect() as connection:
            return [dict(row) for row in connection.execute("SELECT * FROM tasks ORDER BY id")]

    def update_task(self, task_id, task):
        fields = ("title", "description", "category", "priority", "due_date", "due_time", "status", "created_at", "completed_at")
        with self.connect() as connection:
            cursor = connection.execute("UPDATE tasks SET title=?, description=?, category=?, priority=?, due_date=?, due_time=?, status=?, created_at=?, completed_at=? WHERE id=?",
                                        tuple(task.get(field) for field in fields) + (task_id,))
        return cursor.rowcount > 0

    def delete_task(self, task_id):
        with self.connect() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0

    def add_game_score(self, player_name, score, played_at, game_name="Word Chain"):
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO game_scores (player_name, score, game_name, played_at) VALUES (?, ?, ?, ?)",
                (player_name, score, game_name, played_at))
            score_id = cursor.lastrowid
        with self.connect() as connection:
            return dict(connection.execute("SELECT * FROM game_scores WHERE id = ?", (score_id,)).fetchone())

    def get_game_scores(self, game_name=None):
        with self.connect() as connection:
            if game_name is None:
                rows = connection.execute("SELECT * FROM game_scores")
            else:
                rows = connection.execute("SELECT * FROM game_scores WHERE game_name = ?", (game_name,))
            return [dict(row) for row in rows]

    def get_used_word_puzzles(self):
        with self.connect() as connection:
            return [row["word"] for row in connection.execute("SELECT word FROM used_word_puzzles")]

    def mark_word_puzzle_used(self, word, last_seen):
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO used_word_puzzles (word, last_seen) VALUES (?, ?) "
                "ON CONFLICT(word) DO UPDATE SET last_seen = excluded.last_seen",
                (word, last_seen))

    def clear_used_word_puzzles(self):
        with self.connect() as connection:
            connection.execute("DELETE FROM used_word_puzzles")


