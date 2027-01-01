import unittest

from tests.support import make_stream


class ReadBytesWithoutLengthTests(unittest.TestCase):
    def test_reads_length_prefixed_payload(self):
        payload = b"\x00\x00\x00\x05hello"
        stream = make_stream(payload)
        self.assertEqual(stream.readBytesWithoutLength(), b"hello")
        self.assertEqual(stream.getOffset(), 9)

    def test_roundtrip_with_writeBytes(self):
        stream = make_stream()
        data = bytes(range(24))
        stream.writeBytes(data, len(data))
        decoded = make_stream(bytes(stream.messagePayload))
        self.assertEqual(decoded.readBytesWithoutLength(), data)

    def test_empty_array(self):
        stream = make_stream(b"\x00\x00\x00\x00")
        self.assertEqual(stream.readBytesWithoutLength(), b"")

    def test_null_array_marker(self):
        stream = make_stream(b"\xff\xff\xff\xff")
        self.assertEqual(stream.readBytesWithoutLength(), b"")
        self.assertEqual(stream.getOffset(), 4)

    def test_followed_by_another_field(self):
        stream = make_stream(b"\x00\x00\x00\x02ab\x00\x00\x00\x07")
        self.assertEqual(stream.readBytesWithoutLength(), b"ab")
        self.assertEqual(stream.readInt(), 7)

    def test_writeBytes_defaults_length_to_buffer_size(self):
        stream = make_stream()
        stream.writeBytes(b"hello")
        self.assertEqual(bytes(stream.messagePayload), b"\x00\x00\x00\x05hello")
        self.assertEqual(stream.getOffset(), 9)

    def test_writeBytes_empty_buffer(self):
        stream = make_stream()
        stream.writeBytes(b"", 0)
        self.assertEqual(bytes(stream.messagePayload), b"\x00\x00\x00\x00")
        self.assertEqual(stream.getOffset(), 4)

    def test_writeBytes_none_writes_null_marker(self):
        stream = make_stream()
        stream.writeBytes(None, 0)
        self.assertEqual(bytes(stream.messagePayload), b"\xff\xff\xff\xff")
        self.assertEqual(stream.getOffset(), 4)

    def test_writeBytes_accepts_bytearray_and_memoryview(self):
        for value in (bytearray(b"abc"), memoryview(b"abc")):
            with self.subTest(type=type(value).__name__):
                stream = make_stream()
                stream.writeBytes(value)
                self.assertEqual(
                    make_stream(bytes(stream.messagePayload)).readBytesWithoutLength(),
                    b"abc",
                )

    def test_writeBytes_rejects_mismatched_length(self):
        stream = make_stream()
        with self.assertRaises(ValueError):
            stream.writeBytes(b"abc", 5)
        self.assertEqual(bytes(stream.messagePayload), b"")
        self.assertEqual(stream.getOffset(), 0)
        self.assertEqual(stream.getCheckSum(), 0)

    def test_writeBytes_rejects_invalid_length(self):
        for length in (-1, 0x80000000):
            with self.subTest(length=length):
                with self.assertRaises(ValueError):
                    make_stream().writeBytes(b"abc", length)

    def test_writeBytes_rejects_non_buffer_value(self):
        with self.assertRaises(TypeError):
            make_stream().writeBytes("text", 4)

    def test_server_hello_message_payload_can_be_decoded(self):
        from Classes.Packets.Server.Authentification.ServerHelloMessage import ServerHelloMessage

        message = ServerHelloMessage(b"")
        message.encode({})
        decoded = ServerHelloMessage(bytes(message.messagePayload)).decode()
        self.assertEqual(len(decoded["Random"]), 24)


if __name__ == "__main__":
    unittest.main()
