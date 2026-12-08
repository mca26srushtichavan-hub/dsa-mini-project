import random
import tempfile
import unittest
from pathlib import Path

from backend.arcade_games import ArtifactSortSession
from database.database import Database


class ArtifactSortTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp.name) / "artifact.db")
        self.game = ArtifactSortSession(self.database, random.Random(14))

    def tearDown(self):
        self.temp.cleanup()

    def _file_all_correctly(self):
        for item in list(self.game.available_artifacts()):
            category = self.game.answer_table.search(item["id"])
            self.game.place_artifact(item["id"], category)

    def test_correct_classification_sorts_and_scores_full_marks(self):
        dealt = self.game.available_artifacts()
        self.assertEqual(len(dealt), self.game.ROUND_SIZE)
        self._file_all_correctly()
        result = self.game.sort_artifacts()
        self.assertTrue(result["complete"])
        self.assertEqual(result["correct"], 6)
        self.assertEqual(result["score"], 100)
        self.assertTrue(self.game.finished)

    def test_wrong_category_is_reported_and_can_be_fixed_with_undo(self):
        artifacts = list(self.game.available_artifacts())
        pottery = next(item for item in artifacts
                       if self.game.answer_table.search(item["id"]) == "Pottery")
        jewel = next(item for item in artifacts
                     if self.game.answer_table.search(item["id"]) == "Jewels")
        self.game.place_artifact(pottery["id"], "Jewels")
        self.game.place_artifact(jewel["id"], "Pottery")
        for item in list(self.game.available_artifacts()):
            self.game.place_artifact(item["id"], self.game.answer_table.search(item["id"]))

        result = self.game.sort_artifacts()
        self.assertFalse(result["complete"])
        self.assertEqual(result["correct"], 4)
        self.assertEqual(result["score"], 67)
        self.assertEqual(len(result["mistakes"]), 2)
        self.assertEqual({row["correct_category"] for row in result["mistakes"]}, {"Pottery", "Jewels"})
        while self.game.undo_placement():
            pass
        self._file_all_correctly()
        self.assertEqual(self.game.sort_artifacts()["score"], 100)

    def test_category_bin_capacity_and_undo_restore_inventory(self):
        jewels = [item for item in self.game.available_artifacts()
                  if self.game.answer_table.search(item["id"]) == "Jewels"]
        self.game.place_artifact(jewels[0]["id"], "Pottery")
        self.game.place_artifact(jewels[1]["id"], "Pottery")
        remaining = next(item for item in self.game.available_artifacts()
                         if item["id"] not in {jewels[0]["id"], jewels[1]["id"]})
        with self.assertRaisesRegex(ValueError, "already holds two"):
            self.game.place_artifact(remaining["id"], "Pottery")
        self.assertEqual(len(self.game.placed_artifacts("Pottery")), 2)
        self.game.undo_placement()
        self.assertIn(jewels[1]["id"], {item["id"] for item in self.game.available_artifacts()})

    def test_time_up_can_finalize_a_partial_round(self):
        item = self.game.available_artifacts()[0]
        correct_category = self.game.answer_table.search(item["id"])
        self.game.place_artifact(item["id"], correct_category)
        result = self.game.sort_artifacts(final=True)
        self.assertTrue(result["complete"])
        self.assertTrue(self.game.finished)
        self.assertEqual(result["score"], 17)


if __name__ == "__main__":
    unittest.main()
