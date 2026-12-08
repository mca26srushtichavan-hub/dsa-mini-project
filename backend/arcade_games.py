"""Small offline games that use the project's custom data structures."""
from datetime import datetime
import random

from dsa.data_structures import LinkedList, Stack, Queue, HashTable
from dsa.sorting_algorithms import merge_sort
from backend.word_bank import WORD_PUZZLES


PUZZLE_TIME_SECONDS = 30
ARTIFACT_ROUND_SECONDS = 45

ARTIFACT_CATALOG = (
    {"id": "pottery_amphora", "name": "Amphora", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "pottery_urn", "name": "Clay Urn", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "pottery_vase", "name": "Painted Vase", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "pottery_lamp", "name": "Oil Lamp", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "pottery_jar", "name": "Water Jar", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "pottery_bowl", "name": "Ritual Bowl", "category": "Pottery", "icon": "\U0001f3fa"},
    {"id": "jewel_sapphire", "name": "Sapphire", "category": "Jewels", "icon": "\U0001f48e"},
    {"id": "jewel_crown", "name": "Gold Crown", "category": "Jewels", "icon": "\U0001f451"},
    {"id": "jewel_ring", "name": "Ruby Ring", "category": "Jewels", "icon": "\U0001f48d"},
    {"id": "jewel_emerald", "name": "Emerald", "category": "Jewels", "icon": "\U0001f48e"},
    {"id": "jewel_pearl", "name": "Pearl Necklace", "category": "Jewels", "icon": "\U0001f4ff"},
    {"id": "jewel_amethyst", "name": "Amethyst", "category": "Jewels", "icon": "\U0001f48e"},
    {"id": "artifact_ankh", "name": "Golden Ankh", "category": "Artifacts", "icon": "\u2625"},
    {"id": "artifact_mask", "name": "Sun Mask", "category": "Artifacts", "icon": "\U0001f3ad"},
    {"id": "artifact_scarab", "name": "Scarab", "category": "Artifacts", "icon": "\U0001f41e"},
    {"id": "artifact_dagger", "name": "Bronze Dagger", "category": "Artifacts", "icon": "\U0001f5e1"},
    {"id": "artifact_tablet", "name": "Stone Tablet", "category": "Artifacts", "icon": "\U0001f5ff"},
    {"id": "artifact_coin", "name": "Relic Coin", "category": "Artifacts", "icon": "\U0001fa99"},
)


class WordPuzzleSession:
    """Scramble clues arrive FIFO; guesses are undoable and scores are ranked."""
    def __init__(self, database, randomizer=None):
        self.database = database
        self.randomizer = randomizer or random.Random()
        self.answer_table = HashTable(capacity=257)
        for answer, clue in WORD_PUZZLES:
            self.answer_table.insert(answer, clue)
        used_words = HashTable(capacity=127)
        for word in self.database.get_used_word_puzzles():
            used_words.insert(word, True)
        available = [(answer, clue) for answer, clue in WORD_PUZZLES
                     if used_words.search(answer) is None]
        if not available:
            self.database.clear_used_word_puzzles()
            available = list(WORD_PUZZLES)
        # Fisher-Yates shuffle: randomize puzzle order before putting it in our custom queue.
        for index in range(len(available) - 1, 0, -1):
            other = self.randomizer.randrange(index + 1)
            available[index], available[other] = available[other], available[index]
        self.total_puzzles = len(available)
        self.puzzle_queue = Queue()
        for puzzle in available:
            self.puzzle_queue.enqueue(puzzle)
        self.guess_history = LinkedList()
        self.undo_stack = Stack()
        self.score = 0
        self.attempts = 0
        self.puzzle_number = 0
        self.current_answer = ""
        self.current_clue = ""
        self.scrambled = ""
        self.solved = False
        self.expired = False
        self.guess_id = 0
        self.start_next_puzzle()

    def start_next_puzzle(self):
        puzzle = self.puzzle_queue.dequeue()
        if puzzle is None:
            self.current_answer = ""
            self.current_clue = ""
            self.scrambled = ""
            self.solved = True
            self.expired = True
            return None
        self.current_answer, self.current_clue = puzzle
        self.puzzle_number += 1
        self.database.mark_word_puzzle_used(
            self.current_answer, datetime.now().isoformat(timespec="seconds"))
        letters = list(self.current_answer)
        self.randomizer.shuffle(letters)
        scrambled = "".join(letters)
        if scrambled == self.current_answer:
            scrambled = scrambled[1:] + scrambled[:1]
        self.scrambled = scrambled
        self.guess_history.clear()
        self.undo_stack = Stack()
        self.attempts = 0
        self.solved = False
        self.expired = False
        return self.scrambled

    def submit_guess(self, raw_guess):
        if self.expired:
            raise ValueError("Time is up. Start the next scramble.")
        if self.solved or not self.current_answer:
            raise ValueError("Start another puzzle first.")
        guess = raw_guess.strip().lower()
        clue = self.answer_table.search(guess)
        if clue is None:
            record = {"id": self.guess_id, "guess": guess, "correct": False}
            self.guess_history.insert(record)
            self.undo_stack.push(record)
            self.guess_id += 1
            self.attempts += 1
            return False
        if guess != self.current_answer:
            record = {"id": self.guess_id, "guess": guess, "correct": False}
            self.guess_history.insert(record)
            self.undo_stack.push(record)
            self.guess_id += 1
            self.attempts += 1
            return False
        self.guess_history.insert({"id": self.guess_id, "guess": guess, "correct": True})
        self.guess_id += 1
        self.score += max(5, 25 - self.attempts * 5)
        self.solved = True
        self.undo_stack = Stack()
        return True

    def expire_current(self):
        if self.solved or not self.current_answer:
            return None
        self.expired = True
        self.solved = True
        return self.current_answer

    def undo_guess(self):
        if self.solved:
            return None
        record = self.undo_stack.pop()
        if record is None:
            return None
        self.guess_history.delete(record["id"])
        self.attempts -= 1
        return record["guess"]

    def leaderboard(self, limit=10):
        scores = self.database.get_game_scores("Word Puzzle")
        return merge_sort(scores, key=lambda item: item["score"], reverse=True)[:limit]

    def save_score(self, player_name):
        name = player_name.strip()
        if not name:
            raise ValueError("Enter your name before saving the score.")
        return self.database.add_game_score(name[:30], self.score,
            datetime.now().isoformat(timespec="seconds"), "Word Puzzle")


