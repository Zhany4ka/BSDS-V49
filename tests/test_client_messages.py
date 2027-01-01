import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import make_stream, stream_bytes

import Configuration
from Classes.Messaging import Messaging
from Classes.Packets.Client.Authentification.ClientHelloMessage import ClientHelloMessage
from Classes.Packets.Client.Battle.AskForBattleEndMessage import AskForBattleEndMessage
from Classes.Packets.Client.Home.AskForAllianceDataMessage import AskForAllianceDataMessage
from Classes.Packets.Client.Home.EndClientTurnMessage import EndClientTurnMessage
from Classes.Packets.Client.Home.GoHomeMessage import GoHomeMessage
from Classes.Packets.Client.Socket.KeepAliveMessage import KeepAliveMessage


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


def decode_message(message):
    with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
        fields = message.decode()
    return fields


class ClientHelloTests(unittest.TestCase):
    def build_payload(self):
        stream = make_stream()
        stream.writeInt(1)
        stream.writeInt(2)
        stream.writeInt(47)
        stream.writeInt(227)
        stream.writeInt(1)
        stream.writeString("content-hash")
        stream.writeInt(3)
        stream.writeInt(4)
        return stream_bytes(stream)

    def test_decode(self):
        message = ClientHelloMessage(self.build_payload())
        fields = decode_message(message)
        self.assertEqual(fields, {
            "Protocol": 1,
            "KeyVersion": 2,
            "MajorVersion": 47,
            "MinorVersion": 227,
            "Build": 1,
            "ContentHash": "content-hash",
            "DeviceType": 3,
            "AppStore": 4,
        })
        self.assertTrue(message.isAtEnd())

    def test_execute_sends_server_hello(self):
        connection = FakeConnection()
        message = ClientHelloMessage(self.build_payload())
        fields = decode_message(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        frame = connection.client.sent[0]
        messageType, payloadLength = Messaging.readHeader(frame)
        self.assertEqual(messageType, 20100)
        self.assertEqual(payloadLength, len(frame) - 7)
        self.assertEqual(payloadLength, 28)  # 4-byte length + 24 random bytes


class EndClientTurnTests(unittest.TestCase):
    def test_empty_command_list(self):
        stream = make_stream()
        stream.writeBoolean(False)
        stream.writeVInt(42)
        stream.writeVInt(43)
        stream.writeVInt(0)
        fields = decode_message(EndClientTurnMessage(stream_bytes(stream)))
        self.assertEqual(fields["Tick"], 42)
        self.assertEqual(fields["Checksum"], 43)
        self.assertEqual(fields["CommandsCount"], 0)
        self.assertEqual(fields["Commands"], [])

    def test_placeholder_command_only_reads_id(self):
        stream = make_stream()
        stream.writeBoolean(False)
        stream.writeVInt(0)
        stream.writeVInt(0)
        stream.writeVInt(1)
        stream.writeVInt(202)
        with contextlib.redirect_stdout(io.StringIO()):
            fields = decode_message(EndClientTurnMessage(stream_bytes(stream)))
        self.assertEqual(fields["Commands"], [{"ID": 202}])

    def test_purchase_offer_command_is_decoded(self):
        stream = make_stream()
        stream.writeBoolean(False)
        stream.writeVInt(42)
        stream.writeVInt(43)
        stream.writeVInt(1)
        stream.writeVInt(519)
        stream.writeVInt(1)       # TickWhenGiven
        stream.writeVInt(2)       # ExecuteTick
        stream.writeVLong(0, 5)   # ExecutorAccountID
        stream.writeVInt(7)       # Unk1
        stream.writeDataReference(8, 16)  # Unk2
        with contextlib.redirect_stdout(io.StringIO()):
            fields = decode_message(EndClientTurnMessage(stream_bytes(stream)))
        self.assertEqual(fields["CommandsCount"], 1)
        command = fields["Commands"][0]
        self.assertEqual(command["ID"], 519)
        self.assertEqual(command["Fields"]["TickWhenGiven"], 1)
        self.assertEqual(command["Fields"]["ExecuteTick"], 2)
        self.assertEqual(command["Fields"]["ExecutorAccountID"], [0, 5])
        self.assertEqual(command["Fields"]["Unk1"], 7)
        self.assertEqual(command["Fields"]["Unk2"], [8, 16])
        self.assertEqual(command["Instance"].getCommandType(), 519)

    def test_execute_with_empty_commands_is_noop(self):
        connection = FakeConnection()
        message = EndClientTurnMessage(b"")
        message.execute(connection, {"Commands": [], "Socket": connection.client}, PlainCrypto())
        self.assertEqual(connection.client.sent, [])


class AskForBattleEndTests(unittest.TestCase):
    def build_payload(self):
        stream = make_stream()
        stream.writeVInt(0)
        stream.writeVInt(1)
        stream.writeVInt(2)
        stream.writeDataReference(15, 122)
        stream.writeVInt(2)
        for index, (team, is_player, name) in enumerate(((0, True, "Alpha"), (1, False, "Beta"))):
            stream.writeDataReference(16, index)
            stream.writeDataReference(29, index)
            stream.writeVInt(team)
            stream.writeBoolean(is_player)
            stream.writeString(name)
        return stream_bytes(stream)

    def test_decode(self):
        fields = decode_message(AskForBattleEndMessage(self.build_payload()))
        self.assertEqual(fields["Unk1"], 0)
        self.assertEqual(fields["Result"], 1)
        self.assertEqual(fields["Rank"], 2)
        self.assertEqual(fields["MapID"], [15, 122])
        self.assertEqual(fields["HeroesCount"], 2)
        self.assertEqual(fields["Heroes"][0], {
            "Brawler": {"ID": [16, 0], "SkinID": [29, 0]},
            "Team": 0,
            "IsPlayer": True,
            "PlayerName": "Alpha",
        })
        self.assertEqual(fields["Heroes"][1]["PlayerName"], "Beta")

    def test_execute_sends_battle_end(self):
        connection = FakeConnection()
        message = AskForBattleEndMessage(self.build_payload())
        fields = decode_message(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        frame = connection.client.sent[-1]
        messageType, payloadLength = Messaging.readHeader(frame)
        self.assertEqual(messageType, 23456)
        self.assertEqual(payloadLength, len(frame) - 7)
        self.assertGreater(payloadLength, 20)


class AskForAllianceDataTests(unittest.TestCase):
    def test_decode_member_request(self):
        stream = make_stream()
        stream.writeVLong(0, 5)
        stream.writeBoolean(True)
        stream.writeVInt(1)
        stream.writeVInt(2)
        fields = decode_message(AskForAllianceDataMessage(stream_bytes(stream)))
        self.assertEqual(fields["id"], [0, 5])
        self.assertIs(fields["isInAlliance"], True)
        self.assertEqual(fields["anotherIDHigh"], 1)
        self.assertEqual(fields["anotherIDLow"], 2)

    def test_decode_non_member_request(self):
        stream = make_stream()
        stream.writeVLong(3, 4)
        stream.writeBoolean(False)
        fields = decode_message(AskForAllianceDataMessage(stream_bytes(stream)))
        self.assertEqual(fields["id"], [3, 4])
        self.assertIs(fields["isInAlliance"], False)
        self.assertNotIn("anotherIDHigh", fields)

    def test_execute_sends_alliance_data(self):
        connection = FakeConnection()
        stream = make_stream()
        stream.writeVLong(0, 5)
        stream.writeBoolean(False)
        message = AskForAllianceDataMessage(stream_bytes(stream))
        fields = decode_message(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        frame = connection.client.sent[-1]
        messageType, payloadLength = Messaging.readHeader(frame)
        self.assertEqual(messageType, 24301)
        self.assertEqual(payloadLength, len(frame) - 7)


class GoHomeAndKeepAliveTests(unittest.TestCase):
    def test_go_home_decodes_empty_fields(self):
        self.assertEqual(decode_message(GoHomeMessage(b"\x01")), {})

    def test_go_home_execute_sends_own_home_data(self):
        connection = FakeConnection()
        message = GoHomeMessage(b"\x01")
        fields = decode_message(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        frame = connection.client.sent[-1]
        messageType, payloadLength = Messaging.readHeader(frame)
        self.assertEqual(messageType, 24101)
        self.assertEqual(payloadLength, len(frame) - 7)
        self.assertGreater(payloadLength, 100)

    def test_keep_alive_decode(self):
        self.assertEqual(decode_message(KeepAliveMessage(b"")), {})

    def test_keep_alive_execute_sends_empty_server_keep_alive(self):
        connection = FakeConnection()
        message = KeepAliveMessage(b"")
        fields = decode_message(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        frame = connection.client.sent[-1]
        self.assertEqual(Messaging.readHeader(frame), [20108, 0])
        self.assertEqual(len(frame), 7)


if __name__ == "__main__":
    unittest.main()
