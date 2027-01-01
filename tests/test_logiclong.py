import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Logic.LogicLong import LogicLong


class LogicLongTests(unittest.TestCase):
    def test_default_constructor(self):
        value = LogicLong()
        self.assertEqual((value.high, value.low), (0, 0))
        self.assertTrue(value.isZero())

    def test_two_argument_constructor(self):
        value = LogicLong(5, 9)
        self.assertEqual((value.high, value.low), (5, 9))
        self.assertFalse(value.isZero())

    def test_clone_is_independent(self):
        original = LogicLong(1, 2)
        clone = LogicLong.clone(original)
        clone.high = 7
        clone.low = 8
        self.assertEqual((original.high, original.low), (1, 2))
        self.assertEqual((clone.high, clone.low), (7, 8))

    def test_equals(self):
        self.assertTrue(LogicLong(1, 2).equals(LogicLong(1, 2)))
        self.assertFalse(LogicLong(1, 2).equals(LogicLong(2, 1)))
        self.assertFalse(LogicLong(1, 2).equals(None))
        self.assertFalse(LogicLong(1, 2).equals((1, 2)))

    def test_zero_detection_only_for_both_zero(self):
        self.assertTrue(LogicLong(0, 0).isZero())
        self.assertFalse(LogicLong(1, 0).isZero())
        self.assertFalse(LogicLong(0, 1).isZero())

    def test_greater_than_compares_high_then_low(self):
        self.assertTrue(LogicLong(2, 0).greaterThan(LogicLong(1, 0xFFFFFFFF)))
        self.assertTrue(LogicLong(2, 1).greaterThan(LogicLong(2, 0)))
        self.assertFalse(LogicLong(2, 0).greaterThan(LogicLong(2, 1)))
        self.assertFalse(LogicLong(2, 0).greaterThan(LogicLong(2, 0)))
        self.assertFalse(LogicLong(2, 0).greaterThan(None))

    def test_hash_code_is_stable(self):
        self.assertEqual(LogicLong(3, 4).hashCode(), 3 * 31 + 4)
        self.assertEqual(LogicLong(3, 4).hashCode(), LogicLong(3, 4).hashCode())

    def test_set_replaces_both_halves(self):
        value = LogicLong(1, 2)
        value.set(0x12345678, 0x9ABCDEF0)
        self.assertEqual((value.high, value.low), (0x12345678, 0x9ABCDEF0))

    def test_set_masks_to_32_bits(self):
        value = LogicLong()
        value.set(0x1FFFFFFFF, -1)
        self.assertEqual((value.high, value.low), (0xFFFFFFFF, 0xFFFFFFFF))

    def test_static_half_getters(self):
        self.assertEqual(LogicLong.getHigherInt(1 << 40), 256)
        self.assertEqual(LogicLong.getLowerInt(1 << 40), 0)
        self.assertEqual(LogicLong.getHigherInt(-1), 0xFFFFFFFF)
        self.assertEqual(LogicLong.getLowerInt(-1), 0xFFFFFFFF)
        self.assertEqual(LogicLong.getHigherInt(0xFFFFFFFF00000001 - (1 << 64)), 0xFFFFFFFF)
        self.assertEqual(LogicLong.getLowerInt(0xFFFFFFFF00000001 - (1 << 64)), 1)

    def test_to_long_roundtrip(self):
        for high, low in ((0, 1), (1, 0), (0xFFFFFFFF, 0xFFFFFFFF), (0x7FFFFFFF, 0xFFFFFFFF), (0, 0x80000000)):
            packed = LogicLong.toLong(high, low)
            self.assertEqual(LogicLong.getHigherInt(packed), high)
            self.assertEqual(LogicLong.getLowerInt(packed), low)
            self.assertEqual(LogicLong(high, low).getLong(), packed)

    def test_to_long_returns_signed_64_bit_value(self):
        self.assertEqual(LogicLong.toLong(0, 1), 1)
        self.assertEqual(LogicLong.toLong(0, 0xFFFFFFFF), 0xFFFFFFFF)
        self.assertEqual(LogicLong.toLong(0xFFFFFFFF, 0xFFFFFFFF), -1)
        self.assertEqual(LogicLong.toLong(0, 0x80000000), 0x80000000)
        self.assertEqual(LogicLong.toLong(0x80000000, 0), -(1 << 63))

    def test_to_string_prints_both_halves(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            LogicLong.toString("id", LogicLong(4, 5))
        self.assertIn("id", output.getvalue())
        self.assertIn("LogicLong(4,5)", output.getvalue())


if __name__ == "__main__":
    unittest.main()
