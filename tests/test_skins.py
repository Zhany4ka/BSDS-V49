import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Skins import Skins


def skin_row(name, conf, disabled, prefix):
    return [name, conf, disabled] + [""] * 18 + [prefix]


def write_table(path, rows, columns):
    lines = [",".join([""] * columns), ",".join([""] * columns)]
    lines.extend(",".join(row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class SkinsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_table(self.root / "characters.csv", [
            ["Alpha"], ["Beta"], ["Gamma"],
        ], columns=1)
        write_table(self.root / "skin_confs.csv", [
            ["Alpha_Default", "Alpha"],
            ["Alpha_Star", "Alpha"],
            ["Beta_Default", "Beta"],
        ], columns=2)
        write_table(self.root / "skins.csv", [
            skin_row("AlphaDefault", "Alpha_Default", "false", "Alpha_Default"),
            skin_row("AlphaStar", "Alpha_Star", "false", "Alpha_Default"),
            skin_row("AlphaHidden", "Alpha_Star", "true", "Alpha_Default"),
            skin_row("BetaDefault", "Beta_Default", "false", "Beta_Default"),
        ], columns=22)

    def tearDown(self):
        pass

    def test_skin_ids(self):
        self.assertEqual(Skins.getSkinsID(self.root), [0, 1, 3])

    def test_brawler_by_skin(self):
        self.assertEqual(Skins.getBrawlerBySkin(0, self.root), 0)
        self.assertEqual(Skins.getBrawlerBySkin(2, self.root), 0)
        self.assertEqual(Skins.getBrawlerBySkin(3, self.root), 1)
        self.assertIsNone(Skins.getBrawlerBySkin(99, self.root))

    def test_skin_info_by_id(self):
        self.assertEqual(
            Skins.getSkinInfoByID(1, self.root),
            [1, "AlphaStar", "Alpha_Star", "false", "Alpha_Default"],
        )
        self.assertIsNone(Skins.getSkinInfoByID(99, self.root))

    def test_skin_info_by_name(self):
        self.assertEqual(
            Skins.getSkinInfoByName("BetaDefault", self.root),
            [3, "BetaDefault", "Beta_Default", "false", "Beta_Default"],
        )
        self.assertIsNone(Skins.getSkinInfoByName("Missing", self.root))

    def test_all_skins_info(self):
        result = Skins.getSkinsInfo(self.root)
        self.assertEqual([row[0] for row in result], [0, 1, 2, 3])
        self.assertEqual(result[2][1], "AlphaHidden")

    def test_skins_for_brawler(self):
        result = Skins.getSkinsForBrawler("Alpha", self.root)
        self.assertEqual([row[0] for row in result], [0, 1])
        result = Skins.getSkinsForBrawler("beta", self.root)
        self.assertEqual([row[0] for row in result], [3])
        self.assertEqual(Skins.getSkinsForBrawler("Gamma", self.root), [])

    def test_brawler_skins(self):
        self.assertEqual(Skins.getBrawlerSkins(0, self.root), [0, 1, 2])
        self.assertEqual(Skins.getBrawlerSkins(1, self.root), [3])
        self.assertEqual(Skins.getBrawlerSkins(2, self.root), [])
        self.assertEqual(Skins.getBrawlerSkins(99, self.root), [])

    def test_getters_no_longer_print(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Skins.getSkinInfoByID(0, self.root)
            Skins.getSkinsInfo(self.root)
            Skins.getSkinsForBrawler("Alpha", self.root)
        self.assertEqual(output.getvalue(), "")

    def test_methods_are_static(self):
        self.assertEqual(Skins().getSkinsID(self.root), [0, 1, 3])

    def test_short_rows_are_ignored(self):
        write_table(self.root / "skins.csv", [
            ["Short"],
            skin_row("AlphaDefault", "Alpha_Default", "false", "Alpha_Default"),
        ], columns=22)
        self.assertEqual(Skins.getSkinsID(self.root), [1])
        self.assertEqual(
            [row[0] for row in Skins.getSkinsForBrawler("Alpha", self.root)], [1]
        )


if __name__ == "__main__":
    unittest.main()
