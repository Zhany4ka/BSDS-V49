import contextlib
import io
import unittest

from tests.support import make_stream, stream_bytes


class StringCodecTests(unittest.TestCase):
    def test_ascii_roundtrip(self):
        stream = make_stream()
        stream.writeString("Brawl Stars")
        self.assertEqual(stream_bytes(stream), b"\x00\x00\x00\x0bBrawl Stars")
        self.assertEqual(make_stream(stream_bytes(stream)).readString(), "Brawl Stars")

    def test_utf8_roundtrip(self):
        for value in ("é", "😀", "Привет", "aé😀z"):
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeString(value)
                self.assertEqual(stream_bytes(stream)[:4], len(value.encode("utf-8")).to_bytes(4, "big"))
                self.assertEqual(make_stream(stream_bytes(stream)).readString(), value)

    def test_none_is_encoded_as_null(self):
        stream = make_stream()
        stream.writeString(None)
        self.assertEqual(stream_bytes(stream), b"\xff\xff\xff\xff")
        self.assertEqual(make_stream(stream_bytes(stream)).readString(), "")

    def test_empty_string_is_encoded_as_zero_length(self):
        stream = make_stream()
        stream.writeString("")
        self.assertEqual(stream_bytes(stream), b"\x00\x00\x00\x00")
        self.assertEqual(make_stream(stream_bytes(stream)).readString(), "")

    def test_long_string_is_rejected_with_limit_warning(self):
        payload = b"\x00\x00\x00\x05hello"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = make_stream(payload).readString(max=4)
        self.assertEqual(result, "")
        self.assertIn("Too long String", output.getvalue())

    def test_other_negative_length_returns_empty_string(self):
        payload = b"\xff\xff\xff\xfe"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = make_stream(payload).readString()
        self.assertEqual(result, "")
        self.assertIn("Negative String length", output.getvalue())

    def test_strings_can_be_followed_by_other_fields(self):
        stream = make_stream()
        stream.writeString("name")
        stream.writeInt(0xCAFEBABE)
        decoded = make_stream(stream_bytes(stream))
        self.assertEqual(decoded.readString(), "name")
        self.assertEqual(decoded.readInt(), 0xCAFEBABE)

    def test_utf8_byte_length_is_used_in_length_prefix(self):
        value = "é" * 100
        stream = make_stream()
        stream.writeString(value)
        payload = stream_bytes(stream)
        self.assertEqual(int.from_bytes(payload[:4], "big"), 200)
        self.assertEqual(make_stream(payload).readString(), value)

    def test_string_length_above_write_limit_is_stored_as_null(self):
        value = "a" * 900001
        stream = make_stream()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            stream.writeString(value)
        self.assertEqual(stream_bytes(stream), b"\xff\xff\xff\xff")
        self.assertIn("invalid string length", output.getvalue())


if __name__ == "__main__":
    unittest.main()
