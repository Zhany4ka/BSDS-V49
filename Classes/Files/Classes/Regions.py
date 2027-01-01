from Classes.Files.CsvTable import iter_rows


class Regions:
    @staticmethod
    def getRegionByID(regionID, assets_dir=None):
        for index, row in iter_rows("regions.csv", assets_dir):
            if index == regionID:
                return row[0]
        return 0

    @staticmethod
    def getIDByRegion(regionName, assets_dir=None):
        for index, row in iter_rows("regions.csv", assets_dir):
            if row[0] == regionName:
                return index
        return 0
