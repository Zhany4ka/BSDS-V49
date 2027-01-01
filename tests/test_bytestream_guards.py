import unittest

from tests.support import make_stream

from Classes.Errors import StreamUnderflowError


class DestroyedStreamTests(unittest.TestCase):
    def test_primitive_reads_after_destroy_raise_underflow(self):
        actions = {
            "readByte": lambda stream: stream.readByte(),
            "readInt8": lambda stream: stream.readInt8(),
            "readInt16": lambda stream: stream.readInt16(),
            "readInt24": lambda stream: stream.readInt24(),
            "readInt": lambda stream: stream.readInt(),
            "readIntLittleEndian": lambda stream: stream.readIntLittleEndian(),
            "readShort": lambda stream: stream.readShort(),
            "readLong": lambda stream: stream.readLong(),
            "readLongLong": lambda stream: stream.readLongLong(),
            "readBoolean": lambda stream: stream.readBoolean(),
            "readBytes": lambda stream: stream.readBytes(1),
            "readBytesWithoutLength": lambda stream: stream.readBytesWithoutLength(),
            "readString": lambda stream: stream.readString(),
            "readStringReference": lambda stream: stream.readStringReference(),
            "readCompressedString": lambda stream: stream.readCompressedString(),
            "readVInt": lambda stream: stream.readVInt(),
            "readVLong": lambda stream: stream.readVLong(),
            "getDataPointer": lambda stream: stream.getDataPointer(),
        }
        for name, action in actions.items():
            with self.subTest(action=name):
                stream = make_stream(b"\x00\x01\x02\x03")
                stream.destroy()
                with self.assertRaises(StreamUnderflowError):
                    action(stream)

    def test_boolean_read_after_destroy_reports_the_same_error_as_other_reads(self):
        stream = make_stream(b"\x01")
        stream.destroy()
        with self.assertRaises(StreamUnderflowError) as caught:
            stream.readBoolean()
        self.assertIn("boolean", str(caught.exception))


class CursorValidationTests(unittest.TestCase):
    def test_negative_skip_is_rejected_without_moving_the_cursor(self):
        stream = make_stream(b"abc")
        stream.readByte()
        before = stream.getOffset()
        with self.assertRaises(ValueError):
            stream.skip(-1)
        self.assertEqual(stream.getOffset(), before)

    def test_non_integer_skip_is_rejected(self):
        for value in ("2", None, 1.5, True):
            with self.subTest(value=value):
                stream = make_stream(b"abc")
                with self.assertRaises(ValueError):
                    stream.skip(value)
                self.assertEqual(stream.getOffset(), 0)

    def test_skip_past_the_end_is_still_allowed_for_writers(self):
        stream = make_stream(b"ab")
        stream.skip(4)
        self.assertEqual(stream.getOffset(), 4)

    def test_set_offset_rejects_negative_offsets(self):
        stream = make_stream(b"abc")
        with self.assertRaises(ValueError):
            stream.setOffset(-1, 0)
        self.assertEqual(stream.getOffset(), 0)

    def test_set_offset_rejects_bit_offsets_outside_one_byte(self):
        for bitoffset in (-1, 8, 100):
            with self.subTest(bitoffset=bitoffset):
                stream = make_stream(b"abc")
                with self.assertRaises(ValueError):
                    stream.setOffset(1, bitoffset)
                self.assertEqual(stream.getOffset(), 0)

    def test_set_offset_accepts_the_full_valid_range(self):
        stream = make_stream(b"abc")
        for bitoffset in range(8):
            stream.setOffset(2, bitoffset)
            self.assertEqual(stream.getOffset(), 2)
            self.assertEqual(stream.getBitOffset(), bitoffset)


if __name__ == "__main__":
    unittest.main()
