import random
import tempfile
import unittest
from pathlib import Path

from backend.arcade_games import SnakeSession, WordPuzzleSession
from database.database import Database
from backend.word_bank import WORD_PUZZLES


class ArcadeGameTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "arcade.db")

    def tearDown(self): self.temp.cleanup()

    def test_word_puzzle_queue_hash_list_stack_and_score(self):
        game = WordPuzzleSession(self.database, random.Random(3))
        self.assertEqual(game.puzzle_number, 1)
        self.assertFalse(game.submit_guess("wrong"))
        self.assertEqual(game.guess_history.length, 1)
        self.assertEqual(game.undo_guess(), "wrong")
        self.assertEqual(game.attempts, 0)
        self.assertTrue(game.submit_guess(game.current_answer.upper()))
        self.assertGreater(game.score, 0)
        self.assertIsNotNone(game.start_next_puzzle())
        self.assertEqual(game.puzzle_number, 2)

    def test_expired_word_advances_to_a_different_scramble(self):
        game = WordPuzzleSession(self.database, random.Random(3))
        first_answer = game.current_answer
        self.assertEqual(game.expire_current(), first_answer)
        with self.assertRaisesRegex(ValueError, "Time is up"):
            game.submit_guess(first_answer)
        game.start_next_puzzle()
        self.assertNotEqual(game.current_answer, first_answer)
        self.assertEqual(game.puzzle_number, 2)

    def test_word_bank_variety_and_no_repeat_across_new_sessions(self):
        words = [word for word, _clue in WORD_PUZZLES]
        self.assertGreaterEqual(len(words), 100)
        self.assertEqual(len(words), len(set(words)))
        first_game = WordPuzzleSession(self.database, random.Random(12))
        first_word = first_game.current_answer
        restarted_game = WordPuzzleSession(self.database, random.Random(12))
        self.assertNotEqual(restarted_game.current_answer, first_word)
        self.assertIn(first_word, self.database.get_used_word_puzzles())

    def test_word_bank_cycles_only_after_all_words_are_seen(self):
        for word, _clue in WORD_PUZZLES:
            self.database.mark_word_puzzle_used(word, "2026-01-01T00:00:00")
        game = WordPuzzleSession(self.database, random.Random(7))
        self.assertEqual(game.total_puzzles, len(WORD_PUZZLES))
        self.assertEqual(self.database.get_used_word_puzzles(), [game.current_answer])

    def test_snake_queue_linked_list_hash_stack_and_score(self):
        game = SnakeSession(self.database, randomizer=random.Random(1))
        start = game.body_positions()
        self.assertTrue(game.queue_direction("Up"))
        self.assertTrue(game.tick())
        self.assertEqual(game.body_positions()[0], (5, 6))
        self.assertTrue(game.undo_move())
        self.assertEqual(game.body_positions(), start)
        self.assertEqual(game.direction, (1, 0))
        self.assertTrue(game.queue_direction("Down"))
        self.assertFalse(game.queue_direction("Up"))  # direct reversal is rejected

    def test_snake_eating_and_undo_restores_score_and_food(self):
        game = SnakeSession(self.database, randomizer=random.Random(5))
        original_body = game.body_positions()
        game.food = (6, 7)
        self.assertTrue(game.tick())
        self.assertEqual(game.score, 10)
        self.assertEqual(len(game.body_positions()), len(original_body) + 1)
        self.assertTrue(game.undo_move())
        self.assertEqual(game.body_positions(), original_body)
        self.assertEqual(game.score, 0)
        self.assertEqual(game.food, (6, 7))

    def test_arcade_scoreboards_are_separate_and_sorted(self):
        self.database.add_game_score("A", 10, "2026-01-01T00:00:00", "Snake")
        self.database.add_game_score("B", 30, "2026-01-02T00:00:00", "Snake")
        self.database.add_game_score("C", 20, "2026-01-03T00:00:00", "Word Puzzle")
        snake = SnakeSession(self.database)
        puzzle = WordPuzzleSession(self.database)
        self.assertEqual([row["score"] for row in snake.leaderboard()], [30, 10])
        self.assertEqual([row["score"] for row in puzzle.leaderboard()], [20])

