from Classes.Files.CsvTable import iter_rows


class Skins:
    @staticmethod
    def _formatted(index, row):
        return [index] + [value for value in row if value != '']

    @staticmethod
    def getSkinsID(assets_dir=None):
        return [
            index for index, row in iter_rows("skins.csv", assets_dir)
            if len(row) > 2 and row[2].lower() != "true"
        ]

    @staticmethod
    def getBrawlerBySkin(skinID, assets_dir=None):
        confName = None
        for index, row in iter_rows("skins.csv", assets_dir):
            if index == skinID and len(row) > 1:
                confName = row[1]
                break
        if confName is None:
            return None
        brawlerName = None
        for confIndex, confRow in iter_rows("skin_confs.csv", assets_dir):
            if len(confRow) > 1 and confRow[0] == confName:
                brawlerName = confRow[1]
                break
        if brawlerName is None:
            return None
        for brawlerID, brawlerRow in iter_rows("characters.csv", assets_dir):
            if brawlerRow[0] == brawlerName:
                return brawlerID
        return None

    @staticmethod
    def getSkinInfoByID(id, assets_dir=None):
        for index, row in iter_rows("skins.csv", assets_dir):
            if index == id:
                return Skins._formatted(index, row)
        return None

    @staticmethod
    def getSkinInfoByName(name, assets_dir=None):
        for index, row in iter_rows("skins.csv", assets_dir):
            if row[0] == name:
                return Skins._formatted(index, row)
        return None

    @staticmethod
    def getSkinsInfo(assets_dir=None):
        return [
            Skins._formatted(index, row)
            for index, row in iter_rows("skins.csv", assets_dir)
        ]

    @staticmethod
    def getSkinsForBrawler(name, assets_dir=None):
        prefix = (name + "_").lower()
        result = []
        for index, row in iter_rows("skins.csv", assets_dir):
            if (len(row) > 21 and row[2].lower() != "true"
                    and row[21].lower().startswith(prefix)):
                result.append(Skins._formatted(index, row))
        return result

    @staticmethod
    def getBrawlerSkins(brawlerID, assets_dir=None):
        brawlerName = None
        for index, row in iter_rows("characters.csv", assets_dir):
            if index == brawlerID:
                brawlerName = row[0]
                break
        if brawlerName is None:
            return []
        confNames = [
            confRow[0]
            for _, confRow in iter_rows("skin_confs.csv", assets_dir)
            if len(confRow) > 1 and confRow[1] == brawlerName
        ]
        id = []
        for index, row in iter_rows("skins.csv", assets_dir):
            if len(row) > 1 and row[1] in confNames:
                id.append(index)
        return id
