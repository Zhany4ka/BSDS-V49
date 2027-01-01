import unittest

from tests.support import make_stream

from Classes.Errors import StreamUnderflowError


class UnderflowErrorTypeTests(unittest.TestCase):
    def test_error_is_an_eof_error(self):
        self.assertTrue(issubclass(StreamUnderflowError, EOFError))
        self.assertTrue(issubclass(StreamUnderflowError, Exception))


class EmptyStreamTests(unittest.TestCase):
    def test_all_fixed_width_reads_raise_underflow(self):
        cases = {
            "readBoolean": lambda s: s.readBoolean(),
            "readByte": lambda s: s.readByte(),
            "readInt8": lambda s: s.readInt8(),
            "readInt16": lambda s: s.readInt16(),
            "readInt24": lambda s: s.readInt24(),
            "readInt": lambda s: s.readInt(),
            "readIntLittleEndian": lambda s: s.readIntLittleEndian(),
            "readShort": lambda s: s.readShort(),
            "readLongLong": lambda s: s.readLongLong(),
            "readLong": lambda s: s.readLong(),
            "readString": lambda s: s.readString(),
            "readStringReference": lambda s: s.readStringReference(),
            "readVInt": lambda s: s.readVInt(),
            "readVLong": lambda s: s.readVLong(),
            "readBytes": lambda s: s.readBytes(4),
            "readBytesLength": lambda s: s.readBytesLength(),
            "readBytesWithoutLength": lambda s: s.readBytesWithoutLength(),
            "readCompressedString": lambda s: s.readCompressedString(),
        }
        for name, operation in cases.items():
            with self.subTest(method=name):
                with self.assertRaises(StreamUnderflowError):
                    operation(make_stream(b""))


class TruncatedStreamTests(unittest.TestCase):
    def test_fixed_width_reads_require_all_bytes(self):
        cases = (
            ("readInt", 3), ("readIntLittleEndian", 3), ("readShort", 1),
            ("readInt16", 1), ("readInt24", 2), ("readLongLong", 7),
            ("readBytesLength", 3), ("readBoolean", 0),
        )
        for method, available in cases:
            with self.subTest(method=method):
                stream = make_stream(b"\x01" * available)
                with self.assertRaises(StreamUnderflowError):
                    getattr(stream, method)()

    def test_failed_fixed_width_read_does_not_advance_offset(self):
        stream = make_stream(b"\x01\x02\x03")
        with self.assertRaises(StreamUnderflowError):
            stream.readInt()
        self.assertEqual(stream.getOffset(), 0)

    def test_error_message_contains_offsets_and_availability(self):
        stream = make_stream(b"\x01")
        with self.assertRaises(StreamUnderflowError) as caught:
            stream.readInt()
        message = str(caught.exception)
        self.assertIn("4", message)
        self.assertIn("offset 0", message)
        self.assertIn("1 available", message)

    def test_truncated_string_body_is_rejected(self):
        stream = make_stream(b"\x00\x00\x00\x05abc")
        with self.assertRaises(StreamUnderflowError):
            stream.readString()

    def test_truncated_string_reference_body_is_rejected(self):
        stream = make_stream(b"\x00\x00\x00\x05abc")
        with self.assertRaises(StreamUnderflowError):
            stream.readStringReference(10)

    def test_truncated_vint_continuation_is_rejected(self):
        stream = make_stream(b"\x80\x80")
        with self.assertRaises(StreamUnderflowError):
            stream.readVInt()

    def test_truncated_raw_bytes_are_rejected(self):
        stream = make_stream(b"abc")
        with self.assertRaises(StreamUnderflowError):
            stream.readBytes(5)

    def test_truncated_length_prefixed_bytes_are_rejected(self):
        stream = make_stream(b"\x00\x00\x00\x05abc")
        with self.assertRaises(StreamUnderflowError):
            stream.readBytesWithoutLength()


class BoundaryReadTests(unittest.TestCase):
    def test_exact_end_reads_succeed(self):
        stream = make_stream(b"\x00\x00\x00\x03abc")
        self.assertEqual(stream.readBytesWithoutLength(), b"abc")
        self.assertTrue(stream.isAtEnd())

    def test_zero_length_read_at_end_succeeds(self):
        stream = make_stream(b"")
        self.assertEqual(stream.readBytes(0), b"")
        self.assertEqual(stream.getOffset(), 0)

    def test_read_boolean_with_invalid_partial_state_is_rejected(self):
        stream = make_stream(b"\x01")
        stream.setOffset(0, 3)
        with self.assertRaises(StreamUnderflowError):
            stream.readBoolean()


if __name__ == "__main__":
    unittest.main()
