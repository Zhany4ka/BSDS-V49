import copy
import json
import re
import unittest
from unittest import mock

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Instances.Classes.Player import Player


class PlayerInstanceIsolationTests(unittest.TestCase):
    def test_instances_have_independent_ids(self):
        first = Player()
        second = Player()
        first.ID[1] = 999
        self.assertEqual(second.ID, [0, 1])

    def test_instances_have_independent_selected_brawlers(self):
        first = Player()
        second = Player()
        first.SelectedBrawlers.append(7)
        self.assertEqual(second.SelectedBrawlers, [56, 54, 48])

    def test_instances_have_independent_owned_pins(self):
        first = Player()
        second = Player()
        first.OwnedPins.append(9999)
        self.assertNotIn(9999, second.OwnedPins)

    def test_instances_have_independent_owned_thumbnails(self):
        first = Player()
        second = Player()
        first.OwnedThumbnails.append(1)
        self.assertNotIn(1, second.OwnedThumbnails)

    def test_instances_have_independent_selected_skins(self):
        first = Player()
        second = Player()
        first.SelectedSkins[1] = 2
        self.assertEqual(second.SelectedSkins, {})

    def test_instances_have_independent_nested_brawler_state(self):
        first = Player()
        second = Player()
        original = second.OwnedBrawlers[0]["Trophies"]
        first.OwnedBrawlers[0]["Trophies"] = 1
        first.OwnedBrawlers[0]["Skins"].append(9999)
        self.assertEqual(second.OwnedBrawlers[0]["Trophies"], original)
        self.assertNotIn(9999, second.OwnedBrawlers[0]["Skins"])
        self.assertEqual(second.OwnedBrawlers[1]["Skins"][0], 2)

    def test_tokens_are_independent(self):
        first = Player()
        second = Player()
        first.Token = "one"
        self.assertEqual(second.Token, "")

    def test_default_values(self):
        player = Player()
        self.assertEqual(player.ClientVersion, "0.0.0")
        self.assertEqual(player.Name, "Brawler")
        self.assertEqual(player.Region, "CA")
        self.assertEqual(player.ContentCreator, "BSDS")
        self.assertIs(player.Registered, False)
        self.assertEqual(player.Coins, 999999)
        self.assertEqual(player.Gems, 999999)
        self.assertEqual(player.StarPoints, 999999)
        self.assertEqual(player.Trophies, 999999)
        self.assertEqual(player.TrophyRoadTier, 105)
        self.assertEqual(player.Level, 500)
        self.assertEqual(player.Tokens, 200)
        self.assertEqual(player.TokensDoubler, 1000)

    def test_owned_pins_default(self):
        self.assertEqual(Player().OwnedPins, list(range(688)))
        self.assertEqual(len(Player().OwnedPins), 688)

    def test_mutating_instance_does_not_change_shared_defaults(self):
        from Classes.Instances import PlayerDefaults

        snapshot = copy.deepcopy(PlayerDefaults.OWNED_BRAWLERS)
        player = Player()
        player.OwnedBrawlers[0]["Skins"].append(123456)
        player.OwnedBrawlers[0]["Trophies"] = 1
        self.assertEqual(PlayerDefaults.OWNED_BRAWLERS, snapshot)


class AccountCredentialTests(unittest.TestCase):
    def test_generated_credentials_are_well_formed(self):
        tokens = set()
        lows = set()
        for _ in range(200):
            high, low, token = Player._generateAccountCredentials()
            self.assertGreaterEqual(high, 1)
            self.assertLessEqual(high, 9)
            self.assertGreaterEqual(low, 10_000_000)
            self.assertLessEqual(low, 99_999_999)
            self.assertEqual(len(token), 40)
            self.assertRegex(token, r"^[A-Za-z0-9]{40}$")
            tokens.add(token)
            lows.add(low)
        self.assertEqual(len(tokens), 200)
        self.assertGreater(len(lows), 190)

    def test_generated_credentials_use_secrets_module(self):
        import Classes.Instances.Classes.Player as player_module

        with mock.patch.object(player_module.secrets, "randbelow", side_effect=[0, 0]) as randbelow, \
                mock.patch.object(player_module.secrets, "choice", return_value="A") as choice:
            high, low, token = Player._generateAccountCredentials()
        self.assertEqual(high, 1)
        self.assertEqual(low, 10_000_000)
        self.assertEqual(token, "A" * 40)
        self.assertEqual(randbelow.call_args_list[0], mock.call(9))
        self.assertEqual(randbelow.call_args_list[1], mock.call(90_000_000))
        self.assertEqual(choice.call_count, 40)

    def test_no_random_module_dependency_in_player(self):
        import Classes.Instances.Classes.Player as player_module

        self.assertFalse(hasattr(player_module, "random"))


class DataTemplateTests(unittest.TestCase):
    def test_existing_identity_is_preserved(self):
        player = Player()
        DBData = player.getDataTemplate(5, 12345678, "token")
        self.assertEqual(player.ID, [5, 12345678])
        self.assertEqual(player.Token, "token")
        self.assertEqual(DBData["ID"], [5, 12345678])
        self.assertEqual(DBData["Token"], "token")

    def test_new_identity_is_generated_when_high_is_zero(self):
        player = Player()
        with mock.patch.object(Player, "_generateAccountCredentials", return_value=(3, 22222222, "new-token")):
            DBData = player.getDataTemplate(0, 123, "old-token")
        self.assertEqual(player.ID, [3, 22222222])
        self.assertEqual(player.Token, "new-token")
        self.assertEqual(DBData["ID"], [3, 22222222])

    def test_new_identity_is_generated_when_low_is_zero(self):
        player = Player()
        with mock.patch.object(Player, "_generateAccountCredentials", return_value=(4, 33333333, "new-token")):
            player.getDataTemplate(9, 0, "old-token")
        self.assertEqual(player.ID, [4, 33333333])

    def test_template_contains_expected_fields(self):
        player = Player()
        DBData = player.getDataTemplate(1, 2, "token")
        expected = {
            "ID", "Token", "Name", "Registered", "Thumbnail", "Namecolor",
            "Region", "ContentCreator", "Coins", "Gems", "StarPoints",
            "Trophies", "HighestTrophies", "TrophyRoadTier", "Experience",
            "Level", "Tokens", "TokensDoubler", "SelectedBrawlers",
            "OwnedPins", "OwnedThumbnails", "OwnedBrawlers",
        }
        self.assertEqual(set(DBData), expected)
        for key in ("SelectedBrawlers", "OwnedPins", "OwnedThumbnails", "OwnedBrawlers"):
            self.assertIs(DBData[key], getattr(player, key))

    def test_to_json_contains_profile_fields(self):
        player = Player()
        player.getDataTemplate(1, 2, "token")
        data = player.toJSON()
        self.assertIsInstance(data, dict)
        self.assertEqual(data["ID"], [1, 2])
        self.assertEqual(data["Token"], "token")
        self.assertEqual(data["Name"], "Brawler")
        self.assertEqual(data["Coins"], 999999)
        self.assertIn("OwnedBrawlers", data)
        self.assertIn("0", data["OwnedBrawlers"])
        # Result must be JSON-native data, not the player object itself.
        json.dumps(data)
        self.assertNotIn(player, data.values())


if __name__ == "__main__":
    unittest.main()
