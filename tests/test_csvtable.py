import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.CsvTable import asset_path, iter_rows


class CsvTableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "sample.csv").write_text(
            "Name,Type,Flag\n"
            "//comment,header,row\n"
            "Alpha,1,true\n"
            ",blank,row\n"
            "Beta,2,false\n"
            "Gamma,3,true\n",
            encoding="utf-8",
        )

    def test_skips_two_header_rows_and_blank_names(self):
        rows = list(iter_rows("sample.csv", self.root))
        self.assertEqual([index for index, _ in rows], [0, 1, 2])
        self.assertEqual([row[0] for _, row in rows], ["Alpha", "Beta", "Gamma"])

    def test_regular_rows_are_parsed(self):
        rows = list(iter_rows("sample.csv", self.root))
        self.assertEqual(rows[1], (1, ["Beta", "2", "false"]))

    def test_bom_is_stripped_from_first_value(self):
        (self.root / "bom.csv").write_text(
            "Name,Type\nheader,header\nFirst,1\nSecond,2\n",
            encoding="utf-8-sig",
        )
        rows = list(iter_rows("bom.csv", self.root))
        self.assertEqual(rows[0][1][0], "First")

    def test_empty_file_yields_no_rows(self):
        (self.root / "empty.csv").write_text("", encoding="utf-8")
        self.assertEqual(list(iter_rows("empty.csv", self.root)), [])

    def test_only_header_rows_yields_no_rows(self):
        (self.root / "headers.csv").write_text("Name,Type\nheader,header\n", encoding="utf-8")
        self.assertEqual(list(iter_rows("headers.csv", self.root)), [])

    def test_quoted_fields_with_commas(self):
        (self.root / "quoted.csv").write_text(
            'Name,Description\nheader,header\n"A","look, ma"\n', encoding="utf-8"
        )
        rows = list(iter_rows("quoted.csv", self.root))
        self.assertEqual(rows[0][1], ["A", "look, ma"])

    def test_missing_file_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            list(iter_rows("absent.csv", self.root))

    def test_default_asset_directory_is_module_relative(self):
        path = asset_path("cards.csv")
        self.assertEqual(path.name, "cards.csv")
        self.assertEqual(path.parent.name, "csv_logic")
        self.assertEqual(path.parent.parent.name, "assets")

    def test_asset_path_with_custom_root(self):
        self.assertEqual(asset_path("cards.csv", self.root), self.root / "cards.csv")


if __name__ == "__main__":
    unittest.main()
