import random
import unittest

from tests.support import make_stream, stream_bytes


class CompressedStringTests(unittest.TestCase):
    def test_roundtrip_small(self):
        for value in (b"", b"a", b"hello world", "héllo".encode("utf-8")):
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeCompressedString(value)
                decoded = make_stream(stream_bytes(stream)).readCompressedString()
                self.assertEqual(decoded, value)

    def test_roundtrip_large_incompressible_payload(self):
        value = random.Random(42).randbytes(3000)
        stream = make_stream()
        stream.writeCompressedString(value)
        self.assertGreater(len(stream_bytes(stream)), 1000)
        self.assertEqual(
            make_stream(stream_bytes(stream)).readCompressedString(),
            value,
        )

    def test_layout_and_offset_tracking(self):
        value = b"payload" * 10
        stream = make_stream()
        stream.writeCompressedString(value)
        payload = stream_bytes(stream)
        compressed_size = int.from_bytes(payload[:4], "big") - 4
        self.assertEqual(int.from_bytes(payload[4:8], "little"), len(value))
        self.assertEqual(len(payload), 8 + compressed_size)
        self.assertEqual(stream.getOffset(), len(payload))
        self.assertEqual(stream.getLength(), len(payload))

    def test_followed_by_another_field(self):
        stream = make_stream()
        stream.writeCompressedString(b"abc")
        stream.writeInt(0x01020304)
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual(decoded.readCompressedString(), b"abc")
        self.assertEqual(decoded.readInt(), 0x01020304)
        self.assertTrue(decoded.isAtEnd())

    def test_none_is_written_as_compressed_empty_data(self):
        stream = make_stream()
        stream.writeCompressedString(None)
        self.assertEqual((make_stream(stream_bytes(stream)).readCompressedString()), b"")

    def test_invalid_short_length_is_rejected_without_crashing(self):
        for length in (0, 1, 2, 3):
            with self.subTest(length=length):
                payload = length.to_bytes(4, "big") + b"\x00\x00\x00\x00"
                self.assertEqual(make_stream(payload).readCompressedString(), b"")

    def test_null_length_marker(self):
        import contextlib
        import io

        payload = b"\xff\xff\xff\xff\x00\x00\x00\x00"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = make_stream(payload).readCompressedString()
        self.assertEqual(result, b"")
        self.assertEqual(output.getvalue(), "")

    def test_bad_length_short_compressed_payload_is_rejected(self):
        from Classes.Errors import StreamUnderflowError

        payload = b"\x00\x00\x00\x10\x04\x00\x00\x00short"
        with self.assertRaises(StreamUnderflowError):
            make_stream(payload).readCompressedString()


if __name__ == "__main__":
    unittest.main()
