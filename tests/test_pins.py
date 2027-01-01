import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Pins import Pins


def write_table(path, rows, columns=2):
    lines = [",".join([""] * columns), ",".join([""] * columns)]
    lines.extend(",".join(row) for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class PinsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_table(self.root / "emotes.csv", [
            ["PinA", "false"],
            ["", "false"],
            ["PinB", "true"],
            ["PinC", "FALSE"],
        ])

    def test_enabled_pins(self):
        self.assertEqual(Pins.getPinsID(self.root), [0, 2])

    def test_blank_rows_are_skipped(self):
        self.assertEqual(len(Pins.getPinsID(self.root)), len(set(Pins.getPinsID(self.root))))

    def test_method_is_static(self):
        self.assertEqual(Pins().getPinsID(self.root), [0, 2])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            Pins.getPinsID(self.root / "missing")


if __name__ == "__main__":
    unittest.main()
