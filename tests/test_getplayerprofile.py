import unittest
from unittest import mock

from tests.support import make_stream, stream_bytes

import Configuration
from Classes.Packets.Client.Home.GetPlayerProfileMessage import GetPlayerProfileMessage


def decode(payload):
    message = GetPlayerProfileMessage(payload)
    with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
        return message.decode()


class GetPlayerProfileDecodeTests(unittest.TestCase):
    def test_battle_info_section_with_entries(self):
        stream = make_stream()
        stream.writeInt(0)
        stream.writeInt(123)
        stream.writeBoolean(True)
        stream.writeVInt(1)          # unk1
        stream.writeLong(0, 456)     # AnotherID
        stream.writeVInt(2)          # unk2
        stream.writeVInt(1)          # number of stat entries
        stream.writeDataReference(8, 16)
        stream.writeVInt(3)
        stream.writeVInt(4)
        stream.writeVInt(5)
        stream.writeVInt(6)          # unk6
        stream.writeString("Alpha")
        stream.writeVInt(7)
        stream.writeVInt(28000001)
        stream.writeVInt(43000001)
        stream.writeVInt(10)
        stream.writeVInt(11)         # unk11

        fields = decode(stream_bytes(stream))
        self.assertEqual(fields["PlayerHighID"], 0)
        self.assertEqual(fields["PlayerLowID"], 123)
        self.assertIs(fields["BattleInfoBoolean"], True)
        self.assertEqual(fields["unk1"], 1)
        self.assertEqual(fields["AnotherID"], [0, 456])
        self.assertEqual(fields["unk2"], 2)
        self.assertEqual(fields["CsvID"], [8, 16])
        self.assertEqual(fields["unk3"], 3)
        self.assertEqual(fields["unk4"], 4)
        self.assertEqual(fields["unk5"], 5)
        self.assertEqual(fields["unk6"], 6)
        self.assertEqual(fields["PlayerName"], "Alpha")
        self.assertEqual(fields["unk7"], 7)
        self.assertEqual(fields["Thumbnail"], 28000001)
        self.assertEqual(fields["NameColor"], 43000001)
        self.assertEqual(fields["unk10"], 10)
        self.assertEqual(fields["unk11"], 11)

    def test_battle_info_section_with_zero_entries(self):
        stream = make_stream()
        stream.writeInt(1)
        stream.writeInt(2)
        stream.writeBoolean(True)
        stream.writeVInt(3)
        stream.writeLong(0, 4)
        stream.writeVInt(5)
        stream.writeVInt(0)
        stream.writeVInt(6)
        stream.writeString("Beta")
        stream.writeVInt(7)
        stream.writeVInt(8)
        stream.writeVInt(9)
        stream.writeVInt(10)
        stream.writeVInt(11)

        fields = decode(stream_bytes(stream))
        self.assertEqual(fields["PlayerName"], "Beta")
        self.assertEqual(fields["unk11"], 11)
        self.assertNotIn("CsvID", fields)

    def test_without_battle_info(self):
        stream = make_stream()
        stream.writeInt(0)
        stream.writeInt(77)
        stream.writeBoolean(False)
        stream.writeVInt(9)
        fields = decode(stream_bytes(stream))
        self.assertEqual(fields["PlayerLowID"], 77)
        self.assertIs(fields["BattleInfoBoolean"], False)
        self.assertEqual(fields["unk11"], 9)
        self.assertNotIn("PlayerName", fields)

    def test_decode_consumes_entire_payload(self):
        stream = make_stream()
        stream.writeInt(0)
        stream.writeInt(1)
        stream.writeBoolean(False)
        stream.writeVInt(2)
        message = GetPlayerProfileMessage(stream_bytes(stream))
        with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
            message.decode()
        self.assertTrue(message.isAtEnd())


if __name__ == "__main__":
    unittest.main()
