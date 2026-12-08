"""Generated maze game with BFS hints and custom DSA-backed state."""
from datetime import datetime
import random
import time

from dsa.data_structures import LinkedList, Stack, Queue, HashTable
from dsa.sorting_algorithms import merge_sort


class LostTempleMazeSession:
    COLUMNS = 21
    ROWS = 15
    START = (1, 1)
    DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

    def __init__(self, database, randomizer=None):
        self.database = database
        self.randomizer = randomizer or random.Random()
        self.maze_cells = HashTable(capacity=1021)
        self.generation_visited = HashTable(capacity=257)
        self.generation_stack = Stack()
        self._generate_maze()
        self.solution_path = self._bfs_path(self.START, None, find_farthest=True)
        route = self.solution_path.display()
        self.exit = route[-1]["position"]
        key_index = max(2, len(route) // 2)
        if key_index >= len(route) - 1:
            key_index = len(route) - 2
        self.key = route[key_index]["position"]
        self.player = self.START
        self.has_key = False
        self.moves = 0
        self.move_id = 0
        self.path_history = LinkedList()
        self.path_history.insert({"id": -1, "position": self.START})
        self.undo_stack = Stack()
        self.visited_cells = HashTable(capacity=257)
        self.visited_cells.insert(self.START, True)
        self.hints_used = 0
        self.hint_path = HashTable(capacity=67)
        self.won = False
        self.started_at = time.monotonic()
        self.finished_seconds = None

    def _generate_maze(self):
        self.maze_cells.insert(self.START, True)
        self.generation_visited.insert(self.START, True)
        self.generation_stack.push(self.START)
        while not self.generation_stack.is_empty():
            current = self.generation_stack.peek()
            x, y = current
            options = []
            for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0)):
                neighbor = (x + dx, y + dy)
                if (1 <= neighbor[0] < self.COLUMNS - 1 and 1 <= neighbor[1] < self.ROWS - 1
                        and self.generation_visited.search(neighbor) is None):
                    options.append((neighbor, (x + dx // 2, y + dy // 2)))
            if not options:
                self.generation_stack.pop()
                continue
            neighbor, wall_between = self.randomizer.choice(options)
            self.maze_cells.insert(wall_between, True)
            self.maze_cells.insert(neighbor, True)
            self.generation_visited.insert(neighbor, True)
            self.generation_stack.push(neighbor)

    def _bfs_path(self, start, goal, find_farthest=False):
        """Breadth-first search: Queue explores; hash tables mark and parent cells."""
        queue = Queue()
        visited = HashTable(capacity=257)
        parents = HashTable(capacity=257)
        distances = HashTable(capacity=257)
        queue.enqueue(start)
        visited.insert(start, True)
        distances.insert(start, 0)
        farthest = start
        farthest_distance = 0
        found = False
        while not queue.is_empty():
            current = queue.dequeue()
            distance = distances.search(current)
            if distance > farthest_distance:
                farthest, farthest_distance = current, distance
            if not find_farthest and current == goal:
                found = True
                break
            x, y = current
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                neighbor = (x + dx, y + dy)
                if self.maze_cells.search(neighbor) is not None and visited.search(neighbor) is None:
                    visited.insert(neighbor, True)
                    parents.insert(neighbor, current)
                    distances.insert(neighbor, distance + 1)
                    queue.enqueue(neighbor)
        if find_farthest:
            goal = farthest
        elif not found:
            return LinkedList()
        path = LinkedList()
        current = goal
        path.insert_front({"id": 0, "position": current})
        while current != start:
            current = parents.search(current)
            path.insert_front({"id": 0, "position": current})
        return path

    @property
    def elapsed_seconds(self):
        if self.finished_seconds is not None:
            return self.finished_seconds
        return int(time.monotonic() - self.started_at)

    @property
    def score(self):
        if not self.won:
            return 0
        return max(10, 1000 - self.moves * 5 - self.elapsed_seconds * 2 - self.hints_used * 100)

    def move(self, direction):
        if self.won:
            return "won"
        delta = self.DIRECTIONS.get(direction.casefold())
        if delta is None:
            return "invalid"
        destination = (self.player[0] + delta[0], self.player[1] + delta[1])
        if self.maze_cells.search(destination) is None:
            return "wall"
        previous = self.player
        self.undo_stack.push({"position": previous, "move_id": self.move_id})
        self.hint_path = HashTable(capacity=67)
        self.player = destination
        self.moves += 1
        self.path_history.insert({"id": self.move_id, "position": destination})
        self.move_id += 1
        self.visited_cells.insert(destination, True)
        if destination == self.key:
            self.has_key = True
        if destination == self.exit and self.has_key:
            self.won = True
            self.finished_seconds = int(time.monotonic() - self.started_at)
            return "won"
        if destination == self.exit and not self.has_key:
            return "need_key"
        return "moved"

    def undo_move(self):
        if self.undo_stack.is_empty():
            return False
        if self.won:
            self.won = False
            self.finished_seconds = None
        item = self.undo_stack.pop()
        if item is None:
            return False
        self.player = item["position"]
        self.path_history.delete(item["move_id"])
        self.has_key = any(entry["position"] == self.key for entry in self.path_history.display())
        self.moves = max(0, self.moves - 1)
        self.hint_path = HashTable(capacity=67)
        return True

    def find_hint(self):
        if self.won:
            return []
        target = self.exit if self.has_key else self.key
        path = self._bfs_path(self.player, target).display()
        positions = [item["position"] for item in path[1:6]]
        self.hints_used += 1
        self.hint_path = HashTable(capacity=67)
        for position in positions:
            self.hint_path.insert(position, True)
        return positions

    def leaderboard(self, limit=10):
        scores = self.database.get_game_scores("Lost Temple Maze")
        return merge_sort(scores, key=lambda item: item["score"], reverse=True)[:limit]

    def save_score(self, player_name):
        name = player_name.strip()
        if not name:
            raise ValueError("Enter your name before saving the score.")
        if not self.won:
            raise ValueError("Reach the exit with the key before saving a maze score.")
        return self.database.add_game_score(name[:30], self.score,
            datetime.now().isoformat(timespec="seconds"), "Lost Temple Maze")