class ArtifactSortSession:
    """Timed relic-sorting round using the project's custom DSA classes."""
    CATEGORIES = ("Pottery", "Jewels", "Artifacts")
    ROUND_SIZE = 6

    def __init__(self, database, randomizer=None):
        self.database = database
        self.randomizer = randomizer or random.Random()
        self.start_round()

    def start_round(self):
        self.answer_table = HashTable(capacity=37)
        deck = []
        for category in self.CATEGORIES:
            category_items = [item for item in ARTIFACT_CATALOG if item["category"] == category]
            deck.extend(self.randomizer.sample(category_items, 2))
        self.randomizer.shuffle(deck)

        # Queue deals the shuffled relic set into this round's collection.
        deal_queue = Queue()
        for item in deck:
            deal_queue.enqueue(item)
            self.answer_table.insert(item["id"], item["category"])
        self.inventory_order = LinkedList()
        self.inventory_table = HashTable(capacity=17)
        while not deal_queue.is_empty():
            item = deal_queue.dequeue()
            self.inventory_order.insert({"id": item["id"], "item": item})
            self.inventory_table.insert(item["id"], item)

        self.category_bins = HashTable(capacity=7)
        for category in self.CATEGORIES:
            self.category_bins.insert(category, LinkedList())
        self.assignment_history = LinkedList()
        self.undo_stack = Stack()
        self.assignment_id = 0
        self.finished = False
        self.correct_count = 0
        self.score = 0
        self.checked = False

    def place_artifact(self, artifact_id, category):
        if self.finished:
            raise ValueError("This round is finished. Start another round to keep playing.")
        if category not in self.CATEGORIES:
            raise ValueError("Choose one of the displayed categories.")
        item = self.inventory_table.search(artifact_id)
        if item is None:
            raise ValueError("Select an available relic from the collection first.")
        if self.category_bins.search(category).length >= 2:
            raise ValueError(f"The {category} archive already holds two relics.")

        self.undo_stack.push({"item": item, "category": category, "history_id": self.assignment_id})
        self.inventory_table.delete(artifact_id)
        self.inventory_order.delete(artifact_id)
        self.category_bins.search(category).insert({"id": artifact_id, "item": item})
        self.assignment_history.insert({"id": self.assignment_id, "item": item,
                                        "placed_in": category})
        self.assignment_id += 1
        self.checked = False
        self.correct_count = 0
        self.score = 0
        return item

    def undo_placement(self):
        if self.finished:
            return None
        record = self.undo_stack.pop()
        if record is None:
            return None
        item = record["item"]
        self.category_bins.search(record["category"]).delete(item["id"])
        self.inventory_table.insert(item["id"], item)
        self.inventory_order.insert({"id": item["id"], "item": item})
        self.assignment_history.delete(record["history_id"])
        self.checked = False
        self.correct_count = 0
        self.score = 0
        return item

    def sort_artifacts(self, final=False):
        if self.finished:
            return {"score": self.score, "correct": self.correct_count,
                    "total": self.ROUND_SIZE, "complete": True, "mistakes": []}
        # Merge sort organizes the submitted relics by their category before scoring.
        submitted = self.assignment_history.display()
        ordered = merge_sort(submitted, key=lambda row: (row["placed_in"], row["item"]["name"].casefold()))
        mistakes = []
        self.correct_count = 0
        for row in ordered:
            correct_category = self.answer_table.search(row["item"]["id"])
            if correct_category == row["placed_in"]:
                self.correct_count += 1
            else:
                mistakes.append({"item": row["item"], "placed_in": row["placed_in"],
                                 "correct_category": correct_category})
        self.score = round(self.correct_count * 100 / self.ROUND_SIZE)
        self.checked = True
        self.finished = self.correct_count == self.ROUND_SIZE or final
        return {"score": self.score, "correct": self.correct_count,
                "total": self.ROUND_SIZE, "ordered": ordered,
                "complete": self.finished, "mistakes": mistakes}

    def available_artifacts(self):
        return [entry["item"] for entry in self.inventory_order.display()]

    def placed_artifacts(self, category):
        linked_bin = self.category_bins.search(category)
        return [entry["item"] for entry in linked_bin.display()]

    def leaderboard(self, limit=10):
        scores = self.database.get_game_scores("Artifact Sort")
        return merge_sort(scores, key=lambda row: row["score"], reverse=True)[:limit]

    def save_score(self, player_name):
        name = player_name.strip()
        if not name:
            raise ValueError("Enter your name before saving the score.")
        if not self.finished:
            raise ValueError("Finish sorting the collection before saving your score.")
        return self.database.add_game_score(name[:30], self.score,
            datetime.now().isoformat(timespec="seconds"), "Artifact Sort")


