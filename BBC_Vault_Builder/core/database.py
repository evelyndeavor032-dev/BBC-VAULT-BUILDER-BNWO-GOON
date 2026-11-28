import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "vault.db"


class Database:

    def __init__(self):

        self.connection = sqlite3.connect(
            DATABASE_PATH
        )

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
                    REFERENCES media(id),
                UNIQUE (playlist_id, media_id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT
            )
        """)

        self.connection.commit()

    # =================================
    # MEDIA
    # =================================

    def add_media(self, data):

        cursor = self.connection.execute("""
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

        return self.connection.execute("""
            SELECT *
            FROM media
            ORDER BY date_added DESC
        """).fetchall()

    def get_media_by_type(self, media_type):

        return self.connection.execute("""
            SELECT *
            FROM media
            WHERE media_type = ?
            ORDER BY date_added DESC
        """, (media_type,)).fetchall()

    def get_media_by_id(self, media_id):

        return self.connection.execute("""
            SELECT *
            FROM media
            WHERE id = ?
        """, (media_id,)).fetchone()

    def get_statistics(self):

        rows = self.connection.execute("""
            SELECT media_type, COUNT(*) AS total
            FROM media
            GROUP BY media_type
        """).fetchall()

        results = {
            "Audio": 0,
            "Videos": 0,
            "Images": 0,
            "GIFs": 0
        }

        for row in rows:

            results[row["media_type"]] = row["total"]

        results["Total"] = sum(results.values())

        return results

    # =================================
    # FAVORITES
    # =================================

    def set_favorite(self, media_id, enabled):

        self.connection.execute("""
            UPDATE media
            SET favorite = ?
            WHERE id = ?
        """, (int(enabled), media_id))

        self.connection.commit()

    # =================================
    # PLAY HISTORY
    # =================================

    def update_last_played(self, media_id):

        self.connection.execute("""
            UPDATE media
            SET last_played = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (media_id,))

        self.connection.commit()

    # =================================
    # PLAYLISTS
    # =================================

    def create_playlist(self, name):

        cursor = self.connection.execute("""
            INSERT INTO playlists
            (name, media_type)
            VALUES (?, 'Audio')
        """, (name,))

        self.connection.commit()

        return cursor.lastrowid

    def get_playlists(self):

        return self.connection.execute("""
            SELECT *
            FROM playlists
            WHERE media_type = 'Audio'
            ORDER BY name COLLATE NOCASE
        """).fetchall()

    def delete_playlist(self, playlist_id):

        self.connection.execute("""
            DELETE FROM playlist_items
            WHERE playlist_id = ?
        """, (playlist_id,))

        self.connection.execute("""
            DELETE FROM playlists
            WHERE id = ?
        """, (playlist_id,))

        self.connection.commit()

    def add_to_playlist(self, playlist_id, media_id):

        row = self.connection.execute("""
            SELECT COALESCE(MAX(position), -1) + 1
            FROM playlist_items
            WHERE playlist_id = ?
        """, (playlist_id,)).fetchone()

        position = row[0]

        self.connection.execute("""
            INSERT OR IGNORE INTO playlist_items
            (playlist_id, media_id, position)
            VALUES (?, ?, ?)
        """, (playlist_id, media_id, position))

        self.connection.commit()

    def remove_from_playlist(self, playlist_id, media_id):

        self.connection.execute("""
            DELETE FROM playlist_items
            WHERE playlist_id = ?
            AND media_id = ?
        """, (playlist_id, media_id))

        self.connection.commit()

    def get_playlist_media(self, playlist_id):

        return self.connection.execute("""
            SELECT media.*
            FROM media
            INNER JOIN playlist_items
                ON media.id = playlist_items.media_id
            WHERE playlist_items.playlist_id = ?
            ORDER BY playlist_items.position
        """, (playlist_id,)).fetchall()

    # =================================
    # SETTINGS
    # =================================

    def set_setting(self, key, value):

        self.connection.execute("""
            INSERT INTO settings
            (setting_key, setting_value)
            VALUES (?, ?)
            ON CONFLICT(setting_key)
            DO UPDATE SET
                setting_value = excluded.setting_value
        """, (key, str(value)))

        self.connection.commit()

    def get_setting(self, key, default=None):

        row = self.connection.execute("""
            SELECT setting_value
            FROM settings
            WHERE setting_key = ?
        """, (key,)).fetchone()

        if row is None:
            return default

        return row["setting_value"]

    # =================================
    # CLEANUP
    # =================================

    def close(self):

        self.connection.close()