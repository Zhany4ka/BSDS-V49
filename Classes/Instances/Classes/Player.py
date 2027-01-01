import json
import secrets
import string
from copy import deepcopy

from Classes.Instances.PlayerDefaults import (
    OWNED_BRAWLERS,
    OWNED_PINS,
    OWNED_THUMBNAILS,
    SELECTED_BRAWLERS,
)


class Player:
    """Per-connection player profile with its own mutable state.

    Defaults used to live on the class itself, so every connection shared the
    same ``ID``, ``OwnedBrawlers`` and ``SelectedBrawlers`` objects.  They are
    now copied in ``__init__`` and generated account credentials use the
    ``secrets`` module.
    """

    def __init__(self):
        self.ClientVersion = "0.0.0"
        self.ID = [0, 1]
        self.Token = ""
        self.Name = "Brawler"
        self.Registered = False
        self.Thumbnail = 0
        self.Namecolor = 0
        self.Region = "CA"
        self.ContentCreator = "BSDS"
        self.Coins = 999999
        self.Gems = 999999
        self.StarPoints = 999999
        self.Trophies = 999999
        self.HighestTrophies = 999999
        self.TrophyRoadTier = 105
        self.Experience = 999999
        self.Level = 500
        self.Tokens = 200
        self.TokensDoubler = 1000
        self.SelectedSkins = {}
        self.SelectedBrawlers = list(SELECTED_BRAWLERS)
        self.RandomizerSelectedSkins = []
        self.OwnedPins = list(OWNED_PINS)
        self.OwnedThumbnails = list(OWNED_THUMBNAILS)
        self.OwnedBrawlers = deepcopy(OWNED_BRAWLERS)

    @staticmethod
    def _generateAccountCredentials():
        """Return a non-zero account id and a random 40-character token."""
        high = 1 + secrets.randbelow(9)
        low = 10_000_000 + secrets.randbelow(90_000_000)
        token = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(40))
        return high, low, token

    def getDataTemplate(self, highid, lowid, token):
        if highid == 0 or lowid == 0:
            highid, lowid, token = self._generateAccountCredentials()
        self.ID = [highid, lowid]
        self.Token = token

        DBData = {
            'ID': self.ID,
            'Token': self.Token,
            'Name': self.Name,
            'Registered': self.Registered,
            'Thumbnail': self.Thumbnail,
            'Namecolor': self.Namecolor,
            'Region': self.Region,
            'ContentCreator': self.ContentCreator,
            'Coins': self.Coins,
            'Gems': self.Gems,
            'StarPoints': self.StarPoints,
            'Trophies': self.Trophies,
            'HighestTrophies': self.HighestTrophies,
            'TrophyRoadTier': self.TrophyRoadTier,
            'Experience': self.Experience,
            'Level': self.Level,
            'Tokens': self.Tokens,
            'TokensDoubler': self.TokensDoubler,
            'SelectedBrawlers': self.SelectedBrawlers,
            'OwnedPins': self.OwnedPins,
            'OwnedThumbnails': self.OwnedThumbnails,
            'OwnedBrawlers': self.OwnedBrawlers
        }
        return DBData

    def toJSON(self):
        return json.loads(json.dumps(self, default=lambda o: o.__dict__,
            sort_keys=True, indent=4))
