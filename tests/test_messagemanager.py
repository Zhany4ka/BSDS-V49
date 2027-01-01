import unittest
from types import SimpleNamespace
from unittest import mock

from tests.support import REPO_ROOT  # noqa: F401

from Classes.MessageManager import MessageManager


class FakeConnection:
    def __init__(self):
        self.client = object()
        self.player = object()


class FakeMessage:
    def __init__(self, server_to_client=False, decode_error=None, encode_error=None, execute_error=None):
        self.server_to_client = server_to_client
        self.decode_error = decode_error
        self.encode_error = encode_error
        self.execute_error = execute_error
        self.decode_calls = 0
        self.encode_calls = 0
        self.execute_calls = []
        self.fields = {}

    def isServerToClient(self):
        return self.server_to_client

    def decode(self):
        self.decode_calls += 1
        if self.decode_error is not None:
            raise self.decode_error
        return {"Decoded": True}

    def encode(self):
        self.encode_calls += 1
        if self.encode_error is not None:
            raise self.encode_error

    def execute(self, calling_instance, fields, cryptoInit):
        self.execute_calls.append((calling_instance, fields, cryptoInit))
        if self.execute_error is not None:
            raise self.execute_error


class MessageManagerTests(unittest.TestCase):
    def setUp(self):
        self.connection = FakeConnection()
        self.crypto = object()

    def call(self, message, messageType=14102):
        with mock.patch(
            "Classes.MessageManager.LogicLaserMessageFactory.createMessageByType",
            return_value=message,
        ) as create, mock.patch("Classes.MessageManager.Messaging.sendMessage") as send:
            MessageManager.receiveMessage(self.connection, messageType, b"payload", self.crypto)
        return create, send

    def test_client_message_is_decoded_and_executed(self):
        message = FakeMessage()
        create, send = self.call(message, 14102)
        create.assert_called_once_with(14102, b"payload")
        self.assertEqual(message.decode_calls, 1)
        self.assertEqual(message.encode_calls, 0)
        self.assertEqual(message.fields, {"Decoded": True})
        self.assertEqual(message.execute_calls, [(self.connection, {"Decoded": True}, self.crypto)])
        send.assert_called_once_with(
            23457, {"Socket": self.connection.client}, self.crypto, self.connection.player
        )

    def test_hello_message_does_not_trigger_lobby_broadcast(self):
        message = FakeMessage()
        _, send = self.call(message, 10100)
        self.assertEqual(message.decode_calls, 1)
        send.assert_not_called()

    def test_low_boundary_sends_lobby_info(self):
        for messageType in (10101, 14102):
            with self.subTest(messageType=messageType):
                _, send = self.call(FakeMessage(), messageType)
                send.assert_called_once()

    def test_server_direction_message_is_encoded(self):
        message = FakeMessage(server_to_client=True)
        _, send = self.call(message, 14102)
        self.assertEqual(message.encode_calls, 1)
        self.assertEqual(message.decode_calls, 0)
        self.assertEqual(message.execute_calls, [])
        send.assert_called_once()

    def test_unknown_message_still_updates_lobby_for_later_ids(self):
        _, send = self.call(None, 14102)
        send.assert_called_once_with(
            23457, {"Socket": self.connection.client}, self.crypto, self.connection.player
        )

    def test_decode_failure_is_logged_and_lobby_still_sent(self):
        message = FakeMessage(decode_error=ValueError("bad payload"))
        with self.assertLogs("bsds.messages", level="ERROR") as captured:
            _, send = self.call(message)
        self.assertIn("failed to handle message type 14102", "\n".join(captured.output))
        self.assertEqual(message.execute_calls, [])
        send.assert_called_once()

    def test_execute_failure_is_logged_and_lobby_still_sent(self):
        message = FakeMessage(execute_error=RuntimeError("boom"))
        with self.assertLogs("bsds.messages", level="ERROR") as captured:
            _, send = self.call(message)
        self.assertIn("failed to handle message type 14102", "\n".join(captured.output))
        self.assertEqual(len(message.execute_calls), 1)
        send.assert_called_once()

    def test_encode_failure_is_logged(self):
        message = FakeMessage(server_to_client=True, encode_error=RuntimeError("cannot encode"))
        with self.assertLogs("bsds.messages", level="ERROR") as captured:
            self.call(message)
        self.assertIn("cannot encode", "\n".join(captured.output))

    def test_callable_on_instance_and_class(self):
        message = FakeMessage()
        with mock.patch(
            "Classes.MessageManager.LogicLaserMessageFactory.createMessageByType",
            return_value=message,
        ), mock.patch("Classes.MessageManager.Messaging.sendMessage"):
            MessageManager().receiveMessage(self.connection, 10100, b"", self.crypto)
        self.assertEqual(message.decode_calls, 1)


if __name__ == "__main__":
    unittest.main()
