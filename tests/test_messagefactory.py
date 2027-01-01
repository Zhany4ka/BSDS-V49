import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Logic.LogicLaserMessageFactory import LogicLaserMessageFactory
from Classes.Packets.PiranhaMessage import PiranhaMessage


def create_quietly(messageType, payload=b""):
    with contextlib.redirect_stdout(io.StringIO()):
        return LogicLaserMessageFactory.createMessageByType(messageType, payload)


class MessageRegistryTests(unittest.TestCase):
    def test_registry_has_expected_shape(self):
        registry = LogicLaserMessageFactory.messagesList
        self.assertGreater(len(registry), 300)
        for messageType, entry in registry.items():
            with self.subTest(messageType=messageType):
                self.assertIsInstance(messageType, int)
                self.assertGreaterEqual(messageType, 0)
                self.assertLessEqual(messageType, 0xFFFF)
                if isinstance(entry, str):
                    self.assertTrue(entry)
                else:
                    self.assertTrue(isinstance(entry, type) and issubclass(entry, PiranhaMessage))

    def test_implemented_messages_match_their_registry_ids(self):
        for messageType, entry in LogicLaserMessageFactory.messagesList.items():
            if isinstance(entry, str):
                self.assertIsNone(create_quietly(messageType))
                continue
            with self.subTest(messageType=messageType, name=entry.__name__):
                message = create_quietly(messageType)
                self.assertIsInstance(message, entry)
                self.assertEqual(message.getMessageType(), messageType)
                expected_server_to_client = 20000 <= messageType < 30000 or messageType == 40000
                self.assertIs(message.isServerToClient(), expected_server_to_client)

    def test_message_names(self):
        self.assertEqual(LogicLaserMessageFactory.getMessageName(10100), "ClientHelloMessage")
        self.assertEqual(LogicLaserMessageFactory.getMessageName(23457), "LobbyInfoMessage")
        self.assertEqual(LogicLaserMessageFactory.getMessageName(999999), "999999")
        self.assertEqual(LogicLaserMessageFactory.getMessageName("text"), "text")

    def test_message_exist(self):
        self.assertTrue(LogicLaserMessageFactory.messageExist(10100))
        self.assertTrue(LogicLaserMessageFactory.messageExist(40000))
        self.assertFalse(LogicLaserMessageFactory.messageExist(999999))

    def test_unknown_message_is_skipped(self):
        with self.assertLogs("bsds.factory", level="DEBUG") as captured:
            message = LogicLaserMessageFactory.createMessageByType(999999, b"")
        self.assertIsNone(message)
        self.assertIn("999999 skipped", "\n".join(captured.output))

    def test_string_placeholder_is_skipped(self):
        with self.assertLogs("bsds.factory", level="DEBUG") as captured:
            message = LogicLaserMessageFactory.createMessageByType(10055, b"")
        self.assertIsNone(message)
        self.assertIn("AskPlayerJWTokenMessage skipped", "\n".join(captured.output))

    def test_created_message_is_logged_at_debug(self):
        with self.assertLogs("bsds.factory", level="DEBUG") as captured:
            message = LogicLaserMessageFactory.createMessageByType(10100, b"")
        self.assertIsNotNone(message)
        self.assertIn("ClientHelloMessage created", "\n".join(captured.output))

    def test_create_passes_payload_to_message(self):
        payload = b"\x00\x00\x00\x01"
        message = create_quietly(10100, payload)
        self.assertEqual(bytes(message.messagePayload), payload)
        self.assertEqual(message.getOffset(), 0)

    def test_known_client_and_server_messages_are_implemented(self):
        for messageType in (10100, 10101, 10212, 14102, 20100, 20103, 20104, 24101, 23457, 24700):
            with self.subTest(messageType=messageType):
                self.assertIsNotNone(create_quietly(messageType))


if __name__ == "__main__":
    unittest.main()
