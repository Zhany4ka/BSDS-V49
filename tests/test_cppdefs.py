import random
import unittest

from tests.support import REPO_ROOT  # noqa: F401  (adds repo root to sys.path)

from Classes.CPPDefs import CPPDefs


def reference_rotate(value, count, width, left):
    mask = (1 << width) - 1
    value &= mask
    count %= width
    if count == 0:
        return value
    if left:
        return ((value << count) | (value >> (width - count))) & mask
    return ((value >> count) | (value << (width - count))) & mask


class RotateTests(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(CPPDefs.rotl8(0x81, 1), 0x03)
        self.assertEqual(CPPDefs.rotr8(0x81, 1), 0xC0)
        self.assertEqual(CPPDefs.rotl16(0x8001, 1), 0x0003)
        self.assertEqual(CPPDefs.rotr16(0x8001, 1), 0xC000)
        self.assertEqual(CPPDefs.rotl32(0x80000000, 1), 0x00000001)
        self.assertEqual(CPPDefs.rotr32(0x00000001, 1), 0x80000000)
        self.assertEqual(CPPDefs.rotl32(0xDEADBEEF, 8), 0xADBEEFDE)
        self.assertEqual(CPPDefs.rotl64(0x8000000000000000, 1), 1)
        self.assertEqual(CPPDefs.rotr64(1, 1), 0x8000000000000000)

    def test_results_are_masked_to_native_width(self):
        self.assertEqual(CPPDefs.rotr32(0xFFFFFFFF, 1), 0xFFFFFFFF)
        self.assertEqual(CPPDefs.rotl32(0xFFFFFFFF, 1), 0xFFFFFFFF)
        self.assertEqual(CPPDefs.rotl32(-1, 1), 0xFFFFFFFF)
        self.assertEqual(CPPDefs.rotr16(0x12345, 0), 0x2345)
        self.assertEqual(CPPDefs.rotl8(0x1FF, 0), 0xFF)
        self.assertEqual(CPPDefs.rotr64(-1, 1), 0xFFFFFFFFFFFFFFFF)

    def test_zero_and_full_width_rotation_are_identity(self):
        cases = (
            (CPPDefs.rotl8, 8), (CPPDefs.rotr8, 8),
            (CPPDefs.rotl16, 16), (CPPDefs.rotr16, 16),
            (CPPDefs.rotl32, 32), (CPPDefs.rotr32, 32),
            (CPPDefs.rotl64, 64), (CPPDefs.rotr64, 64),
        )
        for rotate, width in cases:
            mask = (1 << (width * 4)) - 1
            self.assertEqual(rotate(mask, 0), mask)
            self.assertEqual(rotate(mask, width), mask)

    def test_counts_are_normalised_modulo_width(self):
        self.assertEqual(CPPDefs.rotl8(0x12, 9), CPPDefs.rotl8(0x12, 1))
        self.assertEqual(CPPDefs.rotr32(0x12345678, 33), CPPDefs.rotr32(0x12345678, 1))
        self.assertEqual(CPPDefs.rotl32(0x12345678, -1), CPPDefs.rotr32(0x12345678, 1))

    def test_cpp_alias_names_delegate_correctly(self):
        self.assertEqual(CPPDefs.__ROL1__(0x81, 1), CPPDefs.rotl8(0x81, 1))
        self.assertEqual(CPPDefs.__ROL2__(0x8001, 1), CPPDefs.rotl16(0x8001, 1))
        self.assertEqual(CPPDefs.__ROL4__(0x80000000, 1), CPPDefs.rotl32(0x80000000, 1))
        self.assertEqual(CPPDefs.__ROL8__(1, 63), CPPDefs.rotl64(1, 63))
        self.assertEqual(CPPDefs.__ROR1__(0x81, 1), CPPDefs.rotr8(0x81, 1))
        self.assertEqual(CPPDefs.__ROR2__(0x8001, 1), CPPDefs.rotr16(0x8001, 1))
        self.assertEqual(CPPDefs.__ROR4__(1, 1), CPPDefs.rotr32(1, 1))
        self.assertEqual(CPPDefs.__ROR8__(1, 1), CPPDefs.rotr64(1, 1))

    def test_random_values_match_reference_model(self):
        generator = random.Random(20260101)
        for width in (8, 16, 32, 64):
            left = getattr(CPPDefs, f"rotl{width}")
            right = getattr(CPPDefs, f"rotr{width}")
            for _ in range(200):
                value = generator.getrandbits(width + 8)
                count = generator.randrange(width)
                self.assertEqual(left(value, count), reference_rotate(value, count, width, True))
                self.assertEqual(right(value, count), reference_rotate(value, count, width, False))

    def test_left_and_right_are_inverse(self):
        generator = random.Random(7)
        for _ in range(100):
            value = generator.getrandbits(32)
            count = generator.randrange(32)
            self.assertEqual(CPPDefs.rotr32(CPPDefs.rotl32(value, count), count), value)
            self.assertEqual(CPPDefs.rotl32(CPPDefs.rotr32(value, count), count), value)


if __name__ == "__main__":
    unittest.main()