class SnakeSession:
    """Snake state: body linked list, turn queue, occupancy hash, undo stack."""
    DIRECTIONS = {"Up": (0, -1), "Down": (0, 1), "Left": (-1, 0), "Right": (1, 0)}

    def __init__(self, database, columns=20, rows=14, randomizer=None):
        self.database = database
        self.columns, self.rows = columns, rows
        self.randomizer = randomizer or random.Random()
        self.turn_queue = Queue()
        self.turn_count = 0
        self.last_queued_direction = (1, 0)
        self.direction = (1, 0)
        self.undo_stack = Stack()
        self.score = 0
        self.game_over = False
        self.body = LinkedList()
        self.occupied = HashTable(capacity=71)
        self.food = (10, 7)
        self._set_body([(5, 7), (4, 7), (3, 7)])
        self._place_food()

    def body_positions(self):
        return [item["position"] for item in self.body.display()]

    def _set_body(self, positions):
        self.body = LinkedList()
        self.occupied = HashTable(capacity=71)
        for index, position in enumerate(positions):
            self.body.insert({"id": f"{position[0]},{position[1]}", "position": position})
            self.occupied.insert(position, True)

    def _place_food(self):
        empty = [(x, y) for y in range(self.rows) for x in range(self.columns)
                 if self.occupied.search((x, y)) is None]
        self.food = self.randomizer.choice(empty) if empty else None

    def queue_direction(self, name):
        direction = self.DIRECTIONS.get(name)
        if direction is None or self.turn_count >= 2:
            return False
        reference = self.last_queued_direction if self.turn_count else self.direction
        if direction == (-reference[0], -reference[1]) or direction == reference:
            return False
        self.turn_queue.enqueue(direction)
        self.turn_count += 1
        self.last_queued_direction = direction
        return True

    def _snapshot(self):
        return {"body": self.body_positions(), "direction": self.direction,
                "food": self.food, "score": self.score}

    def tick(self):
        if self.game_over:
            return False
        next_direction = self.direction
        if not self.turn_queue.is_empty():
            next_direction = self.turn_queue.dequeue()
            self.turn_count -= 1
        positions = self.body_positions()
        head_x, head_y = positions[0]
        next_head = (head_x + next_direction[0], head_y + next_direction[1])
        eating = next_head == self.food
        tail = positions[-1]
        if (next_head[0] < 0 or next_head[0] >= self.columns or next_head[1] < 0 or next_head[1] >= self.rows
                or (self.occupied.search(next_head) is not None and (eating or next_head != tail))):
            self.game_over = True
            return False
        self.undo_stack.push(self._snapshot())
        self.direction = next_direction
        if self.turn_count == 0:
            self.last_queued_direction = self.direction
        updated = [next_head] + (positions if eating else positions[:-1])
        self._set_body(updated)
        if eating:
            self.score += 10
            self._place_food()
        return True

    def undo_move(self):
        snapshot = self.undo_stack.pop()
        if snapshot is None:
            return False
        self._set_body(snapshot["body"])
        self.direction = snapshot["direction"]
        self.food = snapshot["food"]
        self.score = snapshot["score"]
        self.game_over = False
        self.turn_queue = Queue()
        self.turn_count = 0
        self.last_queued_direction = self.direction
        return True

    def leaderboard(self, limit=10):
        scores = self.database.get_game_scores("Snake")
        return merge_sort(scores, key=lambda item: item["score"], reverse=True)[:limit]

    def save_score(self, player_name):
        name = player_name.strip()
        if not name:
            raise ValueError("Enter your name before saving the score.")
        return self.database.add_game_score(name[:30], self.score,
            datetime.now().isoformat(timespec="seconds"), "Snake")

