import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Logic.LogicLaserMessageFactory import LogicLaserMessageFactory
from Classes.Packets.PiranhaMessage import PiranhaMessage
from Classes.Packets.Server.Authentification.LoginFailedMessage import LoginFailedMessage
from Classes.Packets.Server.Authentification.LoginOkMessage import LoginOkMessage
from Classes.Packets.Server.Authentification.ServerHelloMessage import ServerHelloMessage
from Classes.Packets.Server.Battle.BattleEndMessage import BattleEndMessage
from Classes.Packets.Server.Home.AllianceDataMessage import AllianceDataMessage
from Classes.Packets.Server.Home.AvailableServerCommandMessage import AvailableServerCommandMessage
from Classes.Packets.Server.Home.ListBrawlTvChannelsMessage import ListBrawlTvChannelsMessage
from Classes.Packets.Server.Home.LobbyInfoMessage import LobbyInfoMessage
from Classes.Packets.Server.Home.MyAllianceMessage import MyAllianceMessage
from Classes.Packets.Server.Home.OwnHomeDataMessage import OwnHomeDataMessage
from Classes.Packets.Server.Home.PlayerProfileMessage import PlayerProfileMessage
from Classes.Packets.Server.Socket.KeepAliveServerMessage import KeepAliveServerMessage
from Classes.Packets.Server.Authentification.OutOfSyncMessage import OutOfSyncMessage
from Classes.Instances.Classes.Player import Player


def make_player():
    player = Player()
    player.getDataTemplate(1, 2, "token")
    return player


def fields_for(message_type):
    if message_type == 20103:
        return {"ErrorID": 1, "FingerprintData": "", "ContentURL": "", "Message": ""}
    if message_type == 23456:
        return {
            "Rank": 1,
            "HeroesCount": 1,
            "Heroes": [{
                "IsPlayer": True, "Team": 0,
                "Brawler": {"ID": [16, 0], "SkinID": [29, 0]},
                "PlayerName": "Tester",
            }],
        }
    if message_type == 24104:
        return {"ServerChecksum": 1, "ClientChecksum": 2, "Tick": 3}
    if message_type == 24111:
        return {"Command": {"ID": 201}, "Name": "Tester"}
    if message_type == 24113:
        return {"PlayerHighID": 0, "PlayerLowID": 1}
    return {}


PLAYER_ENCODING_MESSAGES = {20104, 23456, 23457, 24101, 24113, 24301, 24399}

EXPECTED_TYPES = {
    ServerHelloMessage: 20100,
    LoginFailedMessage: 20103,
    LoginOkMessage: 20104,
    KeepAliveServerMessage: 20108,
    BattleEndMessage: 23456,
    LobbyInfoMessage: 23457,
    OutOfSyncMessage: 24104,
    OwnHomeDataMessage: 24101,
    AvailableServerCommandMessage: 24111,
    PlayerProfileMessage: 24113,
    AllianceDataMessage: 24301,
    MyAllianceMessage: 24399,
    ListBrawlTvChannelsMessage: 24700,
}


class ServerMessageEncodingTests(unittest.TestCase):
    def test_all_implemented_server_messages_encode_without_output(self):
        player = make_player()
        for message_type, entry in sorted(LogicLaserMessageFactory.messagesList.items()):
            if isinstance(entry, str) or not issubclass(entry, PiranhaMessage):
                continue
            if message_type < 20000:
                continue
            with self.subTest(message_type=message_type, name=entry.__name__):
                message = entry(b"")
                self.assertTrue(message.isServerToClient())
                self.assertEqual(message.getMessageType(), message_type)
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    if message_type in PLAYER_ENCODING_MESSAGES:
                        message.encode(fields_for(message_type), player)
                    else:
                        message.encode(fields_for(message_type))
                self.assertEqual(output.getvalue(), "")

    def test_every_server_message_has_a_nonempty_payload(self):
        player = make_player()
        for message_type in EXPECTED_TYPES.values():
            with self.subTest(message_type=message_type):
                entry = LogicLaserMessageFactory.messagesList[message_type]
                message = entry(b"")
                if message_type in PLAYER_ENCODING_MESSAGES:
                    message.encode(fields_for(message_type), player)
                else:
                    message.encode(fields_for(message_type))
                if message_type == 20108:
                    # KeepAliveServerMessage intentionally has no payload.
                    self.assertEqual(len(message.messagePayload), 0)
                else:
                    self.assertGreater(len(message.messagePayload), 0)

    def test_expected_message_type_constants(self):
        for entry, expected in EXPECTED_TYPES.items():
            with self.subTest(entry=entry.__name__):
                self.assertEqual(entry(b"").getMessageType(), expected)
                self.assertEqual(entry(b"").getMessageVersion(), entry(b"").messageVersion)

    def test_available_server_command_rejects_unimplemented_command(self):
        message = AvailableServerCommandMessage(b"")
        with self.assertRaises(ValueError):
            message.encode({"Command": {"ID": 202}})

    def test_encoded_length_matches_offset(self):
        player = make_player()
        for entry in EXPECTED_TYPES:
            with self.subTest(entry=entry.__name__):
                message = entry(b"")
                message_type = message.getMessageType()
                if message_type in PLAYER_ENCODING_MESSAGES:
                    message.encode(fields_for(message_type), player)
                else:
                    message.encode(fields_for(message_type))
                self.assertEqual(message.getOffset(), len(message.messagePayload))


if __name__ == "__main__":
    unittest.main()
