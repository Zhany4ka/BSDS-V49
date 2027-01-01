import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder, MASK32


def ror(value, count):
    return ((value >> count) | (value << (32 - count))) & MASK32


class ChecksumStringTests(unittest.TestCase):
    def test_null_string_uses_null_marker(self):
        encoder = ChecksumEncoder()
        encoder.writeString(None)
        self.assertEqual(encoder.getCheckSum(), 27)

    def test_empty_string_is_not_null(self):
        encoder = ChecksumEncoder()
        encoder.writeString("")
        self.assertEqual(encoder.getCheckSum(), 28)

    def test_ascii_string_uses_utf8_byte_length(self):
        encoder = ChecksumEncoder()
        encoder.writeString("abc")
        self.assertEqual(encoder.getCheckSum(), 31)

    def test_non_ascii_string_uses_utf8_byte_length(self):
        encoder = ChecksumEncoder()
        encoder.writeString("é")
        self.assertEqual(encoder.getCheckSum(), 30)

        encoder = ChecksumEncoder()
        encoder.writeString("😀")
        self.assertEqual(encoder.getCheckSum(), 32)

    def test_string_reference_uses_utf8_byte_length(self):
        encoder = ChecksumEncoder()
        encoder.writeStringReference("é")
        self.assertEqual(encoder.getCheckSum(), 40)

        encoder = ChecksumEncoder()
        encoder.writeStringReference(None)
        self.assertEqual(encoder.getCheckSum(), 38)

    def test_string_accumulates_on_previous_state(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(7)
        before = encoder.getCheckSum()
        encoder.writeString("héllo")
        self.assertEqual(encoder.getCheckSum(), (ror(before, 31) + 6 + 28) & MASK32)

    def test_string_reference_accumulates_on_previous_state(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(7)
        before = encoder.getCheckSum()
        encoder.writeStringReference("héllo")
        self.assertEqual(encoder.getCheckSum(), (ror(before, 31) + 6 + 38) & MASK32)


if __name__ == "__main__":
    unittest.main()
