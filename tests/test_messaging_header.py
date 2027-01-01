import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Messaging import Messaging


class FakeMessage:
    def __init__(self, messageType, messageVersion=0):
        self.messageType = messageType
        self.messageVersion = messageVersion
        self.messageBuffer = b""

    def getMessageType(self):
        return self.messageType

    def getMessageVersion(self):
        return self.messageVersion


class HeaderTests(unittest.TestCase):
    def test_header_layout(self):
        message = FakeMessage(0x5BA1, 0x0001)
        header = Messaging.writeHeader(message, 0x010203)
        self.assertEqual(header, b"\x5b\xa1\x01\x02\x03\x00\x01")
        self.assertEqual(message.messageBuffer, header)

    def test_roundtrip_type_and_length(self):
        message = FakeMessage(23457, 0)
        Messaging.writeHeader(message, 0x123456)
        self.assertEqual(Messaging.readHeader(message.messageBuffer), [23457, 0x123456])

    def test_types_above_signed_16_bit_limit(self):
        message = FakeMessage(40000)
        header = Messaging.writeHeader(message, 0)
        self.assertEqual(header[:2], b"\x9c\x40")
        self.assertEqual(Messaging.readHeader(header), [40000, 0])

    def test_high_bit_values_are_unsigned(self):
        message = FakeMessage(0xFFFF, 0xFFFF)
        header = Messaging.writeHeader(message, 0xFFFFFF)
        self.assertEqual(header, b"\xff\xff\xff\xff\xff\xff\xff")
        self.assertEqual(Messaging.readHeader(header), [0xFFFF, 0xFFFFFF])

    def test_zero_header(self):
        message = FakeMessage(0)
        header = Messaging.writeHeader(message, 0)
        self.assertEqual(header, b"\x00" * 7)
        self.assertEqual(Messaging.readHeader(header), [0, 0])

    def test_out_of_range_type_is_rejected(self):
        for value in (-1, 0x10000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Messaging.writeHeader(FakeMessage(value), 0)

    def test_out_of_range_length_is_rejected(self):
        for value in (-1, 0x1000000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Messaging.writeHeader(FakeMessage(1), value)

    def test_out_of_range_version_is_rejected(self):
        for value in (-1, 0x10000):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    Messaging.writeHeader(FakeMessage(1, value), 0)

    def test_short_header_is_rejected(self):
        for length in range(7):
            with self.subTest(length=length):
                with self.assertRaises(ValueError):
                    Messaging.readHeader(b"\x00" * length)

    def test_read_header_ignores_trailing_payload(self):
        header = b"\x00\x01\x00\x00\x02\x00\x00payload"
        self.assertEqual(Messaging.readHeader(header), [1, 2])

    def test_header_constants(self):
        self.assertEqual(Messaging.HEADER_SIZE, 7)
        self.assertEqual(Messaging.MAX_PAYLOAD_LENGTH, 0xFFFFFF)


class PlainCrypto:
    def encryptServer(self, messageType, payload):
        return bytes(payload)


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(bytes(data))


class SendMessageTests(unittest.TestCase):
    def test_send_message_frames_payload(self):
        socket = RecordingSocket()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            Messaging.sendMessage(20100, {"Socket": socket}, PlainCrypto())
        self.assertEqual(len(socket.sent), 1)
        frame = socket.sent[0]
        self.assertEqual(frame[:2], (20100).to_bytes(2, "big"))
        self.assertEqual(frame[2:5], (len(frame) - 7).to_bytes(3, "big"))
        self.assertEqual(frame[5:7], b"\x00\x00")
        self.assertEqual(len(frame) - 7, 28)  # writeBytes(24 random bytes)

    def test_unimplemented_message_type_raises_clear_error(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                Messaging.sendMessage(10055, {"Socket": RecordingSocket()}, PlainCrypto())

    def test_successful_send_returns_true(self):
        socket = RecordingSocket()
        with contextlib.redirect_stdout(io.StringIO()):
            result = Messaging.sendMessage(20100, {"Socket": socket}, PlainCrypto())
        self.assertIs(result, True)
        self.assertEqual(len(socket.sent), 1)

    def test_send_failure_is_logged_and_returns_false(self):
        class BrokenSocket:
            def send(self, data):
                raise OSError("peer closed")

        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertLogs("bsds.messaging", level="ERROR") as captured:
            result = Messaging.sendMessage(20100, {"Socket": BrokenSocket()}, PlainCrypto())
        self.assertIs(result, False)
        self.assertIn("failed to send message type 20100", "\n".join(captured.output))

    def test_missing_socket_is_logged_and_returns_false(self):
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertLogs("bsds.messaging", level="ERROR"):
            result = Messaging.sendMessage(20100, {}, PlainCrypto())
        self.assertIs(result, False)

    def test_encryption_failure_is_logged_and_returns_false(self):
        class FailingCrypto:
            def encryptServer(self, messageType, payload):
                raise ValueError("handshake is not complete")

        socket = RecordingSocket()
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertLogs("bsds.messaging", level="ERROR") as captured:
            result = Messaging.sendMessage(20100, {"Socket": socket}, FailingCrypto())
        self.assertIs(result, False)
        self.assertEqual(socket.sent, [])
        self.assertIn("failed to send message type 20100", "\n".join(captured.output))
        self.assertIn("handshake is not complete", "\n".join(captured.output))

    def test_encoding_failure_is_logged_and_returns_false(self):
        socket = RecordingSocket()
        with contextlib.redirect_stdout(io.StringIO()), \
                self.assertLogs("bsds.messaging", level="ERROR") as captured:
            result = Messaging.sendMessage(24113, {"Socket": socket}, PlainCrypto(), player=object())
        self.assertIs(result, False)
        self.assertEqual(socket.sent, [])
        self.assertIn("failed to send message type 24113", "\n".join(captured.output))


if __name__ == "__main__":
    unittest.main()
