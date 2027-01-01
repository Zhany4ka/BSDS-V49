import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

import Configuration
from Classes.Packets.PiranhaMessage import PiranhaMessage


class DummyMessage(PiranhaMessage):
    def __init__(self, data=b"", messageType=20104, version=0):
        super().__init__(data)
        self._messageType = messageType
        self.messageVersion = version

    def getMessageType(self):
        return self._messageType

    def getMessageVersion(self):
        return self.messageVersion

    def encode(self, fields):
        self.writeInt(fields.get("Value", 0))


class PiranhaMessageTests(unittest.TestCase):
    def test_fields_start_empty(self):
        self.assertEqual(DummyMessage().fields, {})

    def test_direction_boundaries(self):
        cases = (
            (0, False), (10000, False), (19999, False),
            (20000, True), (29999, True),
            (30000, False), (30001, False),
            (40000, True), (40001, False),
            (23457, True), (10101, False),
        )
        for messageType, expected in cases:
            with self.subTest(messageType=messageType):
                self.assertIs(
                    DummyMessage(messageType=messageType).isServerToClient(),
                    expected,
                )

    def test_length_after_encoding(self):
        message = DummyMessage()
        message.encode({"Value": 0x01020304})
        self.assertEqual(message.getLength(), 4)
        self.assertEqual(len(message.messagePayload), 4)

    def test_length_of_received_payload_does_not_shrink_while_reading(self):
        message = DummyMessage(b"\x01\x02\x03")
        message.readByte()
        self.assertEqual(message.getLength(), 3)

    def test_get_length_handles_destroyed_message(self):
        message = DummyMessage()
        message.destroy()
        self.assertEqual(message.getLength(), 0)

    def test_base_encode_is_abstract(self):
        with self.assertRaises(NotImplementedError):
            PiranhaMessage(b"").encode({})

    def test_decode_respects_print_setting(self):
        message = DummyMessage()
        original = Configuration.settings["PrintEnabled"]
        try:
            Configuration.settings["PrintEnabled"] = False
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                message.decode({"A": 1})
            self.assertEqual(output.getvalue(), "")

            Configuration.settings["PrintEnabled"] = True
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                message.decode({"A": 1})
            self.assertIn("A: 1", output.getvalue())
        finally:
            Configuration.settings["PrintEnabled"] = original


if __name__ == "__main__":
    unittest.main()
