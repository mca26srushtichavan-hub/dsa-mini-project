import unittest
from dsa.sorting_algorithms import merge_sort


class MergeSortTests(unittest.TestCase):
    def test_merge_sort(self):
        self.assertEqual(merge_sort([4, 1, 3, 2], lambda x: x), [1, 2, 3, 4])
        self.assertEqual(merge_sort([4, 1, 3, 2], lambda x: x, reverse=True), [4, 3, 2, 1])
        self.assertEqual(merge_sort([], lambda x: x), [])

