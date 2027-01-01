import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder, MASK32


def ror(value, count):
    return ((value >> count) | (value << (32 - count))) & MASK32


class ChecksumReferenceModelTests(unittest.TestCase):
    def test_accumulator_stays_unsigned_32_bit(self):
        encoder = ChecksumEncoder()
        for _ in range(20):
            encoder.writeInt(0x7FFFFFFF)
            self.assertGreaterEqual(encoder.getCheckSum(), 0)
            self.assertLessEqual(encoder.getCheckSum(), MASK32)

    def test_large_sequence_matches_uint32_reference(self):
        encoder = ChecksumEncoder()
        checksum = 0
        for value in (0, 1, -1, 63, 64, 0x7FFFFFFF, -0x80000000, 123456789):
            encoder.writeInt(value)
            checksum = (ror(checksum, 31) + value + 9) & MASK32
            self.assertEqual(encoder.getCheckSum(), checksum, value)

    def test_byte_and_boolean_mix_reference(self):
        encoder = ChecksumEncoder()
        checksum = 0
        checksum = (13 + ror(checksum, 31)) & MASK32
        encoder.writeBoolean(True)
        self.assertEqual(encoder.getCheckSum(), checksum)

        encoder.writeBoolean(False)
        checksum = (7 + ror(checksum, 31)) & MASK32
        self.assertEqual(encoder.getCheckSum(), checksum)

        for value in (0, 1, 127, 128, 255):
            encoder.writeByte(value)
            checksum = (ror(checksum, 31) + value + 11) & MASK32
            self.assertEqual(encoder.getCheckSum(), checksum, value)

    def test_short_int_and_vint_reference(self):
        encoder = ChecksumEncoder()
        checksum = 0
        for method, value, weight in (
            ("writeShort", 0x1234, 19),
            ("writeInt", -5, 9),
            ("writeVInt", -12345, 33),
            ("writeVInt", 2 ** 31 - 1, 33),
        ):
            getattr(encoder, method)(value)
            checksum = (ror(checksum, 31) + value + weight) & MASK32
            self.assertEqual(encoder.getCheckSum(), checksum, (method, value))

    def test_vlong_reference(self):
        encoder = ChecksumEncoder()
        encoder.writeVLong(5, 4181497)
        expected = (4181497 + ror(5 + ror(0, 31) + 65, 31) + 88) & MASK32
        self.assertEqual(encoder.getCheckSum(), expected)

    def test_masking_does_not_change_small_values(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        self.assertEqual(encoder.getCheckSum(), 14)
        encoder.writeByte(10)
        self.assertEqual(encoder.getCheckSum(), (ror(14, 31) + 10 + 11) & MASK32)

    def test_destruct_clears_state(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(1)
        encoder.writeBoolean(True)
        encoder.destruct()
        self.assertEqual(encoder.getCheckSum(), 0)
        self.assertTrue(encoder.isCheckSumEnabled())


if __name__ == "__main__":
    unittest.main()
