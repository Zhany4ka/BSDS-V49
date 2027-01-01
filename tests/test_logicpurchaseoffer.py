import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import make_stream, stream_bytes

import Configuration
from Classes.Commands.Client.LogicPurchaseOfferCommand import LogicPurchaseOfferCommand
from Classes.Messaging import Messaging
from Classes.Packets.Client.Home.EndClientTurnMessage import EndClientTurnMessage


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


def build_turn(unused1=0):
    stream = make_stream()
    stream.writeBoolean(False)
    stream.writeVInt(0)
    stream.writeVInt(0)
    stream.writeVInt(1)
    stream.writeVInt(519)
    stream.writeVInt(0)      # TickWhenGiven
    stream.writeVInt(0)      # ExecuteTick
    stream.writeVLong(0, 0)  # ExecutorAccountID
    stream.writeVInt(unused1)
    stream.writeDataReference(8, 16)
    return stream_bytes(stream)


def decode_turn(payload):
    message = EndClientTurnMessage(payload)
    with mock.patch.dict(Configuration.settings, {"PrintEnabled": False}):
        return message, message.decode()


class PurchaseOfferTests(unittest.TestCase):
    def test_decode_fields(self):
        _, fields = decode_turn(build_turn())
        command = fields["Commands"][0]
        self.assertEqual(command["Fields"]["Unk1"], 0)
        self.assertEqual(command["Fields"]["Unk2"], [8, 16])
        self.assertEqual(command["Instance"].getCommandType(), 519)

    def test_decoded_command_name_is_logged_at_debug(self):
        with self.assertLogs("bsds.turn", level="DEBUG") as captured:
            decode_turn(build_turn())
        self.assertIn("LogicPurchaseOfferCommand", "\n".join(captured.output))

    def test_execute_sends_out_of_sync_for_zero_unknown(self):
        connection = FakeConnection()
        command = LogicPurchaseOfferCommand(b"")
        fields = {"Unk1": 0, "Unk2": [8, 16]}
        with contextlib.redirect_stdout(io.StringIO()):
            command.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        frame = connection.client.sent[0]
        self.assertEqual(Messaging.readHeader(frame), [24104, 3])
        self.assertEqual(frame[7:], b"\x00\x00\x00")

    def test_execute_accepts_crypto_context_through_end_client_turn(self):
        connection = FakeConnection()
        message, fields = decode_turn(build_turn())
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        self.assertEqual(Messaging.readHeader(connection.client.sent[0])[0], 24104)

    def test_unknown_command_does_not_stop_later_commands(self):
        # Placeholder command 202 is not executable; the following 519 command
        # must still run.
        stream = make_stream()
        stream.writeBoolean(False)
        stream.writeVInt(0)
        stream.writeVInt(0)
        stream.writeVInt(2)
        stream.writeVInt(202)          # placeholder command, no payload fields
        stream.writeVInt(519)          # executable command
        stream.writeVInt(0)
        stream.writeVInt(0)
        stream.writeVLong(0, 0)
        stream.writeVInt(0)
        stream.writeDataReference(8, 16)
        connection = FakeConnection()
        message, fields = decode_turn(stream_bytes(stream))
        self.assertEqual([command["ID"] for command in fields["Commands"]], [202, 519])
        with contextlib.redirect_stdout(io.StringIO()):
            message.execute(connection, fields, PlainCrypto())
        self.assertEqual(len(connection.client.sent), 1)
        self.assertEqual(Messaging.readHeader(connection.client.sent[0])[0], 24104)

    def test_non_zero_unknown_does_not_send(self):
        connection = FakeConnection()
        command = LogicPurchaseOfferCommand(b"")
        with contextlib.redirect_stdout(io.StringIO()):
            command.execute(connection, {"Unk1": 1, "Unk2": None}, PlainCrypto())
        self.assertEqual(connection.client.sent, [])


if __name__ == "__main__":
    unittest.main()
