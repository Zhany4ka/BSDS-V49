import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Files.Classes.Characters import Characters


def row(name, disabled, kind):
    values = [name, "", disabled] + [""] * 21 + [kind]
    return values


def write_characters(path, rows):
    lines = [",".join([""] * 25), ",".join([""] * 25)]
    lines.extend(",".join(item) for item in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class CharactersTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        write_characters(self.root / "characters.csv", [
            row("HeroA", "false", "Hero"),
            row("DisabledHero", "true", "Hero"),
            row("MechaDudeBig", "false", "Hero"),
            row("Boss", "false", "Boss"),
            row("HeroB", "False", "Hero"),
        ])

    def test_returns_enabled_heroes_except_the_excluded_character(self):
        self.assertEqual(Characters.getBrawlersID(self.root), [0, 4])

    def test_method_is_static(self):
        self.assertEqual(Characters().getBrawlersID(self.root), [0, 4])

    def test_short_rows_are_ignored(self):
        write_characters(self.root / "characters.csv", [
            ["Short", "", "false"],
            row("HeroC", "false", "Hero"),
        ])
        self.assertEqual(Characters.getBrawlersID(self.root), [1])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            Characters.getBrawlersID(self.root / "does-not-exist")


if __name__ == "__main__":
    unittest.main()
