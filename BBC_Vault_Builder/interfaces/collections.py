import os

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QMessageBox,
    QInputDialog,
    QDialog,
    QDialogButtonBox,
    QSplitter,
    QAbstractItemView,
    QFrame
)


class AddMediaDialog(QDialog):

    def __init__(self, database, collection_id, parent=None):

        super().__init__(parent)

        self.database = database
        self.collection_id = collection_id

        self.setWindowTitle("Add Media to Collection")
        self.resize(650, 650)

        self.selected_media = []

        layout = QVBoxLayout(self)

        title = QLabel("Select media to add")
        title.setStyleSheet(
            "font-size: 17pt; font-weight: bold;"
        )

        layout.addWidget(title)

        description = QLabel(
            "Choose audio, videos, images, or GIFs from your library."
        )

        description.setStyleSheet("color: #B8B4C8;")
        description.setWordWrap(True)

        layout.addWidget(description)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search your media library..."
        )

        layout.addWidget(self.search_input)

        self.media_list = QListWidget()

        self.media_list.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )

        layout.addWidget(self.media_list)

        self.media_records = []

        self.load_media()

        self.search_input.textChanged.connect(
            self.filter_media
        )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def load_media(self):

        rows = self.database.connection.execute("""
            SELECT *
            FROM media
            ORDER BY title COLLATE NOCASE
        """).fetchall()

        existing = self.database.connection.execute("""
            SELECT media_id
            FROM collection_items
            WHERE collection_id = ?
        """, (self.collection_id,)).fetchall()

        existing_ids = {
            row["media_id"]
            for row in existing
        }

        self.media_records = []

        for row in rows:

            record = dict(row)

            record["already_added"] = (
                record["id"] in existing_ids
            )

            self.media_records.append(record)

        self.populate_list(self.media_records)

    def populate_list(self, records):

        self.media_list.clear()

        for record in records:

            media_type = record["media_type"]

            title = record["title"]

            if record["already_added"]:

                text = (
                    f"✓  {title}   "
                    f"[{media_type}] — Already in collection"
                )

            else:

                text = (
                    f"＋  {title}   "
                    f"[{media_type}]"
                )

            item = QListWidgetItem(text)

            item.setData(
                Qt.ItemDataRole.UserRole,
                record["id"]
            )

            item.setFlags(
                item.flags() |
                Qt.ItemFlag.ItemIsUserCheckable
            )

            if record["already_added"]:

                item.setCheckState(
                    Qt.CheckState.Checked
                )

            else:

                item.setCheckState(
                    Qt.CheckState.Unchecked
                )

            self.media_list.addItem(item)

    def filter_media(self, text):

        query = text.strip().lower()

        filtered = []

        for record in self.media_records:

            if (
                query in record["title"].lower()
                or query in record["media_type"].lower()
                or query in record["extension"].lower()
            ):

                filtered.append(record)

        self.populate_list(filtered)

    def accept(self):

        self.selected_media = []

        for index in range(self.media_list.count()):

            item = self.media_list.item(index)

            if item.checkState() == Qt.CheckState.Checked:

                media_id = item.data(
                    Qt.ItemDataRole.UserRole
                )

                self.selected_media.append(media_id)

        super().accept()


