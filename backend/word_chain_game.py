"""Offline word-chain game using the project's five custom DSA concepts."""
from datetime import datetime

from dsa.data_structures import LinkedList, Stack, Queue, HashTable
from dsa.sorting_algorithms import merge_sort


WORDS = """apple ant axe artist atom anchor angel apron arrow autumn
eagle earth east echo engine energy enjoy enter eagle eye event
tiger table train tree toast torch trail track travel treat
house heart horse honey hotel human humble hunger hunter
elephant engine envelope escape evening example explore extra
orange ocean orbit order organ origin object offer olive
lemon lamp laugh learn letter level light limit little lizard
river rocket rainbow reason record reply rescue result ribbon
night nature number narrow native notice noodle normal notebook
garden grape guitar golden gentle giant ground growth green
""".split()

STARTERS = ("apple", "tiger", "lemon")
WORDS_PER_ROUND = 5


class WordChainSession:
    """A three-round game session with undo and a persistent leaderboard."""
    def __init__(self, database):
        self.database = database
        self.valid_words = HashTable(capacity=127)
        for word in WORDS:
            self.valid_words.insert(word, True)
        self.round_queue = Queue()
        for word in STARTERS:
            self.round_queue.enqueue(word)
        self.total_score = 0
        self.round_number = 0
        self.chain = LinkedList()
        self.undo_stack = Stack()
        self.used_words = HashTable(capacity=17)
        self.move_count = 0
        self.starter_word = ""
        self.start_next_round()

    def start_next_round(self):
        starter = self.round_queue.dequeue()
        if starter is None:
            return None
        self.round_number += 1
        self.starter_word = starter
        self.chain = LinkedList()
        self.undo_stack = Stack()
        self.used_words = HashTable(capacity=17)
        self.move_count = 0
        self.chain.insert({"id": 0, "word": starter})
        self.used_words.insert(starter, True)
        return starter

    def submit_word(self, raw_word):
        word = raw_word.strip().lower()
        if self.move_count >= WORDS_PER_ROUND:
            raise ValueError("This round is complete. Start the next round.")
        if not word.isalpha() or self.valid_words.search(word) is None:
            raise ValueError("That word is not in the offline game dictionary. Try a common English word.")
        if self.used_words.search(word) is not None:
            raise ValueError("That word has already been used in this round.")
        previous = self.chain.display()[-1]["word"]
        if word[0] != previous[-1]:
            raise ValueError(f"Your word must start with '{previous[-1].upper()}'.")
        item = {"id": self.move_count + 1, "word": word}
        self.chain.insert(item)
        self.used_words.insert(word, True)
        self.undo_stack.push(item)
        self.move_count += 1
        self.total_score += 10
        return item

    def undo_move(self):
        item = self.undo_stack.pop()
        if item is None:
            return None
        self.chain.delete(item["id"])
        self.used_words.delete(item["word"])
        self.move_count -= 1
        self.total_score -= 10
        return item

    def chain_words(self):
        return [item["word"] for item in self.chain.display()]

    def leaderboard(self, limit=10):
        scores = self.database.get_game_scores("Word Chain")
        ranked = merge_sort(scores, key=lambda score: score["score"], reverse=True)
        return ranked[:limit]

    def save_score(self, player_name):
        name = player_name.strip()
        if not name:
            raise ValueError("Enter your name before saving the score.")
        return self.database.add_game_score(name[:30], self.total_score,
                                           datetime.now().isoformat(timespec="seconds"), "Word Chain")

