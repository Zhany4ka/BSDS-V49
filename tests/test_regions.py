import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Regions import Regions


class RegionsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "regions.csv").write_text(
            "Name\nheader\nCA\n\nRU\nDE\n", encoding="utf-8"
        )

    def test_region_by_id(self):
        self.assertEqual(Regions.getRegionByID(0, self.root), "CA")
        self.assertEqual(Regions.getRegionByID(1, self.root), "RU")
        self.assertEqual(Regions.getRegionByID(2, self.root), "DE")

    def test_unknown_region_id_returns_zero(self):
        self.assertEqual(Regions.getRegionByID(99, self.root), 0)

    def test_id_by_region(self):
        self.assertEqual(Regions.getIDByRegion("CA", self.root), 0)
        self.assertEqual(Regions.getIDByRegion("RU", self.root), 1)
        self.assertEqual(Regions.getIDByRegion("DE", self.root), 2)

    def test_unknown_region_name_returns_zero(self):
        self.assertEqual(Regions.getIDByRegion("XX", self.root), 0)

    def test_blank_rows_are_skipped(self):
        self.assertEqual(Regions.getIDByRegion("DE", self.root), 2)

    def test_methods_are_usable_on_instances_and_classes(self):
        self.assertEqual(Regions().getRegionByID(0, self.root), "CA")
        self.assertEqual(Regions().getIDByRegion("RU", self.root), 1)


if __name__ == "__main__":
    unittest.main()
