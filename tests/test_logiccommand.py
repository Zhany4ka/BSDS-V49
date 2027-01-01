import contextlib
import io
import unittest

from tests.support import REPO_ROOT, make_stream, stream_bytes  # noqa: F401

import Configuration
from Classes.Commands.LogicCommand import LogicCommand
from Classes.Commands.LogicServerCommand import LogicServerCommand
from Classes.Commands.Server.LogicChangeAvatarNameCommand import LogicChangeAvatarNameCommand


class LogicCommandHeaderTests(unittest.TestCase):
    def test_encode_writes_zero_header(self):
        command = LogicCommand(b"")
        command.encode({})
        self.assertEqual(stream_bytes(command), b"\x00\x00\x00\x00")

    def test_decode_reads_header_fields(self):
        payload = make_stream()
        payload.writeVInt(5)
        payload.writeVInt(-6)
        payload.writeVLong(7, 8)
        fields = LogicCommand.decode(make_stream(stream_bytes(payload)), {}, auto_decode=False)
        self.assertEqual(fields, {
            "TickWhenGiven": 5,
            "ExecuteTick": -6,
            "ExecutorAccountID": [7, 8],
        })

    def test_decode_returns_the_same_fields_dictionary(self):
        target = {"Existing": 1}
        result = LogicCommand.decode(make_stream(b"\x00\x00\x00\x00"), target, auto_decode=False)
        self.assertIs(result, target)
        self.assertEqual(target["Existing"], 1)

    def test_auto_decode_prints_only_when_enabled(self):
        original = Configuration.settings["PrintEnabled"]
        try:
            Configuration.settings["PrintEnabled"] = True
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                LogicCommand.decode(make_stream(b"\x00\x00\x00\x00"), {})
            self.assertIn("TickWhenGiven: 0", output.getvalue())

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                LogicCommand.decode(make_stream(b"\x00\x00\x00\x00"), {}, auto_decode=False)
            self.assertEqual(output.getvalue(), "")

            Configuration.settings["PrintEnabled"] = False
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                LogicCommand.decode(make_stream(b"\x00\x00\x00\x00"), {})
            self.assertEqual(output.getvalue(), "")
        finally:
            Configuration.settings["PrintEnabled"] = original


class ServerCommandTests(unittest.TestCase):
    def test_server_command_header_roundtrip(self):
        stream = make_stream()
        LogicServerCommand.addCommand(stream, {})
        fields = LogicServerCommand.decode(make_stream(stream_bytes(stream)), {})
        self.assertEqual(fields["ID"], 0)
        self.assertEqual(fields["TickWhenGiven"], 0)
        self.assertEqual(fields["ExecuteTick"], 0)
        self.assertEqual(fields["ExecutorAccountID"], [0, 0])
        self.assertEqual(stream_bytes(stream), b"\x00\x00\x00\x00\x00")

    def test_change_avatar_name_command_encode_layout(self):
        command = LogicChangeAvatarNameCommand(b"")
        payload = command.encode({"Name": "Brawler"})
        self.assertEqual(payload[:4], b"\x00\x00\x00\x07")
        self.assertIn(b"Brawler", bytes(payload))
        self.assertEqual(command.getCommandType(), 201)
        decoded = command.decode(make_stream(bytes(payload)))
        self.assertEqual(decoded["Name"], "Brawler")
        self.assertEqual(decoded["Unk1"], 0)
        self.assertEqual(decoded["ID"], 0)

    def test_change_avatar_name_roundtrip_with_writes_after_construction(self):
        command = LogicChangeAvatarNameCommand(b"")
        command.writeString("hello")
        command.writeVInt(0)
        LogicServerCommand.addCommand(command, {})
        decoded = command.decode(make_stream(stream_bytes(command)))
        self.assertEqual(decoded["Name"], "hello")
        self.assertEqual(decoded["TickWhenGiven"], 0)


if __name__ == "__main__":
    unittest.main()
