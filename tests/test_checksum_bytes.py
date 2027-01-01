import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder, MASK32


def ror(value, count):
    return ((value >> count) | (value << (32 - count))) & MASK32


class ChecksumBytesTests(unittest.TestCase):
    def test_non_empty_bytes_add_length_and_marker(self):
        encoder = ChecksumEncoder()
        encoder.writeBytes(b"abc", 3)
        self.assertEqual(encoder.getCheckSum(), 3 + 38)

    def test_empty_bytes_are_not_treated_as_null(self):
        encoder = ChecksumEncoder()
        encoder.writeBytes(b"", 0)
        self.assertEqual(encoder.getCheckSum(), 38)

    def test_none_bytes_use_null_marker(self):
        encoder = ChecksumEncoder()
        encoder.writeBytes(None, 0)
        self.assertEqual(encoder.getCheckSum(), 37)

    def test_bytes_checksum_accumulates_with_previous_state(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(1234)
        before = encoder.getCheckSum()
        encoder.writeBytes(b"payload", 7)
        self.assertEqual(encoder.getCheckSum(), (ror(before, 31) + 7 + 38) & MASK32)

    def test_bytes_write_is_not_a_noop_for_checksum(self):
        encoder = ChecksumEncoder()
        encoder.writeBytes(b"x", 1)
        self.assertNotEqual(encoder.getCheckSum(), 0)

    def test_large_length_is_masked(self):
        encoder = ChecksumEncoder()
        encoder.writeBytes(b"x" * 0xFFFFFF, 0xFFFFFF)
        self.assertEqual(encoder.getCheckSum(), (0xFFFFFF + 38) & MASK32)


if __name__ == "__main__":
    unittest.main()
