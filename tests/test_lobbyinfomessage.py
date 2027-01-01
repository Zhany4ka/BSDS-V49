import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import stream_bytes

import Configuration
from Classes.Packets.Server.Home.LobbyInfoMessage import LobbyInfoMessage


class LobbyInfoMessageTests(unittest.TestCase):
    def test_encode_decode_roundtrip(self):
        player = SimpleNamespace(ClientVersion="47.1.227")
        encoded = LobbyInfoMessage(b"")
        encoded.encode({}, player)
        decoded = LobbyInfoMessage(stream_bytes(encoded))
        with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
            fields = decoded.decode()
        self.assertIsInstance(fields, dict)
        self.assertIn("PlayerCount", fields)
        self.assertEqual(fields["Text"], "Project BSDS \nVersion: 47.1.227")
        self.assertEqual(fields["Unk1"], 0)
        self.assertTrue(decoded.isAtEnd())

    def test_message_metadata(self):
        message = LobbyInfoMessage(b"")
        self.assertEqual(message.getMessageType(), 23457)
        self.assertEqual(message.getMessageVersion(), 0)
        self.assertTrue(message.isServerToClient())


if __name__ == "__main__":
    unittest.main()
