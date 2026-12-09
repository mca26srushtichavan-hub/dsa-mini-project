"""Hosted browser demo for Smart To-Do, backed by the project's Python DSA logic."""
from datetime import datetime
import os
import threading
import time
import uuid

from flask import Flask, jsonify, render_template, request, session

from backend.arcade_games import ArtifactSortSession, SnakeSession, WordPuzzleSession
from backend.maze_game import LostTempleMazeSession
from backend.task_manager import TaskManager
from database.database import Database
from dsa.data_structures import HashTable


app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-demo-change-this-secret")
manager = TaskManager(Database(os.environ.get("DATABASE_PATH")))
game_sessions = HashTable(capacity=257)
state_lock = threading.RLock()


def _user_games():
    sid = session.get("demo_sid")
    if not sid:
        sid = uuid.uuid4().hex
        session["demo_sid"] = sid
    with state_lock:
        games = game_sessions.search(sid)
        if games is None:
            games = {}
            game_sessions.insert(sid, games)
        return games


def _game(name, factory):
    games = _user_games()
    if name not in games:
        games[name] = factory()
    return games[name]


def _body():
    return request.get_json(silent=True) or {}


def _error(message, status=400):
    return jsonify(error=str(message)), status


def _tasks(sort_by="due_date"):
    with state_lock:
        manager.refresh()
        return manager.query(sort_by=sort_by)


@app.get("/")
def home():
    return render_template("demo.html")


@app.get("/api/tasks")
def list_tasks():
    sort_by = request.args.get("sort", "due_date")
    if sort_by not in {"due_date", "priority", "created_at"}:
        sort_by = "due_date"
    with state_lock:
        return jsonify(tasks=_tasks(sort_by), stats=manager.dashboard())


@app.post("/api/tasks")
def add_task():
    data = _body()
    try:
        with state_lock:
            task = manager.add_task(data.get("title", ""), data.get("description", ""),
                                    data.get("category", "Other"), data.get("priority", "Medium"),
                                    data.get("due_date", ""), data.get("due_time", ""))
        return jsonify(task=task), 201
    except (ValueError, KeyError) as exc:
        return _error(exc)


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    data = _body()
    try:
        with state_lock:
            if data.get("action") == "complete":
                task = manager.complete_task(task_id)
            else:
                current = manager.get_task(task_id)
                if current is None:
                    return _error("Task not found.", 404)
                task = manager.edit_task(task_id, data.get("title", current["title"]),
                    data.get("description", current.get("description", "")),
                    data.get("category", current["category"]), data.get("priority", current["priority"]),
                    data.get("due_date", current.get("due_date", "")), data.get("due_time", current.get("due_time", "")))
        return jsonify(task=task)
    except (ValueError, KeyError) as exc:
        return _error(exc)


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    with state_lock:
        if not manager.delete_task(task_id):
            return _error("Task not found.", 404)
    return jsonify(ok=True)


@app.post("/api/undo")
def undo_delete():
    with state_lock:
        task = manager.undo_delete()
    if task is None:
        return _error("There is no task to restore.")
    return jsonify(task=task)


@app.get("/api/next")
def next_pending():
    with state_lock:
        task = manager.process_next()
    return jsonify(task=task)


@app.post("/api/games/word/start")
def word_start():
    with state_lock:
        game = _game("word", lambda: WordPuzzleSession(manager.database))
        if game.current_answer and not game.solved:
            game.expire_current()
        game.start_next_puzzle()
        _user_games()["word_started"] = time.monotonic()
        return jsonify(scrambled=game.scrambled, clue=game.current_clue,
                       number=game.puzzle_number, score=game.score, solved=game.solved,
                       seconds=30)


@app.post("/api/games/word/guess")
def word_guess():
    data = _body()
    with state_lock:
        games = _user_games()
        game = _game("word", lambda: WordPuzzleSession(manager.database))
        if time.monotonic() - games.get("word_started", 0) >= 30:
            answer = game.expire_current()
            return jsonify(correct=False, expired=True, answer=answer, solved=True, score=game.score)
        try:
            correct = game.submit_guess(data.get("guess", ""))
            return jsonify(correct=correct, expired=False, solved=game.solved, score=game.score,
                           attempts=game.attempts, answer=game.current_answer if correct else None)
        except ValueError as exc:
            return _error(exc)


def _artifact_state(game):
    started = _user_games().get("artifact_started", time.monotonic())
    return {"available": game.available_artifacts(),
            "bins": {category: game.placed_artifacts(category) for category in game.CATEGORIES},
            "categories": game.CATEGORIES, "score": game.score, "checked": game.checked,
            "finished": game.finished, "seconds": max(0, 45 - int(time.monotonic() - started))}


