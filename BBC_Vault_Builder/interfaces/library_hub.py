import sqlite3

from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QTextEdit,
    QSpinBox,
    QGroupBox
)


# =====================================================
# DATABASE MIGRATION
# =====================================================

def initialize_library_hub_database(database):

    connection = database.connection

    columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(media)"
        ).fetchall()
    }

    migrations = {
        "artist": "TEXT DEFAULT ''",
        "album": "TEXT DEFAULT ''",
        "genre": "TEXT DEFAULT ''",
        "tags": "TEXT DEFAULT ''",
        "rating": "INTEGER DEFAULT 0",
        "notes": "TEXT DEFAULT ''"
    }

    for column, definition in migrations.items():

        if column not in columns:

            connection.execute(
                f"""
                ALTER TABLE media
                ADD COLUMN {column} {definition}
                """
            )

    connection.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_media_title
        ON media(title)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_media_type
        ON media(media_type)
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_media_rating
        ON media(rating)
    """)

    connection.commit()


# =====================================================
# METADATA EDITOR
# =====================================================

class MetadataEditor(QDialog):

    def __init__(self, media, database, parent=None):

        super().__init__(parent)

        self.media = dict(media)

        self.database = database

        self.setWindowTitle("Edit Media Metadata")

        self.resize(550, 650)

        self.setup_ui()

        self.load_metadata()

    # -------------------------------------------------
    # INTERFACE
    # -------------------------------------------------

    def setup_ui(self):

        root = QVBoxLayout(self)

        title = QLabel("Advanced Metadata")

        title.setStyleSheet("""
            font-size: 19pt;
            font-weight: bold;
            color: #B69AFF;
        """)

        root.addWidget(title)

        description = QLabel(
            "Edit the information associated with this media item. "
            "Original media files will not be modified."
        )

        description.setWordWrap(True)

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        root.addWidget(description)

        group = QGroupBox("Media Information")

        form = QFormLayout(group)

        self.title_edit = QLineEdit()
        self.artist_edit = QLineEdit()
        self.album_edit = QLineEdit()
        self.genre_edit = QLineEdit()
        self.category_edit = QLineEdit()
        self.tags_edit = QLineEdit()

        self.rating_spin = QSpinBox()

        self.rating_spin.setRange(0, 5)

        self.rating_spin.setSuffix(" / 5 stars")

        self.description_edit = QTextEdit()

        self.description_edit.setMaximumHeight(110)

        self.notes_edit = QTextEdit()

        self.notes_edit.setMaximumHeight(110)

        form.addRow("Title:", self.title_edit)
        form.addRow("Artist:", self.artist_edit)
        form.addRow("Album:", self.album_edit)
        form.addRow("Genre:", self.genre_edit)
        form.addRow("Category:", self.category_edit)
        form.addRow("Tags:", self.tags_edit)
        form.addRow("Rating:", self.rating_spin)

        form.addRow(
            "Description:",
            self.description_edit
        )

        form.addRow(
            "Personal Notes:",
            self.notes_edit
        )

        root.addWidget(group)

        path_label = QLabel(
            f"File: {self.media['file_path']}"
        )

        path_label.setWordWrap(True)

        path_label.setStyleSheet(
            "color: #92929F; font-size: 8pt;"
        )

        root.addWidget(path_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(
            self.save_metadata
        )

        buttons.rejected.connect(
            self.reject
        )

        root.addWidget(buttons)

    # -------------------------------------------------
    # LOAD METADATA
    # -------------------------------------------------

    def load_metadata(self):

        self.title_edit.setText(
            str(self.media.get("title") or "")
        )

        self.artist_edit.setText(
            str(self.media.get("artist") or "")
        )

        self.album_edit.setText(
            str(self.media.get("album") or "")
        )

        self.genre_edit.setText(
            str(self.media.get("genre") or "")
        )

        self.category_edit.setText(
            str(self.media.get("category") or "")
        )

        self.tags_edit.setText(
            str(self.media.get("tags") or "")
        )

        self.rating_spin.setValue(
            max(
                0,
                min(
                    5,
                    int(self.media.get("rating") or 0)
                )
            )
        )

        self.description_edit.setPlainText(
            str(self.media.get("description") or "")
        )

        self.notes_edit.setPlainText(
            str(self.media.get("notes") or "")
        )

    # -------------------------------------------------
    # SAVE METADATA
    # -------------------------------------------------

    def save_metadata(self):

        title = self.title_edit.text().strip()

        if not title:

            QMessageBox.warning(
                self,
                "Metadata",
                "The media title cannot be empty."
            )

            return

        try:

            self.database.connection.execute("""
                UPDATE media

                SET
                    title = ?,
                    artist = ?,
                    album = ?,
                    genre = ?,
                    category = ?,
                    tags = ?,
                    rating = ?,
                    description = ?,
                    notes = ?

                WHERE id = ?
            """, (
                title,
                self.artist_edit.text().strip(),
                self.album_edit.text().strip(),
                self.genre_edit.text().strip(),
                self.category_edit.text().strip(),
                self.tags_edit.text().strip(),
                self.rating_spin.value(),
                self.description_edit.toPlainText().strip(),
                self.notes_edit.toPlainText().strip(),
                self.media["id"]
            ))

            self.database.connection.commit()

            self.accept()

        except sqlite3.Error as error:

            QMessageBox.critical(
                self,
                "Database Error",
                f"Could not save metadata:\n\n{error}"
            )


# =====================================================
# UNIVERSAL LIBRARY HUB
# =====================================================

class LibraryHubPage(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager

        self.database = manager.database

        initialize_library_hub_database(
            self.database
        )

        self.setup_ui()

        self.refresh_library()

    # =================================================
    # INTERFACE
    # =================================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(
            30, 30, 30, 30
        )

        root.setSpacing(14)

        title = QLabel("Library Hub")

        title.setObjectName("PageTitle")

        root.addWidget(title)

        description = QLabel(
            "Search, explore and manage your entire media library "
            "from one central location."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        description.setWordWrap(True)

        root.addWidget(description)

        # ---------------------------------------------
        # SEARCH
        # ---------------------------------------------

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Search titles, filenames, artists, albums, "
            "genres, tags and descriptions..."
        )

        self.search_input.textChanged.connect(
            self.refresh_library
        )

        root.addWidget(self.search_input)

        # ---------------------------------------------
        # FILTERS
        # ---------------------------------------------

        filters = QHBoxLayout()

        filters.addWidget(
            QLabel("Media Type:")
        )

        self.type_filter = QComboBox()

        self.type_filter.addItems([
            "All Media",
            "Audio",
            "Videos",
            "Images",
            "GIFs"
        ])

        filters.addWidget(self.type_filter)

        filters.addWidget(
            QLabel("Favorites:")
        )

        self.favorite_filter = QComboBox()

        self.favorite_filter.addItems([
            "All",
            "Favorites Only",
            "Not Favorites"
        ])

        filters.addWidget(self.favorite_filter)

        filters.addWidget(
            QLabel("File Status:")
        )

        self.status_filter = QComboBox()

        self.status_filter.addItems([
            "All Files",
            "Available",
            "Missing"
        ])

        filters.addWidget(self.status_filter)

        filters.addStretch()

        root.addLayout(filters)

        # ---------------------------------------------
        # SORTING
        # ---------------------------------------------

        sort_row = QHBoxLayout()

        sort_row.addWidget(
            QLabel("Sort By:")
        )

        self.sort_combo = QComboBox()

        self.sort_combo.addItems([
            "Recently Added",
            "Title A-Z",
            "Title Z-A",
            "Largest First",
            "Recently Played",
            "Highest Rated"
        ])

        sort_row.addWidget(self.sort_combo)

        sort_row.addStretch()

        self.result_count = QLabel(
            "0 media items"
        )

        self.result_count.setStyleSheet(
            "color: #B69AFF;"
        )

        sort_row.addWidget(self.result_count)

        root.addLayout(sort_row)

        # ---------------------------------------------
        # RESULTS TABLE
        # ---------------------------------------------

        self.media_table = QTableWidget()

        self.media_table.setColumnCount(8)

        self.media_table.setHorizontalHeaderLabels([
            "Title",
            "Type",
            "Artist",
            "Genre",
            "Rating",
            "Size",
            "Date Added",
            "Status"
        ])

        self.media_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.media_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.media_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.media_table.setAlternatingRowColors(True)

        self.media_table.setSortingEnabled(False)

        header = self.media_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Stretch
        )

        for column in range(1, 8):

            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.ResizeToContents
            )

        self.media_table.cellDoubleClicked.connect(
            lambda row, column:
            self.edit_selected_metadata()
        )

        root.addWidget(
            self.media_table,
            1
        )

        # ---------------------------------------------
        # ACTIONS
        # ---------------------------------------------

        actions = QHBoxLayout()

        self.edit_button = QPushButton(
            "✎  Edit Metadata"
        )

        self.edit_button.setObjectName(
            "ImportButton"
        )

        self.edit_button.clicked.connect(
            lambda checked=False:
            self.edit_selected_metadata()
        )

        actions.addWidget(self.edit_button)

        self.open_button = QPushButton(
            "↗  Open File"
        )

        self.open_button.clicked.connect(
            lambda checked=False:
            self.open_selected()
        )

        actions.addWidget(self.open_button)

        self.favorite_button = QPushButton(
            "☆  Toggle Favorite"
        )

        self.favorite_button.clicked.connect(
            lambda checked=False:
            self.toggle_selected_favorite()
        )

        actions.addWidget(self.favorite_button)

        self.refresh_button = QPushButton(
            "⟳  Refresh"
        )

        self.refresh_button.clicked.connect(
            lambda checked=False:
            self.refresh_library()
        )

        actions.addWidget(self.refresh_button)

        root.addLayout(actions)

        # ---------------------------------------------
        # CONNECTIONS
        # ---------------------------------------------

        self.type_filter.currentIndexChanged.connect(
            self.refresh_library
        )

        self.favorite_filter.currentIndexChanged.connect(
            self.refresh_library
        )

        self.status_filter.currentIndexChanged.connect(
            self.refresh_library
        )

        self.sort_combo.currentIndexChanged.connect(
            self.refresh_library
        )

    # =================================================
    # DATABASE SEARCH
    # =================================================

    def search_media(self):

        query = self.search_input.text().strip()

        conditions = []

        parameters = []

        # SEARCH TERMS

        if query:

            searchable_columns = [
                "title",
                "file_path",
                "media_type",
                "extension",
                "category",
                "description",
                "artist",
                "album",
                "genre",
                "tags",
                "notes"
            ]

            search_conditions = []

            for column in searchable_columns:

                search_conditions.append(
                    f"COALESCE({column}, '') LIKE ?"
                )

                parameters.append(
                    f"%{query}%"
                )

            conditions.append(
                "(" + " OR ".join(search_conditions) + ")"
            )

        # MEDIA TYPE

        media_type = self.type_filter.currentText()

        if media_type != "All Media":

            conditions.append(
                "media_type = ?"
            )

            parameters.append(media_type)

        # FAVORITES

        favorite = self.favorite_filter.currentText()

        if favorite == "Favorites Only":

            conditions.append(
                "favorite = 1"
            )

        elif favorite == "Not Favorites":

            conditions.append(
                "favorite = 0"
            )

        # WHERE CLAUSE

        where_clause = ""

        if conditions:

            where_clause = (
                "WHERE " + " AND ".join(conditions)
            )

        # SORTING

        sort_options = {
            "Recently Added":
                "date_added DESC",

            "Title A-Z":
                "title COLLATE NOCASE ASC",

            "Title Z-A":
                "title COLLATE NOCASE DESC",

            "Largest First":
                "file_size DESC",

            "Recently Played":
                "last_played DESC",

            "Highest Rated":
                "rating DESC, title COLLATE NOCASE ASC"
        }

        order_clause = sort_options.get(
            self.sort_combo.currentText(),
            "date_added DESC"
        )

        sql = f"""
            SELECT *
            FROM media
            {where_clause}
            ORDER BY {order_clause}
        """

        rows = self.database.connection.execute(
            sql,
            parameters
        ).fetchall()

        results = []

        status = self.status_filter.currentText()

        for row in rows:

            record = dict(row)

            file_path = record.get("file_path")

            exists = (
                bool(file_path)
                and Path(file_path).is_file()
            )

            record["file_exists"] = exists

            if status == "Available" and not exists:
                continue

            if status == "Missing" and exists:
                continue

            results.append(record)

        return results

    # =================================================
    # REFRESH LIBRARY
    # =================================================

    def refresh_library(self):

        try:

            records = self.search_media()

        except sqlite3.Error as error:

            QMessageBox.critical(
                self,
                "Library Search",
                f"Could not search the library:\n\n{error}"
            )

            return

        self.media_table.setSortingEnabled(False)

        self.media_table.setRowCount(0)

        for record in records:

            row = self.media_table.rowCount()

            self.media_table.insertRow(row)

            values = [
                record["title"],
                record["media_type"],
                record.get("artist") or "",
                record.get("genre") or "",
                f"{record.get('rating') or 0}/5",
                self.format_size(
                    record.get("file_size", 0)
                ),
                str(record.get("date_added") or ""),
                "Available" if record["file_exists"] else "Missing"
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(
                    str(value)
                )

                item.setData(
                    Qt.ItemDataRole.UserRole,
                    record["id"]
                )

                if column == 0:

                    item.setToolTip(
                        str(record.get("file_path") or "")
                    )

                if column == 7 and not record["file_exists"]:

                    item.setForeground(
                        Qt.GlobalColor.red
                    )

                self.media_table.setItem(
                    row,
                    column,
                    item
                )

        self.result_count.setText(
            f"{len(records)} media items"
        )

        self.media_table.resizeRowsToContents()

    # =================================================
    # SELECTED MEDIA
    # =================================================

    def get_selected_media(self):

        row = self.media_table.currentRow()

        if row < 0:
            return None

        item = self.media_table.item(row, 0)

        if item is None:
            return None

        media_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        if media_id is None:
            return None

        result = self.database.connection.execute("""
            SELECT *
            FROM media
            WHERE id = ?
        """, (media_id,)).fetchone()

        if result is None:
            return None

        return dict(result)

    # =================================================
    # EDIT METADATA
    # =================================================

    def edit_selected_metadata(self):

        media = self.get_selected_media()

        if media is None:

            QMessageBox.information(
                self,
                "Library Hub",
                "Select a media item first."
            )

            return

        dialog = MetadataEditor(
            media,
            self.database,
            self
        )

        if dialog.exec() == QDialog.DialogCode.Accepted:

            self.refresh_library()

    # =================================================
    # OPEN FILE
    # =================================================

    def open_selected(self):

        media = self.get_selected_media()

        if media is None:

            QMessageBox.information(
                self,
                "Library Hub",
                "Select a media item first."
            )

            return

        file_path = Path(
            media["file_path"]
        )

        if not file_path.is_file():

            QMessageBox.warning(
                self,
                "Missing File",
                f"This media file cannot be found:\n\n{file_path}"
            )

            return

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(file_path)
            )
        )

    # =================================================
    # FAVORITES
    # =================================================

    def toggle_selected_favorite(self):

        media = self.get_selected_media()

        if media is None:

            QMessageBox.information(
                self,
                "Library Hub",
                "Select a media item first."
            )

            return

        enabled = not bool(
            media["favorite"]
        )

        self.database.set_favorite(
            media["id"],
            enabled
        )

        self.refresh_library()

    # =================================================
    # UTILITIES
    # =================================================

    @staticmethod
    def format_size(size):

        try:

            size = int(size or 0)

        except (ValueError, TypeError):

            size = 0

        units = [
            "B",
            "KB",
            "MB",
            "GB",
            "TB"
        ]

        value = float(size)

        for unit in units:

            if value < 1024 or unit == "TB":

                return f"{value:.2f} {unit}"

            value /= 1024

        return f"{value:.2f} TB"


# =====================================================
# MAIN WINDOW INTEGRATION
# =====================================================

def install_library_hub_upgrade():

    from interfaces.main_window import MainWindow

    if getattr(
        MainWindow,
        "_library_hub_upgrade_installed",
        False
    ):

        return

    original_create_pages = MainWindow.create_pages

    original_refresh = MainWindow.refresh_library_views

    # -------------------------------------------------
    # CREATE LIBRARY HUB
    # -------------------------------------------------

    def upgraded_create_pages(self):

        original_create_pages(self)

        self.library_hub_page = LibraryHubPage(
            self.manager
        )

        self.pages.addWidget(
            self.library_hub_page
        )

        self.page_names["Library Hub"] = (
            self.library_hub_page
        )

        button = QPushButton(
            "⌕   Library Hub"
        )

        button.clicked.connect(
            lambda checked=False:
            self.navigate("Library Hub")
        )

        self.navigation_buttons["Library Hub"] = button

        sidebar_layout = self.sidebar.layout()

        # Insert immediately before the sidebar stretch.

        insert_position = max(
            0,
            sidebar_layout.count() - 2
        )

        sidebar_layout.insertWidget(
            insert_position,
            button
        )

    # -------------------------------------------------
    # REFRESH INTEGRATION
    # -------------------------------------------------

    def upgraded_refresh(self):

        original_refresh(self)

        if hasattr(self, "library_hub_page"):

            self.library_hub_page.refresh_library()

    MainWindow.create_pages = upgraded_create_pages

    MainWindow.refresh_library_views = upgraded_refresh

    MainWindow._library_hub_upgrade_installed = True