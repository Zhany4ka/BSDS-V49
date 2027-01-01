import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Cards import Cards


def write_table(path, rows):
    lines = ["Name,Col1,Col2,Col3,Col4,Col5,Col6,Col7", "//header,header,header,header,header,header,header,header"]
    lines.extend(",".join(row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class CardsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_table(self.root / "characters.csv", [
            ["Alpha", "", "", "", "", "", "", ""],
            ["Beta", "", "", "", "", "", "", ""],
            ["Gamma", "", "", "", "", "", "", ""],
        ])
        write_table(self.root / "cards.csv", [
            ["StarA", "", "", "Alpha", "false", "", "", "4"],
            ["BasicAlpha", "", "", "Alpha", "false", "", "", "0"],
            ["StarHidden", "", "", "Alpha", "true", "", "", "4"],
            ["StarBeta", "", "", "Beta", "false", "", "", "4"],
            ["BasicBeta", "", "", "Beta", "True", "", "", "0"],
            ["BasicGamma", "", "", "Gamma", "false", "", "", "0"],
        ])

    def test_starpower_ids(self):
        self.assertEqual(Cards.getStarpowersID(self.root), [0, 3])

    def test_brawler_unlock_ids(self):
        self.assertEqual(Cards.getBrawlersUnlockID(self.root), [1, 5])

    def test_starpowers_for_brawler(self):
        self.assertEqual(Cards.getBrawlerStarpowers(0, self.root), [0])
        self.assertEqual(Cards.getBrawlerStarpowers(1, self.root), [3])
        self.assertEqual(Cards.getBrawlerStarpowers(2, self.root), [])

    def test_unknown_brawler_has_no_starpowers(self):
        self.assertEqual(Cards.getBrawlerStarpowers(99, self.root), [])

    def test_brawler_unlock_id(self):
        self.assertEqual(Cards.getBrawlerUnlockID(0, self.root), 1)
        self.assertEqual(Cards.getBrawlerUnlockID(2, self.root), 5)
        self.assertEqual(Cards.getBrawlerUnlockID(1, self.root), 0)
        self.assertEqual(Cards.getBrawlerUnlockID(99, self.root), 0)

    def test_no_debug_output(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Cards.getBrawlerStarpowers(0, self.root)
            Cards.getStarpowersID(self.root)
        self.assertEqual(output.getvalue(), "")

    def test_methods_are_usable_on_instances(self):
        self.assertEqual(Cards().getStarpowersID(self.root), [0, 3])

    def test_card_type_matching_is_case_insensitive(self):
        write_table(self.root / "cards.csv", [
            ["StarA", "", "", "Alpha", "false", "", "", "4"],
            ["BasicA", "", "", "Alpha", "false", "", "", "0"],
            ["Hidden", "", "", "Alpha", "true", "", "", "4"],
        ])
        self.assertEqual(Cards.getStarpowersID(self.root), [0])
        self.assertEqual(Cards.getBrawlersUnlockID(self.root), [1])
        self.assertEqual(Cards.getBrawlerStarpowers(0, self.root), [0])
        self.assertEqual(Cards.getBrawlerUnlockID(0, self.root), 1)

    def test_short_rows_are_ignored(self):
        write_table(self.root / "cards.csv", [
            ["Short"],
            ["Star", "", "", "Alpha", "false", "", "", "4"],
        ])
        self.assertEqual(Cards.getStarpowersID(self.root), [1])


if __name__ == "__main__":
    unittest.main()
