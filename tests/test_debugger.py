import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Debugger import Debugger


def capture(function):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        function()
    return output.getvalue()


class DebuggerTests(unittest.TestCase):
    def test_single_argument_warning(self):
        self.assertEqual(capture(lambda: Debugger.warning("careful")), "[WARNING] careful\n")

    def test_variadic_warning_matches_ByteStream_usage(self):
        output = capture(lambda: Debugger.warning("readBytes too long array, max", 1000))
        self.assertEqual(output, "[WARNING] readBytes too long array, max 1000\n")

    def test_variadic_error(self):
        output = capture(lambda: Debugger.error("bad value", 7, "bytes"))
        self.assertEqual(output, "[ERROR] bad value 7 bytes\n")

    def test_non_string_details_are_converted(self):
        output = capture(lambda: Debugger.warning("value", None, True, 3.5))
        self.assertEqual(output, "[WARNING] value None True 3.5\n")


if __name__ == "__main__":
    unittest.main()
