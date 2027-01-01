import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Utility import Utility


class AsciiOnlyStdout(io.StringIO):
    """A stdout fake that rejects every non-ASCII character like a cp1251 console."""

    def write(self, text):
        text.encode("ascii")
        return super().write(text)


class UtilityTests(unittest.TestCase):
    def test_parse_fields_layout(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Utility.parseFields({"A": 1, "B": "two"})
        self.assertEqual(output.getvalue(), "\nA: 1\nB: two\n\n")

    def test_empty_fields_print_only_blank_lines(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Utility.parseFields({})
        self.assertEqual(output.getvalue(), "\n\n")

    def test_unicode_values_are_printed_when_console_supports_them(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Utility.parseFields({"Name": "héllo"})
        self.assertIn("Name: héllo", output.getvalue())

    def test_unencodable_values_fall_back_to_ascii_escapes(self):
        output = AsciiOnlyStdout()
        with contextlib.redirect_stdout(output):
            Utility.parseFields({"Name": "héllo 😀"})
        printed = output.getvalue()
        self.assertIn("Name:", printed)
        self.assertIn("\\xe9", printed)
        self.assertIn("\\U0001f600", printed)

    def test_safe_print_defaults_to_newline(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Utility._safe_print()
        self.assertEqual(output.getvalue(), "\n")


if __name__ == "__main__":
    unittest.main()
