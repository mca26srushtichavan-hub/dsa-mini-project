# MCA Viva Questions and Answers

1. **What is this project?** An offline desktop task manager that demonstrates five data structures and algorithms.
2. **Which language is used?** Python.
3. **Why use SQLite?** It stores structured data locally without a separate database server.
4. **Where is the database created?** As `todo_manager.db` in the project folder at startup.
5. **What is a primary key?** A column that uniquely identifies each database row; here it is `id`.
6. **Why use SQL placeholders?** They safely bind values instead of building SQL from user text.
7. **What is a linked list?** Nodes connected in sequence, each pointing to the next node.
8. **Where is it used?** To hold the in-memory task collection.
9. **What is a stack?** A Last In, First Out structure.
10. **How does Undo use a stack?** A deleted task is pushed; Undo pops and restores the latest one.
11. **What is a queue?** A First In, First Out structure.
12. **How does the queue help?** It presents pending tasks in the order they were added.
13. **What is hashing?** A method that maps keys to buckets for lookup.
14. **How are hash collisions handled?** Separate chaining stores multiple key-value entries in one bucket.
15. **What key is used in the hash table?** The unique task ID.
16. **What is merge sort?** A divide-and-conquer algorithm that sorts halves and merges them.
17. **What is merge sort's time complexity?** O(n log n).
18. **Which fields can be sorted?** Priority, due date, and creation date.
19. **What does parameterized SQL mean?** Values are supplied separately from the SQL statement using placeholders.
20. **How can you demonstrate the project?** Add and sort tasks, complete one, delete and undo another, then open Game Arcade. In Artifact Sort Challenge, classify the six relics, use Undo, and press Sort. In Lost Temple Maze, use the BFS hint and move Undo, collect the key, and escape. You can also demonstrate the timed Word Scramble and Snake controls.

