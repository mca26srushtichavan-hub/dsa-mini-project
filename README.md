# Smart To-Do List Manager

A compact offline to-do application for an MCA first-year DSA project. The desktop interface uses CustomTkinter and the phone companion uses Python's standard-library HTTP server. Both store tasks in the same local SQLite database, `todo_manager.db`, beside the Python files.

## Introduction and problem statement

Everyday work, study, and personal tasks are easy to forget when they are tracked informally. This project provides one local place to record tasks, due dates and times, categories, and priorities, then review progress and find the next pending item. A live countdown shows how long remains until a task is due.

## Objectives and scope

The project demonstrates practical task CRUD, dashboard counts, a completion progress bar, a seven-day completion chart, title search, a Due today shortcut, status/category/priority filters, sorting, deletion undo, FIFO pending-task viewing, and local persistence. Its offline Game Arcade includes Lost Temple Maze, Artifact Sort Challenge, Word Scramble, and Snake. The desktop app runs on Windows; the companion page is sized for phones and can be opened on a phone and computer on the same private Wi-Fi. It does not use cloud sync or accounts.

## Requirements and technologies

- Windows 10/11, Python 3.10 or newer, and an internet connection only to install CustomTkinter.
- Python, CustomTkinter, SQLite (`sqlite3` standard library), and `unittest` (standard library).
- No cloud database or online API is used while the app runs.

## Architecture and modules

`frontend/` contains the desktop UI, game UI, and phone companion. `backend/` contains task and game logic. `database/` owns SQLite persistence. `dsa/` contains the custom data structures and merge sort. `shared/` contains shared validation and constants. `main.py` starts the desktop app, and `tests/` contains the automated tests.

`frontend/game_ui.py`, `backend/maze_game.py`, and `backend/arcade_games.py` implement the Game Arcade. Lost Temple Maze generates a fresh maze with depth-first search backed by the custom stack and hash table. Breadth-first search uses the custom queue and hash tables to find a route to the key or exit; the custom linked list stores the reference path and move history, while a stack powers Undo. Artifact Sort Challenge gives players 45 seconds to classify six relics. A queue deals the shuffled relics, hash tables look up their categories and track inventory, linked lists store the archive bins and move history, a stack powers Undo, and merge sort orders the submitted collection before scoring. Word Scramble draws from 122 offline word-and-clue pairs, shuffles them, and remembers started words in SQLite so New Game and app restarts avoid repeats until the full bank has been used. Each word gets 30 seconds; timeout advances through the FIFO queue to a new word, and a Next word button is enabled after a correct answer. It uses a linked list of guesses, a stack to undo incorrect guesses, and a hash table for answer lookup. Snake uses a linked list for the body, a queue for buffered turns, a stack for move undo, and a hash table for occupied cells. Arcade games open maximized on the desktop.

## Repository layout

```text
frontend/   desktop, mobile, and game interfaces
backend/    task and game logic
database/   SQLite access layer
dsa/        linked list, stack, queue, hash table, merge sort
shared/     shared validation and constants
tests/      automated tests
main.py     desktop application entry point
```

## Database design

The `tasks` table has `id` (autoincrement primary key), `title` (required), `description`, `category`, `priority`, `due_date`, `due_time`, `status`, `created_at`, and `completed_at`. The `game_scores` table stores the player, score, game name, and date played. Existing databases are upgraded automatically to add newer columns. SQL values are passed through placeholders. `Database` owns connection and query logic; every task mutation is persisted before the UI refreshes.

## DSA concepts used

- Singly linked list: the active in-memory task collection.
- Stack: deleted task snapshots are pushed and the latest is restored by Undo.
- Queue: pending task IDs are enqueued in creation order; the next pending item is displayed FIFO.
- Chained hash table: task IDs map to task records for lookup and task operations.
- Merge sort: priority, deadline, and creation date ordering; time complexity is O(n log n).

See [DSA_EXPLANATION.md](DSA_EXPLANATION.md) for examples and viva demonstrations.

## Advantages, limitations, and future scope

The app is offline, easy to demonstrate, and separates UI, database, and DSA code. It is a single-user local app; deleting its database file removes saved tasks, and the queue is rebuilt from pending tasks on restart. Future work could add export/backup, reminders, recurring tasks, or optional sync.

## Use the phone companion

Start it from the project folder with the virtual environment active:

```powershell
python -m frontend.mobile_app
```

The terminal prints the phone address. If it cannot determine the correct network address, run `ipconfig` and use the computer's Wi-Fi **IPv4 Address**, for example `http://192.168.1.12:8000`. Open that address in the phone browser while the phone and computer are on the same private Wi-Fi. Keep the server terminal open. If Windows Firewall asks, allow Python on **Private networks**. The phone companion has add, edit, complete, delete, undo, date/time validation, and countdown support. The desktop checks for phone-side database changes every two seconds. The phone reloads saved tasks on each page request. Keep the server on a trusted private network because anyone on that same network who reaches the address can access this project's tasks.

Due dates are selected using the desktop calendar; dates before today are disabled. The phone date field also blocks earlier dates, and both interfaces validate dates and times before saving. A task without a time is due at 11:59 PM on its selected date.

## Installation and run (PowerShell)

From the project folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks virtual-environment activation, run the venv Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Tests

Run from the project folder:

```powershell
python -m unittest discover -s tests -v
```

The tests use temporary databases and do not alter the application's real task file.

# Browser demo deployment

The desktop application remains available with `python main.py`. To run its browser demo locally, install `requirements.txt` and start `python web_app.py`, then visit `http://localhost:8000`.

The browser demo reuses the Python task manager and DSA-backed games. Tasks are shared across visitors. Do not enter private information. The included free-host configuration stores SQLite under `/tmp`, so demo task changes may be cleared when the host restarts; use persistent storage before relying on it for real data.

To publish the demo, push this project to the public GitHub repository, sign in to Render, choose **New → Blueprint**, connect the repository, and deploy the detected `render.yaml` service. Render will provide the `https://…onrender.com` link. The URL is created by Render after deployment; it cannot be generated from the GitHub repository link alone.
