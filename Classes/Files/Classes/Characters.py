from Classes.Files.CsvTable import iter_rows


class Characters:
    @staticmethod
    def getBrawlersID(assets_dir=None):
        BrawlersID = []
        for index, row in iter_rows("characters.csv", assets_dir):
            if (len(row) > 24 and row[24] == 'Hero'
                    and row[2].lower() != 'true' and row[0] != "MechaDudeBig"):
                BrawlersID.append(index)
        return BrawlersID
