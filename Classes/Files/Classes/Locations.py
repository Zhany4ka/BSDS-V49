from Classes.Files.CsvTable import iter_rows


class Locations:
    @staticmethod
    def getAllMaps(assets_dir=None):
        Maps = []
        for index, row in iter_rows("locations.csv", assets_dir):
            if len(row) > 1 and row[1].lower() != 'true':
                Maps.append(index)
        return Maps
