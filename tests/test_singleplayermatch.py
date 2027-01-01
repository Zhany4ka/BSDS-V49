import contextlib
import io
import unittest
from types import SimpleNamespace

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Messaging import Messaging
from Classes.Packets.Client.Battle.SinglePlayerMatchRequestMessage import SinglePlayerMatchRequestMessage


class PlainCrypto:
    def encryptServer(self, messageType, payload):
        return bytes(payload)


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(bytes(data))


class FakeConnection:
    def __init__(self):
        self.client = RecordingSocket()
        self.player = SimpleNamespace(ID=[0, 1], Token="token", ClientVersion="0.0.0")


class SinglePlayerMatchRequestTests(unittest.TestCase):
    def test_decode_is_empty(self):
        self.assertEqual(SinglePlayerMatchRequestMessage(b"").decode(), {})

    def test_execute_supplies_battle_end_defaults(self):
        connection = FakeConnection()
        message = SinglePlayerMatchRequestMessage(b"")
        fields = message.decode()
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        frame = connection.client.sent[0]
        messageType, payloadLength = Messaging.readHeader(frame)
        self.assertEqual(messageType, 23456)
        self.assertEqual(payloadLength, len(frame) - 7)

    def test_execute_preserves_caller_fields(self):
        connection = FakeConnection()
        message = SinglePlayerMatchRequestMessage(b"")
        fields = {"Rank": 3}
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(fields["Rank"], 3)
        self.assertEqual(fields["HeroesCount"], 0)
        self.assertEqual(fields["Heroes"], [])

    def test_metadata(self):
        message = SinglePlayerMatchRequestMessage(b"")
        self.assertEqual(message.getMessageType(), 14118)
        self.assertFalse(message.isServerToClient())


if __name__ == "__main__":
    unittest.main()
