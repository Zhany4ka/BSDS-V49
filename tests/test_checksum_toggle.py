import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder


class ChecksumToggleTests(unittest.TestCase):
    def test_reset_clears_both_accumulators(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(42)
        encoder.enableCheckSum(False)
        encoder.resetCheckSum()
        self.assertEqual(encoder.getCheckSum(), 0)

        encoder.enableCheckSum(True)
        self.assertEqual(encoder.getCheckSum(), 0)

    def test_reset_behaves_like_a_fresh_encoder(self):
        encoder = ChecksumEncoder()
        encoder.writeString("hello")
        encoder.writeInt(17)
        encoder.resetCheckSum()

        fresh = ChecksumEncoder()
        encoder.writeInt(9)
        fresh.writeInt(9)
        self.assertTrue(encoder.equals(fresh))

    def test_disabling_takes_a_snapshot(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        expected = encoder.getCheckSum()
        encoder.enableCheckSum(False)
        encoder.writeInt(123)
        self.assertEqual(encoder.getCheckSum(), expected)
        self.assertFalse(encoder.isCheckSumEnabled())

    def test_enabling_restores_the_snapshot(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        expected = encoder.getCheckSum()
        encoder.enableCheckSum(False)
        encoder.writeInt(123)
        encoder.enableCheckSum(True)
        self.assertEqual(encoder.getCheckSum(), expected)
        self.assertTrue(encoder.isCheckSumEnabled())

    def test_enable_is_idempotent(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        expected = encoder.getCheckSum()
        encoder.enableCheckSum(True)
        encoder.enableCheckSum(True)
        self.assertEqual(encoder.getCheckSum(), expected)

        encoder.enableCheckSum(False)
        encoder.enableCheckSum(False)
        self.assertEqual(encoder.getCheckSum(), expected)

    def test_re_enabled_encoder_continues_from_snapshot(self):
        encoder = ChecksumEncoder()
        encoder.writeInt(5)
        snapshot = encoder.getCheckSum()
        encoder.enableCheckSum(False)
        encoder.writeInt(123)
        encoder.enableCheckSum(True)
        encoder.writeInt(7)

        reference = ChecksumEncoder()
        reference.writeInt(5)
        reference.writeInt(7)
        self.assertTrue(encoder.equals(reference))
        self.assertEqual(encoder.getCheckSum(), reference.getCheckSum())
        self.assertNotEqual(snapshot, encoder.getCheckSum())


if __name__ == "__main__":
    unittest.main()
