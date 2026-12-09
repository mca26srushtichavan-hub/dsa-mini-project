# DSA Concepts in Smart To-Do

## 1. Singly linked list

A linked list is a chain of nodes. Each node stores a task and a link to the next node. It keeps the app's in-memory task collection in `LinkedList` (`dsa/data_structures.py`). For example, adding task A then B links `A → B`. Traversal is O(n); insertion at the tail and search are O(n), and deleting a known ID is O(n). During viva, add two tasks and explain how `display()` follows each `next` reference.

## 2. Stack

A stack follows Last In, First Out. `Stack` stores deleted task snapshots; `TaskManager.delete_task()` pushes and `undo_delete()` pops the newest deletion. Example: delete A, then B; Undo restores B first. Push and pop are O(1). Demonstrate by deleting two tasks and pressing Undo twice.

## 3. Queue

A queue follows First In, First Out. `Queue` stores pending task IDs in creation order. `next_pending()` shows the front item and the UI's Next pending task button displays it. Enqueue is O(1); this simple list-backed dequeue is O(n). Example: enqueue A then B; A is next. Complete or delete actions rebuild the active queue from pending tasks so inactive records are excluded. Demonstrate by adding two pending tasks and checking which is shown first.

## 4. Hash table with chaining

A hash table uses a key to locate a bucket. When keys land in the same bucket, chaining stores both key-value pairs in that bucket. `HashTable` maps task IDs to task dictionaries and supports fast service lookups. Average insert/search/delete is O(1); worst case is O(n) if many keys share a bucket. The test uses capacity 2 with IDs 1 and 3 to force a collision. Show that both still search correctly.

## 5. Merge sort

Merge sort splits a list, sorts each half, then merges the halves in order. `sorting_algorithms.merge_sort()` powers priority, due-date, and creation-date ordering. It takes O(n log n) time and O(n) extra memory. Example: `[4, 1, 3, 2]` splits into halves and merges as `[1, 2, 3, 4]`. In the UI choose each sort option, then explain the divide-and-merge steps.

## Optional Game Arcade

The **Game Arcade** button offers Lost Temple Maze, Artifact Sort Challenge, Word Scramble, and Snake. Lost Temple Maze uses depth-first search with a stack to carve a randomized maze. A queue performs breadth-first search to find the shortest route to the key or exit. Hash tables mark carved and visited cells and store BFS parents; a linked list keeps the generated reference route and move history; a stack stores previous positions for Undo. Artifact Sort Challenge uses a queue to deal relics, hash tables to look up the correct category and current inventory, linked lists to hold category bins and filing history, a stack for Undo, and merge sort to order the submitted collection before scoring. Word Scramble has offline word-and-clue pairs and a 30-second timer. Its queue supplies puzzles, linked list stores guesses, stack undoes incorrect guesses, and hash table checks answers. Snake uses a linked list for the body, a queue for buffered turns, a stack for move Undo, and a hash table to detect occupied cells. Demonstrate the maze by showing a freshly generated layout, asking for a BFS route hint, collecting the key, escaping, and undoing a step.

