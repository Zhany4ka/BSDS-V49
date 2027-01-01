import unittest

from tests.support import make_stream


class StreamClearTests(unittest.TestCase):
    def test_clear_resets_buffer_offsets_and_length(self):
        stream = make_stream()
        stream.writeInt(5)
        stream.resetOffset()
        stream.writeBoolean(True)
        stream.clear()
        self.assertEqual(stream.getByteArray(), b"")
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getBitOffset(), 0)
        self.assertEqual(stream.getLength(), 0)
        self.assertTrue(stream.isAtEnd())

    def test_clear_accepts_legacy_capacity_argument(self):
        stream = make_stream()
        stream.writeInt(5)
        stream.clear(1024)
        self.assertEqual(stream.getByteArray(), b"")
        self.assertEqual(stream.getLength(), 0)

    def test_stream_is_reusable_after_clear(self):
        stream = make_stream()
        stream.writeInt(5)
        stream.clear()
        stream.writeVInt(-3)
        self.assertEqual(make_stream(bytes(stream.messagePayload)).readVInt(), -3)
        self.assertEqual(stream.getOffset(), 1)


class StreamCapacityTests(unittest.TestCase):
    def test_ensure_capacity_zero_fills_after_offset(self):
        stream = make_stream(b"\x01\x02")
        stream.setOffset(1, 0)
        stream.ensureCapacity(3)
        self.assertEqual(bytes(stream.messagePayload), b"\x01\x02\x00\x00")
        self.assertEqual(stream.getOffset(), 1)
        self.assertEqual(stream.getLength(), 4)

    def test_ensure_capacity_does_not_shrink(self):
        stream = make_stream(b"\x01\x02\x03\x04")
        stream.ensureCapacity(2)
        self.assertEqual(bytes(stream.messagePayload), b"\x01\x02\x03\x04")
        self.assertEqual(stream.getLength(), 4)

    def test_ensure_capacity_zero_is_noop(self):
        stream = make_stream(b"abc")
        stream.ensureCapacity(0)
        self.assertEqual(bytes(stream.messagePayload), b"abc")

    def test_ensure_capacity_rejects_negative_length(self):
        with self.assertRaises(ValueError):
            make_stream().ensureCapacity(-1)

    def test_ensure_capacity_after_skip_covers_gap(self):
        stream = make_stream(b"\x01\x02")
        stream.skip(4)
        stream.ensureCapacity(2)
        self.assertEqual(bytes(stream.messagePayload), b"\x01\x02\x00\x00\x00\x00")
        self.assertEqual(stream.getLength(), 6)


class StreamRemovalTests(unittest.TestCase):
    def test_remove_byte_array_resets_state(self):
        stream = make_stream(b"abcd")
        stream.readInt()
        stream.removeByteArray()
        self.assertEqual(stream.getByteArray(), b"")
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getLength(), 0)
        self.assertEqual(stream.getBitOffset(), 0)


if __name__ == "__main__":
    unittest.main()
