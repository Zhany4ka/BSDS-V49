import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.PlayerThumbnails import PlayerThumbnails


def row(name, flag):
    return [name, "", "", "", "", "", "", "", flag]


def write_table(path, rows):
    lines = [",".join([""] * 9), ",".join([""] * 9)]
    lines.extend(",".join(item) for item in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class PlayerThumbnailsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_table(self.root / "player_thumbnails.csv", [
            row("ThumbA", "true"),
            row("ThumbB", "false"),
            row("", "true"),
            row("ThumbC", "TRUE"),
        ])

    def test_only_enabled_thumbnails_are_returned(self):
        self.assertEqual(PlayerThumbnails.getThumbnailsID(self.root), [0, 2])

    def test_blank_row_does_not_consume_an_id(self):
        self.assertEqual(PlayerThumbnails.getThumbnailsID(self.root)[-1], 2)

    def test_method_is_static(self):
        self.assertEqual(PlayerThumbnails().getThumbnailsID(self.root), [0, 2])

    def test_short_rows_are_ignored(self):
        write_table(self.root / "player_thumbnails.csv", [["Short"], row("ThumbD", "true")])
        self.assertEqual(PlayerThumbnails.getThumbnailsID(self.root), [1])


if __name__ == "__main__":
    unittest.main()
