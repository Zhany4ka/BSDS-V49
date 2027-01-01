from Classes.Files.CsvTable import iter_rows


class Cards:
    @staticmethod
    def _findCharacterName(brawlerID, assets_dir):
        for index, row in iter_rows("characters.csv", assets_dir):
            if index == brawlerID:
                return row[0]
        return None

    @staticmethod
    def getStarpowersID(assets_dir=None):
        CardSkillsID = []
        for index, row in iter_rows("cards.csv", assets_dir):
            if len(row) > 7 and row[7].lower() == '4' and row[4].lower() != "true":
                CardSkillsID.append(index)
        return CardSkillsID

    @staticmethod
    def getBrawlerStarpowers(brawlerID, assets_dir=None):
        name = Cards._findCharacterName(brawlerID, assets_dir)
        if name is None:
            return []
        id = []
        for index, row in iter_rows("cards.csv", assets_dir):
            if (len(row) > 7 and row[7].lower() == '4'
                    and row[3] == name and row[4].lower() != "true"):
                id.append(index)
        return id

    @staticmethod
    def getBrawlerUnlockID(brawlerID, assets_dir=None):
        name = Cards._findCharacterName(brawlerID, assets_dir)
        if name is None:
            return 0
        id = 0
        for index, row in iter_rows("cards.csv", assets_dir):
            if (len(row) > 7 and row[7].lower() == '0'
                    and row[3] == name and row[4].lower() != "true"):
                id = index
        return id

    @staticmethod
    def getBrawlersUnlockID(assets_dir=None):
        CardUnlockID = []
        for index, row in iter_rows("cards.csv", assets_dir):
            if len(row) > 7 and row[7].lower() == '0' and row[4].lower() != "true":
                CardUnlockID.append(index)
        return CardUnlockID
