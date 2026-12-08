import random
import tempfile
import unittest
from pathlib import Path

from database.database import Database
from backend.maze_game import LostTempleMazeSession


class LostTempleMazeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "maze.db")

    def tearDown(self):
        self.temp.cleanup()

    def make_game(self):
        return LostTempleMazeSession(self.database, random.Random(17))

    def test_generated_maze_connects_start_key_and_exit(self):
        game = self.make_game()
        self.assertTrue(game.maze_cells.search(game.START))
        self.assertTrue(game.maze_cells.search(game.key))
        self.assertTrue(game.maze_cells.search(game.exit))
        self.assertGreater(len(game.solution_path.display()), 2)
        self.assertEqual(game.solution_path.display()[0]["position"], game.START)
        self.assertEqual(game.solution_path.display()[-1]["position"], game.exit)

    def test_hint_uses_reachable_bfs_path_and_move_can_be_undone(self):
        game = self.make_game()
        route = game.find_hint()
        self.assertTrue(route)
        self.assertLessEqual(len(route), 5)
        self.assertEqual(game.moves, 0)
        next_cell = route[0]
        dx, dy = next_cell[0] - game.player[0], next_cell[1] - game.player[1]
        direction = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}[(dx, dy)]
        self.assertEqual(game.move(direction), "moved")
        self.assertEqual(game.player, next_cell)
        self.assertTrue(game.undo_move())
        self.assertEqual(game.player, game.START)
        self.assertEqual(game.moves, 0)

    def test_collect_key_escape_and_sorted_saved_scores(self):
        game = self.make_game()
        route = [entry["position"] for entry in game.solution_path.display()]
        direction_by_delta = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}
        for destination in route[1:]:
            dx = destination[0] - game.player[0]
            dy = destination[1] - game.player[1]
            result = game.move(direction_by_delta[(dx, dy)])
            if destination == game.key:
                self.assertTrue(game.has_key)
            if destination == game.exit:
                self.assertEqual(result, "won")
        self.assertTrue(game.won)
        self.assertGreater(game.score, 0)
        game.save_score("Maze player")
        self.database.add_game_score("Higher scorer", game.score + 25, "2026-01-01T00:00:00", "Lost Temple Maze")
        board = game.leaderboard()
        self.assertEqual(board[0]["player_name"], "Higher scorer")
        self.assertEqual(board[1]["player_name"], "Maze player")

    def test_cannot_save_before_escaping_or_without_a_name(self):
        game = self.make_game()
        with self.assertRaises(ValueError):
            game.save_score("Player")
        game.won = True
        with self.assertRaises(ValueError):
            game.save_score("   ")

    def test_undoing_past_the_key_removes_key_access(self):
        game = self.make_game()
        route = [entry["position"] for entry in game.solution_path.display()]
        direction_by_delta = {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}
        key_index = route.index(game.key)
        for destination in route[1:key_index + 1]:
            dx = destination[0] - game.player[0]
            dy = destination[1] - game.player[1]
            game.move(direction_by_delta[(dx, dy)])
        self.assertTrue(game.has_key)
        self.assertTrue(game.undo_move())
        self.assertFalse(game.has_key)


if __name__ == "__main__":
    unittest.main()
