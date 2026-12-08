"""Manual merge sort for demonstrating O(n log n) sorting."""

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def merge_sort(items, key, reverse=False):
    """Return a new list sorted by key, using merge sort (O(n log n))."""
    if len(items) < 2:
        return list(items)
    middle = len(items) // 2
    left = merge_sort(items[:middle], key, reverse)
    right = merge_sort(items[middle:], key, reverse)
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        take_left = a >= b if reverse else a <= b
        if take_left:
            result.append(left[i]); i += 1
        else:
            result.append(right[j]); j += 1
    return result + left[i:] + right[j:]


def task_sort_key(task, field):
    if field == "priority":
        return PRIORITY_ORDER.get(task.get("priority"), 3)
    if field == "due_date":
        return (task.get("due_date") or "9999-12-31") + "T" + (task.get("due_time") or "23:59")
    return task.get("created_at", "")

