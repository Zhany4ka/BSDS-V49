import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Locations import Locations


def write_table(path, rows, columns=2):
    lines = [",".join([""] * columns), ",".join([""] * columns)]
    lines.extend(",".join(row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class LocationsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_table(self.root / "locations.csv", [
            ["MapA", "false"],
            ["", "false"],
            ["MapB", "true"],
            ["MapC", "False"],
        ])

    def test_enabled_maps(self):
        self.assertEqual(Locations.getAllMaps(self.root), [0, 2])

    def test_blank_rows_do_not_create_duplicate_ids(self):
        ids = Locations.getAllMaps(self.root)
        self.assertEqual(len(ids), len(set(ids)))

    def test_method_is_static(self):
        self.assertEqual(Locations().getAllMaps(self.root), [0, 2])

    def test_short_rows_are_ignored(self):
        write_table(self.root / "locations.csv", [["OnlyName"], ["MapB", "false"]])
        self.assertEqual(Locations.getAllMaps(self.root), [1])


if __name__ == "__main__":
    unittest.main()
