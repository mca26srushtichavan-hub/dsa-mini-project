"""Beginner-friendly custom data structures used by Smart To-Do."""


class Node:
    def __init__(self, task):
        self.task = task
        self.next = None


class LinkedList:
    """Singly linked list holding task dictionaries in insertion order."""
    def __init__(self):
        self.head = None
        self.length = 0

    def insert(self, task):
        node = Node(task)
        if self.head is None:
            self.head = node
        else:
            current = self.head
            while current.next:
                current = current.next
            current.next = node
        self.length += 1

    def insert_front(self, task):
        """Add a node at the head in O(1) time."""
        node = Node(task)
        node.next = self.head
        self.head = node
        self.length += 1

    def delete(self, task_id):
        previous, current = None, self.head
        while current:
            if current.task["id"] == task_id:
                if previous:
                    previous.next = current.next
                else:
                    self.head = current.next
                self.length -= 1
                return current.task
            previous, current = current, current.next
        return None

    def search(self, task_id):
        current = self.head
        while current:
            if current.task["id"] == task_id:
                return current.task
            current = current.next
        return None

    def display(self):
        result, current = [], self.head
        while current:
            result.append(current.task)
            current = current.next
        return result

    def clear(self):
        self.head, self.length = None, 0


class Stack:
    def __init__(self):
        self._items = []

    def push(self, item): self._items.append(item)
    def pop(self): return self._items.pop() if self._items else None
    def peek(self): return self._items[-1] if self._items else None
    def is_empty(self): return len(self._items) == 0


class Queue:
    def __init__(self):
        self._items = []

    def enqueue(self, item): self._items.append(item)
    def dequeue(self): return self._items.pop(0) if self._items else None
    def peek(self): return self._items[0] if self._items else None
    def is_empty(self): return len(self._items) == 0
    def size(self): return len(self._items)
    def clear(self): self._items.clear()


class HashTable:
    """Integer-keyed hash table using separate chaining for collisions."""
    def __init__(self, capacity=17):
        self.capacity = capacity
        self._buckets = [[] for _ in range(capacity)]

    def _index(self, key): return hash(key) % self.capacity

    def insert(self, key, value):
        bucket = self._buckets[self._index(key)]
        for pair in bucket:
            if pair[0] == key:
                pair[1] = value
                return
        bucket.append([key, value])

    def search(self, key):
        for stored_key, value in self._buckets[self._index(key)]:
            if stored_key == key:
                return value
        return None

    def delete(self, key):
        bucket = self._buckets[self._index(key)]
        for index, pair in enumerate(bucket):
            if pair[0] == key:
                return bucket.pop(index)[1]
        return None


