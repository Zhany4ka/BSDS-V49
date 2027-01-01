import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Logic.LogicStringUtil import LogicStringUtil


class LogicStringUtilTests(unittest.TestCase):
    def test_ascii_bytes(self):
        self.assertEqual(LogicStringUtil.getBytes("Brawl"), b"Brawl")

    def test_utf8_bytes(self):
        self.assertEqual(LogicStringUtil.getBytes("é"), "é".encode("utf-8"))
        self.assertEqual(LogicStringUtil.getBytes("😀"), "😀".encode("utf-8"))

    def test_bytes_input_is_preserved(self):
        self.assertEqual(LogicStringUtil.getBytes(b"raw"), b"raw")
        self.assertEqual(LogicStringUtil.getBytes(bytearray(b"raw")), b"raw")

    def test_byte_length_of_bytes(self):
        self.assertEqual(LogicStringUtil.getByteLength(b"abc"), 3)
        self.assertEqual(LogicStringUtil.getByteLength("é".encode("utf-8")), 2)

    def test_byte_length_of_text_uses_utf8(self):
        self.assertEqual(LogicStringUtil.getByteLength("abc"), 3)
        self.assertEqual(LogicStringUtil.getByteLength("é"), 2)
        self.assertEqual(LogicStringUtil.getByteLength("😀"), 4)

    def test_empty_values(self):
        self.assertEqual(LogicStringUtil.getBytes(""), b"")
        self.assertEqual(LogicStringUtil.getByteLength(""), 0)
        self.assertEqual(LogicStringUtil.getByteLength(b""), 0)


if __name__ == "__main__":
    unittest.main()