@app.post("/api/games/artifact/start")
def artifact_start():
    with state_lock:
        game = _game("artifact", lambda: ArtifactSortSession(manager.database))
        game.start_round()
        _user_games()["artifact_started"] = time.monotonic()
        return jsonify(_artifact_state(game))


@app.get("/api/games/artifact")
def artifact_state():
    with state_lock:
        return jsonify(_artifact_state(_game("artifact", lambda: ArtifactSortSession(manager.database))))


@app.post("/api/games/artifact/place")
def artifact_place():
    data = _body()
    try:
        with state_lock:
            games = _user_games()
            game = _game("artifact", lambda: ArtifactSortSession(manager.database))
            if time.monotonic() - games.get("artifact_started", time.monotonic()) >= 45:
                return _error("Time is up. Check your collection to see the final score.")
            game.place_artifact(data.get("id"), data.get("category"))
            return jsonify(_artifact_state(game))
    except ValueError as exc:
        return _error(exc)


@app.post("/api/games/artifact/undo")
def artifact_undo():
    with state_lock:
        game = _game("artifact", lambda: ArtifactSortSession(manager.database))
        game.undo_placement()
        return jsonify(_artifact_state(game))


@app.post("/api/games/artifact/check")
def artifact_check():
    with state_lock:
        game = _game("artifact", lambda: ArtifactSortSession(manager.database))
        started = _user_games().get("artifact_started", time.monotonic())
        time_up = time.monotonic() - started >= 45
        result = game.sort_artifacts(final=bool(_body().get("final")) or time_up)
        return jsonify(result=result, state=_artifact_state(game))


def _snake_state(game):
    return {"columns": game.columns, "rows": game.rows, "body": game.body_positions(),
            "food": game.food, "score": game.score, "over": game.game_over}


@app.post("/api/games/snake/start")
def snake_start():
    with state_lock:
        game = SnakeSession(manager.database)
        _user_games()["snake"] = game
        return jsonify(_snake_state(game))


@app.get("/api/games/snake")
def snake_state():
    with state_lock:
        game = _game("snake", lambda: SnakeSession(manager.database))
        return jsonify(_snake_state(game))


@app.post("/api/games/snake/tick")
def snake_tick():
    with state_lock:
        game = _game("snake", lambda: SnakeSession(manager.database))
        direction = _body().get("direction")
        if direction:
            game.queue_direction(direction)
        game.tick()
        return jsonify(_snake_state(game))


@app.post("/api/games/snake/undo")
def snake_undo():
    with state_lock:
        game = _game("snake", lambda: SnakeSession(manager.database))
        game.undo_move()
        return jsonify(_snake_state(game))


def _maze_state(game):
    return {"columns": game.COLUMNS, "rows": game.ROWS,
            "walls": [[x, y] for y in range(game.ROWS) for x in range(game.COLUMNS)
                      if game.maze_cells.search((x, y)) is None],
            "player": game.player, "key": game.key if not game.has_key else None,
            "exit": game.exit, "has_key": game.has_key, "won": game.won,
            "moves": game.moves, "seconds": game.elapsed_seconds,
            "hint": [[x, y] for y in range(game.ROWS) for x in range(game.COLUMNS)
                     if game.hint_path.search((x, y)) is not None]}


@app.post("/api/games/maze/start")
def maze_start():
    with state_lock:
        game = LostTempleMazeSession(manager.database)
        _user_games()["maze"] = game
        return jsonify(_maze_state(game))


@app.get("/api/games/maze")
def maze_state():
    with state_lock:
        game = _game("maze", lambda: LostTempleMazeSession(manager.database))
        return jsonify(_maze_state(game))


@app.post("/api/games/maze/move")
def maze_move():
    with state_lock:
        game = _game("maze", lambda: LostTempleMazeSession(manager.database))
        result = game.move(_body().get("direction", ""))
        return jsonify(result=result, state=_maze_state(game))


@app.post("/api/games/maze/undo")
def maze_undo():
    with state_lock:
        game = _game("maze", lambda: LostTempleMazeSession(manager.database))
        game.undo_move()
        return jsonify(_maze_state(game))


@app.post("/api/games/maze/hint")
def maze_hint():
    with state_lock:
        game = _game("maze", lambda: LostTempleMazeSession(manager.database))
        game.find_hint()
        return jsonify(_maze_state(game))


@app.errorhandler(Exception)
def handle_error(error):
    app.logger.exception("Request failed", exc_info=error)
    return jsonify(error="The demo could not complete that request."), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), debug=False)
