import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import make_stream, stream_bytes

import Configuration
from Classes.Packets.Server.Authentification.LoginOkMessage import LoginOkMessage


def encoded_prefix():
    player = SimpleNamespace(ID=[0, 1], Token="pass-token")
    message = LoginOkMessage(b"")
    message.encode({}, player)
    payload = stream_bytes(message)
    # The final byte holds UnbotifyEnabled and the first three optional flags;
    # everything before it is stable for these tests.
    return payload[:-1]


class LoginOkDecodeTests(unittest.TestCase):
    def decode(self, payload):
        message = LoginOkMessage(payload)
        with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
            return message.decode()

    def test_encoded_message_roundtrips_through_decode(self):
        player = SimpleNamespace(ID=[0, 1], Token="pass-token")
        message = LoginOkMessage(b"")
        message.encode({}, player)
        fields = self.decode(stream_bytes(message))
        self.assertEqual(fields["AccountID"], [0, 1])
        self.assertEqual(fields["PassToken"], "pass-token")
        self.assertEqual(fields["ServerMajorVersion"], 47)
        self.assertEqual(fields["UpdateURL"], "https://play.google.com/store/apps/details?id=com.supercell.brawlstars")
        for flag in ("Unknown1", "Unknown3", "Unknown5", "Unknown7"):
            self.assertIs(fields[flag], False)

    def test_unknown3_flag_is_independent_of_unknown1(self):
        tail = make_stream()
        tail.writeByte(0x04)  # Unknown3 set, Unknown1/Unknown5 clear
        tail.writeString("four")
        tail.writeByte(0x02)  # Unknown7 set in the next boolean group
        tail.writeString("eight")
        fields = self.decode(encoded_prefix() + stream_bytes(tail))
        self.assertIs(fields["Unknown1"], False)
        self.assertIs(fields["Unknown3"], True)
        self.assertEqual(fields["Unknown4"], "four")
        self.assertIs(fields["Unknown5"], False)
        self.assertIs(fields["Unknown7"], True)
        self.assertEqual(fields["Unknown8"], "eight")

    def test_unknown5_flag_is_independent_of_unknown1(self):
        tail = make_stream()
        tail.writeByte(0x04)  # Unknown3 set -> consumes a string, resets packing
        tail.writeString("four")
        tail.writeByte(0x01)  # Unknown5 set, Unknown7 clear
        tail.writeString("six")
        tail.writeByte(0x00)  # Unknown7 clear
        fields = self.decode(encoded_prefix() + stream_bytes(tail))
        self.assertIs(fields["Unknown1"], False)
        self.assertIs(fields["Unknown3"], True)
        self.assertEqual(fields["Unknown4"], "four")
        self.assertIs(fields["Unknown5"], True)
        self.assertEqual(fields["Unknown6"], "six")
        self.assertIs(fields["Unknown7"], False)


if __name__ == "__main__":
    unittest.main()
