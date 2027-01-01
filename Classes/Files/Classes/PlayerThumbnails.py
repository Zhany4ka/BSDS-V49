from Classes.Files.CsvTable import iter_rows


class PlayerThumbnails:
    @staticmethod
    def getThumbnailsID(assets_dir=None):
        ThumbnailsID = []
        for index, row in iter_rows("player_thumbnails.csv", assets_dir):
            if len(row) > 8 and row[8].lower() == 'true':
                ThumbnailsID.append(index)
        return ThumbnailsID
