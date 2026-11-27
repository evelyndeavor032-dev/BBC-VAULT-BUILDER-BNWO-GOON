import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "vault.db"


class Database:

    def __init__(self):
        self.connection = sqlite3.connect(DATABASE_PATH)
        self.connection.row_factory = sqlite3.Row

        self.initialize()

    def initialize(self):

        cursor = self.connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS media (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL,

                file_path TEXT UNIQUE NOT NULL,

                media_type TEXT NOT NULL,

                extension TEXT,

                file_size INTEGER DEFAULT 0,

                duration REAL DEFAULT 0,

                thumbnail TEXT,

                category TEXT DEFAULT '',

                description TEXT DEFAULT '',

                date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                last_played TIMESTAMP,

                favorite INTEGER DEFAULT 0

            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS collections (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                description TEXT DEFAULT '',

                date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS collection_items (

                collection_id INTEGER,

                media_id INTEGER,

                PRIMARY KEY (collection_id, media_id),

                FOREIGN KEY (collection_id)
                    REFERENCES collections(id),

                FOREIGN KEY (media_id)
                    REFERENCES media(id)

            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlists (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                media_type TEXT DEFAULT 'Audio',

                date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlist_items (

                playlist_id INTEGER,

                media_id INTEGER,

                position INTEGER DEFAULT 0,

                FOREIGN KEY (playlist_id)
                    REFERENCES playlists(id),

                FOREIGN KEY (media_id)
                    REFERENCES media(id)

            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (

                setting_key TEXT PRIMARY KEY,

                setting_value TEXT

            )
        """)

        self.connection.commit()

    def add_media(self, data):

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO media
            (
                title,
                file_path,
                media_type,
                extension,
                file_size
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            data["title"],
            data["file_path"],
            data["media_type"],
            data["extension"],
            data["file_size"]
        ))

        self.connection.commit()

        return cursor.rowcount > 0

    def get_all_media(self):

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT * FROM media
            ORDER BY date_added DESC
        """)

        return cursor.fetchall()

    def get_media_by_type(self, media_type):

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT * FROM media
            WHERE media_type = ?
            ORDER BY date_added DESC
        """, (media_type,))

        return cursor.fetchall()

    def get_statistics(self):

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT media_type, COUNT(*) AS total
            FROM media
            GROUP BY media_type
        """)

        results = {
            "Audio": 0,
            "Videos": 0,
            "Images": 0,
            "GIFs": 0
        }

        for row in cursor.fetchall():

            results[row["media_type"]] = row["total"]

        results["Total"] = sum(results.values())

        return results

    def set_favorite(self, media_id, enabled):

        self.connection.execute("""
            UPDATE media
            SET favorite = ?
            WHERE id = ?
        """, (int(enabled), media_id))

        self.connection.commit()

    def close(self):

        self.connection.close()