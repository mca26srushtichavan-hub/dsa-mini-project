"""Coordinates validation, SQLite, and all five custom DSA components."""
from datetime import datetime
from dsa.data_structures import LinkedList, Stack, Queue, HashTable
from dsa.sorting_algorithms import merge_sort, task_sort_key
from shared.utils import validate_task


class TaskManager:
    def __init__(self, database):
        self.database = database
        self.tasks = LinkedList()
        self.undo_stack = Stack()
        self.task_queue = Queue()
        self.task_index = HashTable()
        self.refresh()

    def refresh(self):
        self.tasks.clear(); self.task_queue.clear(); self.task_index = HashTable()
        for task in self.database.get_all_tasks():
            self.tasks.insert(task); self.task_index.insert(task["id"], task)
            if task["status"] == "Pending": self.task_queue.enqueue(task["id"])

    def all_tasks(self): return self.tasks.display()

    def add_task(self, title, description="", category="Other", priority="Medium", due_date="", due_time=""):
        validate_task(title, due_date, category, priority, due_time)
        task = {"title": title.strip(), "description": description.strip(), "category": category,
                "priority": priority, "due_date": due_date, "due_time": due_time, "status": "Pending",
                "created_at": datetime.now().isoformat(timespec="seconds"), "completed_at": None}
        task = self.database.add_task(task); self.tasks.insert(task); self.task_index.insert(task["id"], task)
        self.task_queue.enqueue(task["id"])
        return task

    def edit_task(self, task_id, title, description="", category="Other", priority="Medium", due_date="", due_time=""):
        old = self.task_index.search(task_id)
        if old is None: raise KeyError("Task not found.")
        validate_task(title, due_date, category, priority, due_time,
                      allow_existing_past=(due_date == old.get("due_date", "") and due_time == old.get("due_time", "")))
        task = dict(old, title=title.strip(), description=description.strip(), category=category, priority=priority, due_date=due_date, due_time=due_time)
        self.database.update_task(task_id, task); self.refresh()
        return self.task_index.search(task_id)

    def delete_task(self, task_id):
        task = self.task_index.search(task_id)
        if task is None: return False
        self.database.delete_task(task_id); self.undo_stack.push(task); self.refresh()
        return True

    def undo_delete(self):
        task = self.undo_stack.peek()
        if task is None: return None
        task = dict(task); task.pop("id", None)
        restored = self.database.add_task(task)
        self.undo_stack.pop()
        self.refresh()
        return restored

    def complete_task(self, task_id):
        task = self.task_index.search(task_id)
        if task is None: raise KeyError("Task not found.")
        task = dict(task); task["status"] = "Completed"
        task["completed_at"] = datetime.now().isoformat(timespec="seconds")
        self.database.update_task(task_id, task); self.refresh()
        return self.task_index.search(task_id)

    def get_task(self, task_id): return self.task_index.search(task_id)

    def next_pending(self):
        while not self.task_queue.is_empty():
            task_id = self.task_queue.peek(); task = self.task_index.search(task_id)
            if task and task["status"] == "Pending": return task
            self.task_queue.dequeue()
        return None

    def process_next(self):
        task = self.next_pending()
        if task is None: return None
        self.task_queue.dequeue()
        return task

    def query(self, search="", status="All", category="All", priority="All", sort_by="created_at"):
        tasks = self.tasks.display()
        term = search.casefold().strip()
        tasks = [t for t in tasks if term in t["title"].casefold()]
        if status != "All": tasks = [t for t in tasks if t["status"] == status]
        if category != "All": tasks = [t for t in tasks if t["category"] == category]
        if priority != "All": tasks = [t for t in tasks if t["priority"] == priority]
        return merge_sort(tasks, lambda task: task_sort_key(task, sort_by))

    def dashboard(self):
        tasks = self.tasks.display(); total = len(tasks)
        completed = sum(t["status"] == "Completed" for t in tasks)
        pending = total - completed
        from shared.utils import is_overdue
        return {"total": total, "pending": pending, "completed": completed,
                "overdue": sum(is_overdue(t) for t in tasks),
                "completion": round(completed * 100 / total) if total else 0}

