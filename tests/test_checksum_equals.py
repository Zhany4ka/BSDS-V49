import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.ChecksumEncoder import ChecksumEncoder


class ChecksumEqualsTests(unittest.TestCase):
    def test_two_enabled_encoders_can_be_compared(self):
        first = ChecksumEncoder()
        second = ChecksumEncoder()
        self.assertTrue(first.equals(second))

        first.writeInt(5)
        self.assertFalse(first.equals(second))

        second.writeInt(5)
        self.assertTrue(first.equals(second))

    def test_none_is_never_equal(self):
        self.assertFalse(ChecksumEncoder().equals(None))

    def test_effective_checksum_is_used_when_disabled(self):
        active = ChecksumEncoder()
        active.writeInt(5)

        paused = ChecksumEncoder()
        paused.writeInt(5)
        paused.enableCheckSum(False)
        paused.writeInt(999)  # ignored while checksums are disabled

        self.assertTrue(active.equals(paused))
        self.assertTrue(paused.equals(active))

    def test_stale_snapshot_is_not_compared_for_active_encoder(self):
        active = ChecksumEncoder()
        active.writeInt(5)
        active.enableCheckSum(False)
        active.enableCheckSum(True)
        active.writeInt(7)

        paused = ChecksumEncoder()
        paused.writeInt(5)
        paused.enableCheckSum(False)

        self.assertFalse(active.equals(paused))

    def test_both_disabled_compare_snapshots(self):
        first = ChecksumEncoder()
        first.writeInt(1)
        first.enableCheckSum(False)
        first.writeInt(50)

        second = ChecksumEncoder()
        second.writeInt(1)
        second.enableCheckSum(False)
        second.writeInt(60)

        self.assertTrue(first.equals(second))


if __name__ == "__main__":
    unittest.main()
