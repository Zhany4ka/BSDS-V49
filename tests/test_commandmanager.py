import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Commands.LogicCommand import LogicCommand
from Classes.Commands.Server.LogicChangeAvatarNameCommand import LogicChangeAvatarNameCommand
from Classes.Logic.LogicCommandManager import LogicCommandManager


def create_quietly(commandType, payload=b""):
    with contextlib.redirect_stdout(io.StringIO()):
        return LogicCommandManager.createCommand(commandType, payload)


class CommandRegistryTests(unittest.TestCase):
    def test_registry_has_expected_shape(self):
        registry = LogicCommandManager.commandsList
        self.assertGreaterEqual(len(registry), 60)
        for commandType, entry in registry.items():
            with self.subTest(commandType=commandType):
                self.assertIsInstance(commandType, int)
                if isinstance(entry, str):
                    self.assertTrue(entry)
                else:
                    self.assertTrue(isinstance(entry, type) and issubclass(entry, LogicCommand))

    def test_implemented_commands_report_matching_types(self):
        for commandType, entry in LogicCommandManager.commandsList.items():
            if isinstance(entry, str):
                self.assertIsNone(create_quietly(commandType))
                continue
            with self.subTest(commandType=commandType, name=entry.__name__):
                command = create_quietly(commandType)
                self.assertIsInstance(command, entry)
                self.assertEqual(command.getCommandType(), commandType)

    def test_command_names(self):
        self.assertEqual(LogicCommandManager.getCommandsName(201), "LogicChangeAvatarNameCommand")
        self.assertEqual(LogicCommandManager.getCommandsName(519), "LogicPurchaseOfferCommand")
        self.assertEqual(LogicCommandManager.getCommandsName(202), "LogicDiamondsAddedCommand")
        self.assertEqual(LogicCommandManager.getCommandsName(9999), "9999")

    def test_command_exists(self):
        self.assertTrue(LogicCommandManager.commandExist(201))
        self.assertTrue(LogicCommandManager.commandExist(519))
        self.assertFalse(LogicCommandManager.commandExist(0))
        self.assertFalse(LogicCommandManager.commandExist(9999))

    def test_create_unknown_command_is_skipped(self):
        with self.assertLogs("bsds.commands", level="DEBUG") as captured:
            command = LogicCommandManager.createCommand(9999)
        self.assertIsNone(command)
        self.assertIn("9999 skipped", "\n".join(captured.output))

    def test_create_placeholder_command_returns_none(self):
        with self.assertLogs("bsds.commands", level="DEBUG") as captured:
            command = LogicCommandManager.createCommand(202)
        self.assertIsNone(command)
        self.assertIn("LogicDiamondsAddedCommand created", "\n".join(captured.output))

    def test_create_passes_payload(self):
        payload = b"\x01\x02\x03"
        command = create_quietly(201, payload)
        self.assertIsInstance(command, LogicChangeAvatarNameCommand)
        self.assertEqual(bytes(command.messagePayload), payload)

    def test_direction_classification(self):
        cases = (
            (0, False), (199, False), (200, True), (201, True), (499, True),
            (500, False), (519, False), (9999, False),
        )
        for commandType, expected in cases:
            with self.subTest(commandType=commandType):
                self.assertIs(LogicCommandManager.isServerToClient(commandType), expected)


if __name__ == "__main__":
    unittest.main()
