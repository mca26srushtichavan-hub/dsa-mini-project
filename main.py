"""Application entry point."""
from database.database import Database
from backend.task_manager import TaskManager
from frontend.ui import TodoApp


def main():
    TodoApp(TaskManager(Database())).mainloop()


if __name__ == "__main__":
    main()

