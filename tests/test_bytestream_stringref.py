import unittest

from tests.support import make_stream


class StringReferenceTests(unittest.TestCase):
    def test_reads_full_referenced_string(self):
        stream = make_stream()
        stream.writeStringReference("hello")
        stream = make_stream(bytes(stream.messagePayload))
        self.assertEqual(stream.readStringReference(100), "hello")
        self.assertEqual(stream.getOffset(), 9)

    def test_default_limit_allows_long_references(self):
        value = "x" * 5000
        stream = make_stream()
        stream.writeStringReference(value)
        decoded = make_stream(bytes(stream.messagePayload)).readStringReference()
        self.assertEqual(decoded, value)

    def test_reads_utf8_reference(self):
        stream = make_stream()
        stream.writeStringReference("héllo 😀")
        decoded = make_stream(bytes(stream.messagePayload)).readStringReference(100)
        self.assertEqual(decoded, "héllo 😀")

    def test_empty_reference(self):
        payload = b"\x00\x00\x00\x00"
        self.assertEqual(make_stream(payload).readStringReference(10), "")

    def test_reference_followed_by_another_field(self):
        stream = make_stream()
        stream.writeStringReference("name")
        stream.writeInt(0x11223344)
        decoded = make_stream(bytes(stream.messagePayload))
        self.assertEqual(decoded.readStringReference(100), "name")
        self.assertEqual(decoded.readInt(), 0x11223344)

    def test_does_not_accept_reference_over_limit(self):
        payload = b"\x00\x00\x00\x05abcde"
        self.assertEqual(make_stream(payload).readStringReference(4), "")

    def test_negative_length_returns_empty(self):
        self.assertEqual(make_stream(b"\xff\xff\xff\xff").readStringReference(10), "")

    def test_none_reference_is_encoded_as_null(self):
        stream = make_stream()
        stream.writeStringReference(None)
        self.assertEqual(bytes(stream.messagePayload), b"\xff\xff\xff\xff")
        self.assertEqual(make_stream(bytes(stream.messagePayload)).readStringReference(10), "")

    def test_reference_roundtrip(self):
        for value in ("Brawl", "é", "a😀b"):
            with self.subTest(value=value):
                stream = make_stream()
                stream.writeStringReference(value)
                self.assertEqual(
                    make_stream(bytes(stream.messagePayload)).readStringReference(10),
                    value,
                )


if __name__ == "__main__":
    unittest.main()
