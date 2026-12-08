"""Validation and display helpers."""
from datetime import date, datetime, time

CATEGORIES = ("College", "Personal", "Work", "Shopping", "Other")
PRIORITIES = ("High", "Medium", "Low")


def validate_task(title, due_date, category, priority, due_time="", allow_existing_past=False):
    if not title or not title.strip():
        raise ValueError("Please enter a task title.")
    if category not in CATEGORIES:
        raise ValueError("Choose a valid category.")
    if priority not in PRIORITIES:
        raise ValueError("Choose a valid priority.")
    if due_date:
        try:
            parsed_date = date.fromisoformat(due_date)
        except ValueError as error:
            raise ValueError("Due date must use YYYY-MM-DD.") from error
        if due_date != parsed_date.isoformat():
            raise ValueError("Due date must use YYYY-MM-DD.")
        if due_time:
            try:
                parsed_time = time.fromisoformat(due_time)
            except ValueError as error:
                raise ValueError("Due time must use 24-hour HH:MM format.") from error
            if len(due_time) != 5:
                raise ValueError("Due time must use 24-hour HH:MM format.")
        else:
            parsed_time = time(23, 59)
        if not allow_existing_past and datetime.combine(parsed_date, parsed_time) < datetime.now().replace(second=0, microsecond=0):
            raise ValueError("Choose a due date and time that is not in the past.")
    elif due_time:
        raise ValueError("Choose a due date before entering a due time.")


def is_overdue(task):
    if task.get("status") != "Pending" or not task.get("due_date"):
        return False
    due = datetime.fromisoformat(task["due_date"] + "T" + (task.get("due_time") or "23:59"))
    return due < datetime.now()


def countdown_text(task, now=None):
    if task.get("status") == "Completed":
        return "Completed"
    if not task.get("due_date"):
        return "No deadline set"
    now = now or datetime.now()
    due = datetime.fromisoformat(task["due_date"] + "T" + (task.get("due_time") or "23:59"))
    seconds = int((due - now).total_seconds())
    if seconds < 0:
        seconds = abs(seconds)
        label = "Overdue by "
    else:
        label = "Due in "
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    if days:
        return f"{label}{days}d {hours:02}h {minutes:02}m"
    return f"{label}{hours:02}h {minutes:02}m {seconds:02}s"

