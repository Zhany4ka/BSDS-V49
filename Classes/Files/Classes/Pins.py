from Classes.Files.CsvTable import iter_rows


class Pins:
    @staticmethod
    def getPinsID(assets_dir=None):
        EmotesID = []
        for index, row in iter_rows("emotes.csv", assets_dir):
            if len(row) > 1 and row[1].lower() != 'true':
                EmotesID.append(index)
        return EmotesID
