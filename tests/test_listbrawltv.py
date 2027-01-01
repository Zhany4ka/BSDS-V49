import contextlib
import io
import unittest

from tests.support import make_stream, stream_bytes

from Classes.Logic.LogicLaserMessageFactory import LogicLaserMessageFactory
from Classes.Packets.Server.Home.ListBrawlTvChannelsMessage import ListBrawlTvChannelsMessage


EXPECTED_DEFAULT_PAYLOAD = b"\x01\x01\x00\x00\x00\x04hacc\x00\x00\x00\x05hacc2"


class ListBrawlTvChannelsMessageTests(unittest.TestCase):
    def test_default_payload_matches_legacy_wire_format(self):
        message = ListBrawlTvChannelsMessage(b"")
        message.encode()
        self.assertEqual(stream_bytes(message), EXPECTED_DEFAULT_PAYLOAD)

    def test_encode_accepts_player_argument_like_other_server_messages(self):
        message = ListBrawlTvChannelsMessage(b"")
        message.encode({}, player=object())
        self.assertEqual(stream_bytes(message), EXPECTED_DEFAULT_PAYLOAD)

    def test_decode_roundtrip(self):
        message = ListBrawlTvChannelsMessage(EXPECTED_DEFAULT_PAYLOAD)
        fields = message.decode()
        self.assertEqual(fields["Channels"], [
            {"Unk1": 1, "Name": "hacc", "SecondaryName": "hacc2"},
        ])

    def test_encode_custom_channels(self):
        message = ListBrawlTvChannelsMessage(b"")
        message.encode({"Channels": [
            {"Unk1": 7, "Name": "alpha", "SecondaryName": "beta"},
            {"Unk1": 1, "Name": "second", "SecondaryName": "last"},
        ]})
        decoded = ListBrawlTvChannelsMessage(stream_bytes(message)).decode()
        self.assertEqual(decoded["Channels"], [
            {"Unk1": 7, "Name": "alpha", "SecondaryName": "beta"},
            {"Unk1": 1, "Name": "second", "SecondaryName": "last"},
        ])

    def test_registered_in_factory(self):
        self.assertIs(
            LogicLaserMessageFactory.messagesList[24700],
            ListBrawlTvChannelsMessage,
        )
        with contextlib.redirect_stdout(io.StringIO()):
            message = LogicLaserMessageFactory.createMessageByType(24700, b"")
        self.assertIsInstance(message, ListBrawlTvChannelsMessage)
        self.assertEqual(message.getMessageType(), 24700)
        self.assertTrue(message.isServerToClient())

    def test_empty_channel_list(self):
        message = ListBrawlTvChannelsMessage(b"")
        message.encode({"Channels": []})
        self.assertEqual(stream_bytes(message), b"\x00")
        self.assertEqual(
            ListBrawlTvChannelsMessage(b"\x00").decode()["Channels"], [])


if __name__ == "__main__":
    unittest.main()
