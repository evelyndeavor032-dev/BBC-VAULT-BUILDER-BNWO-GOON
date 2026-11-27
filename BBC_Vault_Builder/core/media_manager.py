from pathlib import Path

from core.database import Database


AUDIO_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
    ".aac",
    ".ogg",
    ".opus",
    ".wma"
}

VIDEO_EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".wmv",
    ".webm",
    ".m4v",
    ".mpeg"
}

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tiff"
}

GIF_EXTENSIONS = {
    ".gif"
}


class MediaManager:

    def __init__(self):

        self.database = Database()

    def identify_media(self, file_path):

        extension = file_path.suffix.lower()

        if extension in AUDIO_EXTENSIONS:
            return "Audio"

        if extension in VIDEO_EXTENSIONS:
            return "Videos"

        if extension in IMAGE_EXTENSIONS:
            return "Images"

        if extension in GIF_EXTENSIONS:
            return "GIFs"

        return None

    def import_folder(self, folder):

        folder = Path(folder)

        imported = 0
        skipped = 0
        errors = 0

        for file_path in folder.rglob("*"):

            if not file_path.is_file():
                continue

            media_type = self.identify_media(file_path)

            if not media_type:
                continue

            try:

                data = {
                    "title": file_path.stem,

                    "file_path": str(file_path.resolve()),

                    "media_type": media_type,

                    "extension": file_path.suffix.lower(),

                    "file_size": file_path.stat().st_size
                }

                if self.database.add_media(data):
                    imported += 1

                else:
                    skipped += 1

            except (OSError, ValueError):
                errors += 1

        return {
            "imported": imported,
            "skipped": skipped,
            "errors": errors
        }

    def get_media(self, media_type=None):

        if media_type:

            return self.database.get_media_by_type(media_type)

        return self.database.get_all_media()

    def get_statistics(self):

        return self.database.get_statistics()