class CollectionsPage(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager
        self.database = manager.database

        self.current_collection_id = None

        self.setup_ui()
        self.refresh_collections()

    # ==========================================
    # INTERFACE
    # ==========================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(30, 30, 30, 30)
        root.setSpacing(18)

        title = QLabel("Collections")
        title.setObjectName("PageTitle")

        root.addWidget(title)

        description = QLabel(
            "Create custom collections to organize your entire media library."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        root.addWidget(description)

        # ======================================
        # TOP TOOLBAR
        # ======================================

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Search collections..."
        )

        self.search_input.textChanged.connect(
            self.filter_collections
        )

        toolbar.addWidget(self.search_input)

        self.create_button = QPushButton(
            "＋  New Collection"
        )

        self.create_button.setObjectName(
            "ImportButton"
        )

        self.create_button.clicked.connect(
            self.create_collection
        )

        toolbar.addWidget(self.create_button)

        root.addLayout(toolbar)

        # ======================================
        # COLLECTION WORKSPACE
        # ======================================

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # LEFT PANEL

        left_panel = QFrame()

        left_layout = QVBoxLayout(left_panel)

        left_layout.setContentsMargins(
            10, 10, 10, 10
        )

        collection_title = QLabel(
            "Your Collections"
        )

        collection_title.setStyleSheet(
            "font-size: 13pt; font-weight: bold;"
        )

        left_layout.addWidget(collection_title)

        self.collection_list = QListWidget()

        self.collection_list.currentItemChanged.connect(
            self.collection_selected
        )

        left_layout.addWidget(
            self.collection_list
        )

        left_buttons = QHBoxLayout()

        self.rename_button = QPushButton(
            "Rename"
        )

        self.rename_button.clicked.connect(
            self.rename_collection
        )

        self.delete_button = QPushButton(
            "Delete"
        )

        self.delete_button.clicked.connect(
            self.delete_collection
        )

        left_buttons.addWidget(
            self.rename_button
        )

        left_buttons.addWidget(
            self.delete_button
        )

        left_layout.addLayout(
            left_buttons
        )

        # RIGHT PANEL

        right_panel = QFrame()

        right_layout = QVBoxLayout(right_panel)

        right_layout.setContentsMargins(
            15, 10, 10, 10
        )

        self.detail_title = QLabel(
            "Select a collection"
        )

        self.detail_title.setStyleSheet(
            "font-size: 17pt; font-weight: bold;"
        )

        right_layout.addWidget(
            self.detail_title
        )

        self.collection_description = QLabel(
            "Choose a collection from the left panel."
        )

        self.collection_description.setStyleSheet(
            "color: #B8B4C8;"
        )

        self.collection_description.setWordWrap(
            True
        )

        right_layout.addWidget(
            self.collection_description
        )

        self.item_count_label = QLabel(
            "0 media items"
        )

        self.item_count_label.setStyleSheet(
            "color: #B69AFF;"
        )

        right_layout.addWidget(
            self.item_count_label
        )

        self.media_list = QListWidget()

        self.media_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )

        right_layout.addWidget(
            self.media_list
        )

        self.media_list.itemDoubleClicked.connect(
            self.show_media_information
        )

        # MEDIA BUTTONS

        media_buttons = QHBoxLayout()

        self.add_media_button = QPushButton(
            "＋  Add Media"
        )

        self.add_media_button.setObjectName(
            "ImportButton"
        )

        self.add_media_button.clicked.connect(
            self.add_media
        )

        self.remove_media_button = QPushButton(
            "Remove Selected"
        )

        self.remove_media_button.clicked.connect(
            self.remove_selected_media
        )

        self.refresh_button = QPushButton(
            "Refresh"
        )

        self.refresh_button.clicked.connect(
            self.refresh_collections
        )

        media_buttons.addWidget(
            self.add_media_button
        )

        media_buttons.addWidget(
            self.remove_media_button
        )

        media_buttons.addWidget(
            self.refresh_button
        )

        right_layout.addLayout(
            media_buttons
        )

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)

        splitter.setSizes([300, 750])

        root.addWidget(splitter)

        # Initial state

        self.update_button_states()

    # ==========================================
    # COLLECTION MANAGEMENT
    # ==========================================

    def create_collection(self):

        name, accepted = QInputDialog.getText(
            self,
            "New Collection",
            "Collection name:"
        )

        if not accepted:
            return

        name = name.strip()

        if not name:
            return

        duplicate = self.database.connection.execute("""
            SELECT id
            FROM collections
            WHERE name = ? COLLATE NOCASE
        """, (name,)).fetchone()

        if duplicate:

            QMessageBox.warning(
                self,
                "Collections",
                "A collection with this name already exists."
            )

            return

        cursor = self.database.connection.execute("""
            INSERT INTO collections (name)
            VALUES (?)
        """, (name,))

        self.database.connection.commit()

        new_id = cursor.lastrowid

        self.refresh_collections()

        self.select_collection(new_id)

    def rename_collection(self):

        if self.current_collection_id is None:
            return

        current = self.database.connection.execute("""
            SELECT name
            FROM collections
            WHERE id = ?
        """, (self.current_collection_id,)).fetchone()

        if current is None:
            return

        name, accepted = QInputDialog.getText(
            self,
            "Rename Collection",
            "New collection name:",
            text=current["name"]
        )

        if not accepted:
            return

        name = name.strip()

        if not name:
            return

        duplicate = self.database.connection.execute("""
            SELECT id
            FROM collections
            WHERE name = ? COLLATE NOCASE
            AND id != ?
        """, (
            name,
            self.current_collection_id
        )).fetchone()

        if duplicate:

            QMessageBox.warning(
                self,
                "Collections",
                "Another collection already uses this name."
            )

            return

        self.database.connection.execute("""
            UPDATE collections
            SET name = ?
            WHERE id = ?
        """, (
            name,
            self.current_collection_id
        ))

        self.database.connection.commit()

        selected_id = self.current_collection_id

        self.refresh_collections()
        self.select_collection(selected_id)

    def delete_collection(self):

        if self.current_collection_id is None:
            return

        answer = QMessageBox.question(
            self,
            "Delete Collection",
            "Are you sure you want to delete this collection?\n\n"
            "The media files themselves will NOT be deleted."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.database.connection.execute("""
            DELETE FROM collection_items
            WHERE collection_id = ?
        """, (self.current_collection_id,))

        self.database.connection.execute("""
            DELETE FROM collections
            WHERE id = ?
        """, (self.current_collection_id,))

        self.database.connection.commit()

        self.current_collection_id = None

        self.refresh_collections()

        self.clear_details()

    # ==========================================
    # COLLECTION DISPLAY
    # ==========================================

    def refresh_collections(self):

        previous_id = self.current_collection_id

        self.collection_list.blockSignals(True)

        self.collection_list.clear()

        rows = self.database.connection.execute("""
            SELECT
                collections.id,
                collections.name,
                COUNT(collection_items.media_id) AS item_count
            FROM collections
            LEFT JOIN collection_items
                ON collections.id = collection_items.collection_id
            GROUP BY collections.id
            ORDER BY collections.name COLLATE NOCASE
        """).fetchall()

        self.all_collections = []

        for row in rows:

            record = dict(row)

            self.all_collections.append(record)

        self.populate_collections(
            self.all_collections
        )

        self.collection_list.blockSignals(False)

        if previous_id is not None:

            self.select_collection(previous_id)

        self.update_button_states()

    def populate_collections(self, records):

        self.collection_list.clear()

        for record in records:

            text = (
                f"▣  {record['name']} "
                f"({record['item_count']})"
            )

            item = QListWidgetItem(text)

            item.setData(
                Qt.ItemDataRole.UserRole,
                record["id"]
            )

            self.collection_list.addItem(item)

    def filter_collections(self, text):

        query = text.strip().lower()

        filtered = [
            record
            for record in self.all_collections
            if query in record["name"].lower()
        ]

        self.populate_collections(filtered)

        if not filtered:

            self.current_collection_id = None
            self.clear_details()

    def select_collection(self, collection_id):

        for index in range(
            self.collection_list.count()
        ):

            item = self.collection_list.item(index)

            if item.data(
                Qt.ItemDataRole.UserRole
            ) == collection_id:

                self.collection_list.setCurrentItem(
                    item
                )

                return

    def collection_selected(
        self,
        current,
        previous=None
    ):

        if current is None:

            self.current_collection_id = None

            self.clear_details()
            self.update_button_states()

            return

        self.current_collection_id = current.data(
            Qt.ItemDataRole.UserRole
        )

        self.refresh_collection_contents()

        self.update_button_states()

    def clear_details(self):

        self.detail_title.setText(
            "Select a collection"
        )

        self.collection_description.setText(
            "Choose a collection from the left panel."
        )

        self.item_count_label.setText(
            "0 media items"
        )

        self.media_list.clear()

        self.update_button_states()

    # ==========================================
    # COLLECTION CONTENTS
    # ==========================================

    def refresh_collection_contents(self):

        if self.current_collection_id is None:
            return

        collection = self.database.connection.execute("""
            SELECT *
            FROM collections
            WHERE id = ?
        """, (
            self.current_collection_id
        )).fetchone()

        if collection is None:

            self.clear_details()
            return

        self.detail_title.setText(
            collection["name"]
        )

        self.collection_description.setText(
            collection["description"] or
            "Your custom media collection."
        )

        rows = self.database.connection.execute("""
            SELECT media.*
            FROM media
            INNER JOIN collection_items
                ON media.id = collection_items.media_id
            WHERE collection_items.collection_id = ?
            ORDER BY media.title COLLATE NOCASE
        """, (
            self.current_collection_id
        )).fetchall()

        self.media_list.clear()

        for row in rows:

            record = dict(row)

            media_type = record["media_type"]

            path = Path(record["file_path"])

            exists = path.is_file()

            icons = {
                "Audio": "♫",
                "Videos": "▶",
                "Images": "▧",
                "GIFs": "GIF"
            }

            icon = icons.get(
                media_type,
                "•"
            )

            if exists:

                text = (
                    f"{icon}  {record['title']} "
                    f"    [{media_type}]"
                )

            else:

                text = (
                    f"⚠  {record['title']} "
                    f"    [{media_type}] — Missing file"
                )

            item = QListWidgetItem(text)

            item.setData(
                Qt.ItemDataRole.UserRole,
                record
            )

            if not exists:

                item.setForeground(
                    Qt.GlobalColor.red
                )

            self.media_list.addItem(item)

        self.item_count_label.setText(
            f"{len(rows)} media items"
        )

    # ==========================================
    # ADD MEDIA
    # ==========================================

    def add_media(self):

        if self.current_collection_id is None:

            QMessageBox.information(
                self,
                "Collections",
                "Select or create a collection first."
            )

            return

        dialog = AddMediaDialog(
            self.database,
            self.current_collection_id,
            self
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        selected = dialog.selected_media

        if not selected:
            return

        added = 0

        for media_id in selected:

            cursor = self.database.connection.execute("""
                INSERT OR IGNORE INTO collection_items
                (collection_id, media_id)
                VALUES (?, ?)
            """, (
                self.current_collection_id,
                media_id
            ))

            if cursor.rowcount > 0:
                added += 1

        self.database.connection.commit()

        self.refresh_collection_contents()
        self.refresh_collections()

        self.select_collection(
            self.current_collection_id
        )

        QMessageBox.information(
            self,
            "Collections",
            f"Added {added} media item(s) to the collection."
        )

    # ==========================================
    # REMOVE MEDIA
    # ==========================================

    def remove_selected_media(self):

        if self.current_collection_id is None:
            return

        selected = self.media_list.selectedItems()

        if not selected:

            QMessageBox.information(
                self,
                "Collections",
                "Select one or more media items first."
            )

            return

        answer = QMessageBox.question(
            self,
            "Remove Media",
            f"Remove {len(selected)} selected item(s) "
            "from this collection?\n\n"
            "Original files will remain untouched."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        for item in selected:

            record = item.data(
                Qt.ItemDataRole.UserRole
            )

            self.database.connection.execute("""
                DELETE FROM collection_items
                WHERE collection_id = ?
                AND media_id = ?
            """, (
                self.current_collection_id,
                record["id"]
            ))

        self.database.connection.commit()

        self.refresh_collection_contents()
        self.refresh_collections()

        self.select_collection(
            self.current_collection_id
        )

    # ==========================================
    # MEDIA INFORMATION
    # ==========================================

    def show_media_information(self, item):

        record = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not record:
            return

        path = Path(record["file_path"])

        exists = path.is_file()

        size = record["file_size"]

        if size >= 1024 ** 3:

            size_text = f"{size / (1024 ** 3):.2f} GB"

        elif size >= 1024 ** 2:

            size_text = f"{size / (1024 ** 2):.2f} MB"

        elif size >= 1024:

            size_text = f"{size / 1024:.2f} KB"

        else:

            size_text = f"{size} bytes"

        message = (
            f"Title: {record['title']}\n\n"
            f"Media type: {record['media_type']}\n"
            f"Format: {record['extension']}\n"
            f"File size: {size_text}\n\n"
            f"File location:\n{record['file_path']}\n\n"
            f"File status: "
            f"{'Available' if exists else 'Missing'}"
        )

        QMessageBox.information(
            self,
            "Media Information",
            message
        )

    # ==========================================
    # BUTTON STATES
    # ==========================================

    def update_button_states(self):

        has_collection = (
            self.current_collection_id is not None
        )

        self.rename_button.setEnabled(
            has_collection
        )

        self.delete_button.setEnabled(
            has_collection
        )

        self.add_media_button.setEnabled(
            has_collection
        )

        self.remove_media_button.setEnabled(
            has_collection
        )


# ==================================================
# MAIN WINDOW INTEGRATION
# ==================================================

def install_collections_upgrade():

    from interfaces.main_window import MainWindow

    original_create_pages = MainWindow.create_pages

    original_refresh = MainWindow.refresh_library_views

    def upgraded_create_pages(self):

        original_create_pages(self)

        old_page = self.collections_page

        old_index = self.pages.indexOf(
            old_page
        )

        self.pages.removeWidget(
            old_page
        )

        old_page.deleteLater()

        self.collections_page = CollectionsPage(
            self.manager
        )

        self.pages.insertWidget(
            old_index,
            self.collections_page
        )

        self.page_names["Collections"] = (
            self.collections_page
        )

    def upgraded_refresh(self):

        original_refresh(self)

        if hasattr(self, "collections_page"):

            self.collections_page.refresh_collections()

    MainWindow.create_pages = upgraded_create_pages

    MainWindow.refresh_library_views = upgraded_refresh