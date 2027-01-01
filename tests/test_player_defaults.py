import unittest

from tests.support import REPO_ROOT  # noqa: F401

from Classes.Instances import PlayerDefaults
from Classes.Instances.Classes.Player import Player


class PlayerDefaultsIntegrityTests(unittest.TestCase):
    def test_owned_pins_are_unique_sequential_ids(self):
        self.assertIsInstance(PlayerDefaults.OWNED_PINS, tuple)
        self.assertEqual(PlayerDefaults.OWNED_PINS, tuple(range(688)))
        self.assertEqual(len(set(PlayerDefaults.OWNED_PINS)), 688)

    def test_thumbnails_and_selected_brawlers(self):
        self.assertEqual(
            PlayerDefaults.OWNED_THUMBNAILS,
            (60, 61, 63, 64, 69, 70, 72, 73, 76, 77, 78, 79, 83, 84),
        )
        self.assertEqual(PlayerDefaults.SELECTED_BRAWLERS, (56, 54, 48))

    def test_brawler_table_has_expected_keys(self):
        keys = set(PlayerDefaults.OWNED_BRAWLERS)
        self.assertEqual(len(keys), 55)
        self.assertEqual(sorted(set(range(57)) - keys), [33, 55])
        self.assertTrue(all(isinstance(key, int) for key in keys))

    def test_brawler_entries_have_expected_fields(self):
        expected_fields = {
            "CardID", "Skins", "Trophies", "HighestTrophies",
            "PowerLevel", "PowerPoints", "State",
        }
        for key, entry in PlayerDefaults.OWNED_BRAWLERS.items():
            with self.subTest(brawler=key):
                self.assertEqual(set(entry), expected_fields)
                self.assertIsInstance(entry["CardID"], int)
                self.assertIsInstance(entry["Skins"], list)
                self.assertTrue(entry["Skins"])
                self.assertTrue(all(isinstance(skin, int) for skin in entry["Skins"]))
                self.assertEqual(entry["Trophies"], 1250)
                self.assertEqual(entry["HighestTrophies"], 1250)
                self.assertEqual(entry["PowerLevel"], 11)
                self.assertEqual(entry["PowerPoints"], 0)
                self.assertEqual(entry["State"], 2)

    def test_brawler_card_ids_are_unique(self):
        card_ids = [entry["CardID"] for entry in PlayerDefaults.OWNED_BRAWLERS.values()]
        self.assertEqual(len(card_ids), len(set(card_ids)))

    def test_purchase_offer_aliases_share_the_same_data(self):
        from Classes.Commands.Client import LogicPurchaseOfferCommand as module

        self.assertEqual(module.OwnedPinsLatest, list(PlayerDefaults.OWNED_PINS))
        self.assertEqual(module.OwnedThumbnailsLatest, list(PlayerDefaults.OWNED_THUMBNAILS))
        self.assertEqual(module.OwnedBrawlersLatest, PlayerDefaults.OWNED_BRAWLERS)
        self.assertIsNot(module.OwnedBrawlersLatest, PlayerDefaults.OWNED_BRAWLERS)

    def test_player_instance_defaults_match_shared_tables(self):
        player = Player()
        self.assertEqual(player.OwnedPins, list(PlayerDefaults.OWNED_PINS))
        self.assertEqual(player.OwnedThumbnails, list(PlayerDefaults.OWNED_THUMBNAILS))
        self.assertEqual(player.SelectedBrawlers, list(PlayerDefaults.SELECTED_BRAWLERS))
        self.assertEqual(player.OwnedBrawlers, PlayerDefaults.OWNED_BRAWLERS)
        self.assertIsNot(player.OwnedBrawlers, PlayerDefaults.OWNED_BRAWLERS)

    def test_no_mutable_defaults_remain_on_the_class(self):
        for attribute in ("ID", "Token", "SelectedSkins", "SelectedBrawlers",
                          "OwnedPins", "OwnedThumbnails", "OwnedBrawlers"):
            with self.subTest(attribute=attribute):
                self.assertFalse(hasattr(Player, attribute))


if __name__ == "__main__":
    unittest.main()
