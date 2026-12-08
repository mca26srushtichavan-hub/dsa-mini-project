import unittest
from dsa.data_structures import LinkedList, Stack, Queue, HashTable


class DataStructureTests(unittest.TestCase):
    def test_linked_list_insert_search_delete(self):
        linked = LinkedList(); a = {"id": 1}; b = {"id": 2}
        linked.insert(a); linked.insert(b)
        self.assertEqual(linked.display(), [a, b]); self.assertEqual(linked.search(2), b)
        self.assertEqual(linked.delete(1), a); self.assertEqual(linked.display(), [b])

    def test_stack_and_queue(self):
        stack = Stack(); self.assertTrue(stack.is_empty()); stack.push("old"); stack.push("new")
        self.assertEqual(stack.peek(), "new"); self.assertEqual(stack.pop(), "new"); self.assertEqual(stack.pop(), "old")
        queue = Queue(); queue.enqueue(1); queue.enqueue(2)
        self.assertEqual(queue.peek(), 1); self.assertEqual(queue.dequeue(), 1); self.assertEqual(queue.dequeue(), 2)

    def test_hash_table_chaining_and_delete(self):
        table = HashTable(capacity=2); table.insert(1, "one"); table.insert(3, "three")
        self.assertEqual(table.search(1), "one"); self.assertEqual(table.search(3), "three")
        self.assertEqual(table.delete(1), "one"); self.assertIsNone(table.search(1))

