import unittest

from tests.support import make_stream


class NavigationTests(unittest.TestCase):
    def test_skip_moves_offset_and_clears_bit_offset(self):
        stream = make_stream(b"\x01\x02\x03\x04")
        stream.skip(2)
        self.assertEqual(stream.getOffset(), 2)
        self.assertEqual(stream.getBitOffset(), 0)
        self.assertEqual(stream.readByte(), 3)

    def test_set_and_get_position(self):
        stream = make_stream(b"abcdef")
        stream.setOffset(4, 3)
        self.assertEqual(stream.getOffset(), 4)
        self.assertEqual(stream.getBitOffset(), 3)

    def test_reset_offset_restarts_reading(self):
        stream = make_stream(b"\x00\x00\x00\x07")
        self.assertEqual(stream.readInt(), 7)
        stream.resetOffset()
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getBitOffset(), 0)
        self.assertEqual(stream.readInt(), 7)

    def test_rewind_returns_to_start_and_preserves_length(self):
        stream = make_stream(b"\x00\x00\x00\x07rest")
        stream.readInt()
        stream.skip(2)
        stream.rewind()
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getLength(), 8)
        self.assertEqual(stream.readInt(), 7)
        self.assertEqual(stream.readBytes(4), b"rest")

    def test_is_at_end(self):
        stream = make_stream(b"\x01\x02")
        self.assertFalse(stream.isAtEnd())
        stream.readByte()
        self.assertFalse(stream.isAtEnd())
        stream.readByte()
        self.assertTrue(stream.isAtEnd())

    def test_get_length_after_writes(self):
        stream = make_stream()
        stream.writeInt(1)
        stream.writeInt(2)
        self.assertEqual(stream.getLength(), 8)
        self.assertEqual(stream.getOffset(), 8)
        self.assertGreaterEqual(stream.getLength(), stream.getOffset())

    def test_get_data_pointer_returns_current_byte(self):
        stream = make_stream(b"\x0a\x0b\x0c")
        stream.skip(1)
        self.assertEqual(stream.getDataPointer(), 0x0B)

    def test_get_data_pointer_at_end_raises_underflow(self):
        from Classes.Errors import StreamUnderflowError

        stream = make_stream(b"\x01")
        stream.readByte()
        with self.assertRaises(StreamUnderflowError):
            stream.getDataPointer()

    def test_capacity_increment_constant(self):
        self.assertEqual(make_stream().getCapacityIncrement(), 100)

    def test_get_byte_array_returns_payload(self):
        stream = make_stream(b"abc")
        self.assertEqual(bytes(stream.getByteArray()), b"abc")

    def test_destroy_releases_payload(self):
        stream = make_stream(b"abc")
        stream.destroy()
        self.assertIsNone(stream.getByteArray())
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getBitOffset(), 0)
        self.assertEqual(stream.getLength(), 0)

    def test_reset_starts_a_new_logical_payload_at_origin(self):
        stream = make_stream(b"abc")
        stream.readByte()
        stream.reset()
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getLength(), 0)
        self.assertEqual(bytes(stream.getByteArray()), b"abc")


if __name__ == "__main__":
    unittest.main()
