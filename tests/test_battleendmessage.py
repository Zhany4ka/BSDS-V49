import contextlib
import io
import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Packets.Server.Battle.BattleEndMessage import BattleEndMessage


class FakePlayer:
    ID = [0, 1]


def hero(player=True):
    return {
        "IsPlayer": player,
        "Team": 0 if player else 1,
        "Brawler": {"ID": [16, 0], "SkinID": [29, 0]},
        "PlayerName": "Tester",
    }


class BattleEndMessageTests(unittest.TestCase):
    def test_encode_has_no_unconditional_payload_dump(self):
        message = BattleEndMessage(b"")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            message.encode({"Rank": 1, "HeroesCount": 1, "Heroes": [hero()]}, FakePlayer())
        self.assertEqual(output.getvalue(), "")
        self.assertGreater(message.getLength(), 0)

    def test_encode_with_multiple_heroes(self):
        message = BattleEndMessage(b"")
        fields = {"Rank": 2, "HeroesCount": 2, "Heroes": [hero(True), hero(False)]}
        with contextlib.redirect_stdout(io.StringIO()):
            message.encode(fields, FakePlayer())
        self.assertGreater(message.getLength(), 40)
        self.assertEqual(message.getOffset(), message.getLength())

    def test_metadata(self):
        message = BattleEndMessage(b"")
        self.assertEqual(message.getMessageType(), 23456)
        self.assertEqual(message.getMessageVersion(), 0)
        self.assertTrue(message.isServerToClient())


if __name__ == "__main__":
    unittest.main()
