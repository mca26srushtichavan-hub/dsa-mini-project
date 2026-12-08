import tempfile
import unittest
from pathlib import Path

from database.database import Database
from backend.word_chain_game import WordChainSession


class WordChainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "game.db")
        self.game = WordChainSession(self.database)

    def tearDown(self): self.temp.cleanup()

    def test_valid_chain_uses_list_hash_and_stack_undo(self):
        self.assertEqual(self.game.chain_words(), ["apple"])
        self.game.submit_word(" EAGLE ")
        self.assertIn("eagle", self.game.chain_words())
        with self.assertRaisesRegex(ValueError, "already been used"):
            self.game.submit_word("eagle")
        self.assertEqual(self.game.undo_move()["word"], "eagle")
        self.assertEqual(self.game.chain_words(), ["apple"])
        self.assertEqual(self.game.total_score, 0)

    def test_word_rules_round_queue_and_scoreboard_sort(self):
        with self.assertRaisesRegex(ValueError, "must start with 'E'"):
            self.game.submit_word("tiger")
        for word in ("eagle", "earth", "house", "elephant", "tiger"):
            self.game.submit_word(word)
        self.assertEqual(self.game.total_score, 50)
        self.assertEqual(self.game.start_next_round(), "tiger")
        self.database.add_game_score("Ada", 20, "2026-01-01T10:00:00")
        self.database.add_game_score("Sam", 50, "2026-01-02T10:00:00")
        self.assertEqual([row["score"] for row in self.game.leaderboard()], [50, 20])

