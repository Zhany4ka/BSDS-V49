import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import REPO_ROOT, make_stream, stream_bytes  # noqa: F401
from tests.test_client_messages import FakeConnection, PlainCrypto
from tests.test_loginmessage import build_login_payload

import Configuration
from Classes.Messaging import Messaging
from Classes.Packets.Client.Authentification.LoginMessage import LoginMessage
from Classes.Packets.Client.Home.ChangeAvatarNameMessage import ChangeAvatarNameMessage
from Classes.Packets.Client.Home.GetPlayerProfileMessage import GetPlayerProfileMessage
from Classes.Packets.Client.Home.GoHomeFromOfflinePractiseMessage import GoHomeFromOfflinePractiseMessage


def decode_quietly(message):
    with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
        return message.decode()


class LoginFlowTests(unittest.TestCase):
    def test_login_sends_login_ok_home_data_and_alliance(self):
        connection = FakeConnection()
        message = LoginMessage(build_login_payload())
        fields = decode_quietly(message)
        fields["Socket"] = connection.client
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(
            [Messaging.readHeader(frame) for frame in connection.client.sent],
            [[20104, len(connection.client.sent[0]) - 7],
             [24101, len(connection.client.sent[1]) - 7],
             [24399, len(connection.client.sent[2]) - 7]],
        )
        self.assertEqual(
            [Messaging.readHeader(frame)[0] for frame in connection.client.sent],
            [20104, 24101, 24399],
        )

    def test_login_sets_client_version_on_player(self):
        connection = FakeConnection()
        message = LoginMessage(build_login_payload())
        fields = decode_quietly(message)
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(connection.player.ClientVersion, "47.1.227")


class AvatarNameFlowTests(unittest.TestCase):
    def build_payload(self, name="Brawler"):
        message = ChangeAvatarNameMessage(b"")
        message.encode({"Name": name, "NameSetByUser": True})
        return message, message.messagePayload

    def test_encode_decode_roundtrip(self):
        message, payload = self.build_payload("Tester")
        decoded = decode_quietly(ChangeAvatarNameMessage(payload))
        self.assertEqual(decoded["Name"], "Tester")
        self.assertIs(decoded["NameSetByUser"], True)

    def test_execute_sends_available_server_command(self):
        message, payload = self.build_payload()
        connection = FakeConnection()
        fields = decode_quietly(ChangeAvatarNameMessage(payload))
        fields["Socket"] = connection.client
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        frame = connection.client.sent[0]
        self.assertEqual(Messaging.readHeader(frame), [24111, len(frame) - 7])
        self.assertEqual(frame[7:9], b"\x89\x03")  # VInt(201) command id
        self.assertIn(b"Brawler", frame)


class OfflinePracticeFlowTests(unittest.TestCase):
    def test_decode_consumes_flag_and_execute_returns_home_data(self):
        message = GoHomeFromOfflinePractiseMessage(b"\x01")
        fields = decode_quietly(message)
        self.assertEqual(fields, {})
        connection = FakeConnection()
        fields["Socket"] = connection.client
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        frame = connection.client.sent[-1]
        messageType, length = Messaging.readHeader(frame)
        self.assertEqual(messageType, 24101)
        self.assertEqual(length, len(frame) - 7)
        self.assertGreater(length, 100)


class PlayerProfileFlowTests(unittest.TestCase):
    def build_payload(self):
        stream = make_stream()
        stream.writeInt(0)
        stream.writeInt(123)
        stream.writeBoolean(False)
        stream.writeVInt(0)
        return stream_bytes(stream)

    def test_execute_sends_profile_message(self):
        message = GetPlayerProfileMessage(self.build_payload())
        fields = decode_quietly(message)
        connection = FakeConnection()
        fields["Socket"] = connection.client
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        frame = connection.client.sent[0]
        messageType, length = Messaging.readHeader(frame)
        self.assertEqual(messageType, 24113)
        self.assertEqual(length, len(frame) - 7)
        self.assertGreater(length, 20)


if __name__ == "__main__":
    unittest.main()
