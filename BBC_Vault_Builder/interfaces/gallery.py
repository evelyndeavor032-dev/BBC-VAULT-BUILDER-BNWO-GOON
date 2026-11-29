from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap, QIcon, QMovie, QImageReader
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox,
    QDialog,
    QScrollArea,
    QMenu,
    QSizePolicy
)


IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp",
    ".bmp", ".tiff"
}

GIF_EXTENSIONS = {".gif"}

SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | GIF_EXTENSIONS


class ImageViewer(QDialog):

    def __init__(self, parent, media):

        super().__init__(parent)

        self.media = media
        self.path = Path(media["file_path"])
        self.zoom = 1.0
        self.movie = None
        self.original_pixmap = None

        self.setWindowTitle(media["title"])
        self.resize(1050, 750)
        self.setMinimumSize(500, 350)

        self.setup_ui()
        self.load_media()

    def setup_ui(self):

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header = QHBoxLayout()

        self.title_label = QLabel(self.media["title"])

        self.title_label.setStyleSheet("""
            font-size: 15pt;
            font-weight: bold;
            color: #B69AFF;
        """)

        header.addWidget(self.title_label)
        header.addStretch()

        self.fullscreen_button = QPushButton("⛶ Fullscreen")

        self.fullscreen_button.clicked.connect(
            lambda checked=False: self.toggle_fullscreen()
        )

        header.addWidget(self.fullscreen_button)
        root.addLayout(header)

        self.scroll = QScrollArea()

        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.scroll.setStyleSheet("""
            QScrollArea {
                background-color: #08080C;
                border: 1px solid #393947;
                border-radius: 8px;
            }
        """)

        self.image_label = QLabel()

        self.image_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.image_label.setStyleSheet(
            "background-color: #08080C;"
        )

        self.image_label.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed
        )

        self.scroll.setWidget(self.image_label)

        root.addWidget(self.scroll, stretch=1)

        controls = QHBoxLayout()

        zoom_out = QPushButton("－")
        zoom_in = QPushButton("＋")
        fit_button = QPushButton("Fit to Window")
        actual_button = QPushButton("100%")

        zoom_out.clicked.connect(
            lambda checked=False: self.change_zoom(-0.15)
        )

        zoom_in.clicked.connect(
            lambda checked=False: self.change_zoom(0.15)
        )

        fit_button.clicked.connect(
            lambda checked=False: self.fit_to_window()
        )

        actual_button.clicked.connect(
            lambda checked=False: self.actual_size()
        )

        controls.addWidget(zoom_out)
        controls.addWidget(zoom_in)
        controls.addWidget(fit_button)
        controls.addWidget(actual_button)
        controls.addStretch()

        self.zoom_label = QLabel("100%")
        controls.addWidget(self.zoom_label)

        root.addLayout(controls)

        self.info_label = QLabel(str(self.path))
        self.info_label.setWordWrap(True)

        self.info_label.setStyleSheet(
            "color: #B8B4C8; padding: 5px;"
        )

        root.addWidget(self.info_label)

    # ==========================================
    # LOAD MEDIA
    # ==========================================

    def load_media(self):

        if not self.path.exists():

            self.image_label.setText(
                "This image file is missing."
            )

            return

        if self.path.suffix.lower() == ".gif":

            self.load_gif()

        else:

            self.load_image()

        self.update_information()

    def load_image(self):

        pixmap = QPixmap(str(self.path))

        if pixmap.isNull():

            self.image_label.setText(
                "Unable to load this image."
            )

            return

        self.original_pixmap = pixmap
        self.zoom = 1.0

        self.update_image()

    def load_gif(self):

        self.movie = QMovie(str(self.path))

        if not self.movie.isValid():

            self.movie = None

            self.image_label.setText(
                "Unable to load this GIF."
            )

            return

        self.movie.setCacheMode(
            QMovie.CacheMode.CacheAll
        )

        self.image_label.setMovie(self.movie)

        self.movie.start()

        self.zoom = 1.0
        self.update_gif_size()

    # ==========================================
    # ZOOM
    # ==========================================

    def update_image(self):

        if self.original_pixmap is None:
            return

        width = max(
            1,
            int(self.original_pixmap.width() * self.zoom)
        )

        height = max(
            1,
            int(self.original_pixmap.height() * self.zoom)
        )

        scaled = self.original_pixmap.scaled(
            width,
            height,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )

        self.image_label.setPixmap(scaled)
        self.image_label.resize(scaled.size())

        self.zoom_label.setText(
            f"{int(self.zoom * 100)}%"
        )

    def update_gif_size(self):

        if self.movie is None:
            return

        size = self.movie.currentImage().size()

        if size.isEmpty():
            size = self.movie.frameRect().size()

        if size.isEmpty():
            size = QSize(500, 350)

        scaled = QSize(
            max(1, int(size.width() * self.zoom)),
            max(1, int(size.height() * self.zoom))
        )

        self.movie.setScaledSize(scaled)
        self.image_label.resize(scaled)

        self.zoom_label.setText(
            f"{int(self.zoom * 100)}%"
        )

    def change_zoom(self, amount):

        self.zoom = max(
            0.10,
            min(5.0, self.zoom + amount)
        )

        if self.movie:
            self.update_gif_size()
        else:
            self.update_image()

    def actual_size(self):

        self.zoom = 1.0

        if self.movie:
            self.update_gif_size()
        else:
            self.update_image()

    def fit_to_window(self):

        if self.movie:

            size = self.movie.currentImage().size()

            if size.isEmpty():
                size = QSize(500, 350)

        elif self.original_pixmap:

            size = self.original_pixmap.size()

        else:

            return

        available = self.scroll.viewport().size()

        if size.width() <= 0 or size.height() <= 0:
            return

        scale_x = available.width() / size.width()
        scale_y = available.height() / size.height()

        self.zoom = min(scale_x, scale_y, 1.0)

        if self.movie:
            self.update_gif_size()
        else:
            self.update_image()

    # ==========================================
    # INFORMATION
    # ==========================================

    def update_information(self):

        try:

            file_size = self.path.stat().st_size
            size_mb = file_size / (1024 * 1024)

            reader = QImageReader(str(self.path))
            dimensions = reader.size()

            resolution = (
                f"{dimensions.width()} × {dimensions.height()}"
                if dimensions.isValid()
                else "Unknown"
            )

            self.info_label.setText(
                f"Format: {self.path.suffix.upper()}  |  "
                f"Resolution: {resolution}  |  "
                f"Size: {size_mb:.2f} MB\n"
                f"Location: {self.path}"
            )

        except OSError:

            self.info_label.setText(
                "File information is unavailable."
            )

    # ==========================================
    # FULLSCREEN
    # ==========================================

    def toggle_fullscreen(self):

        if self.isFullScreen():

            self.showNormal()

            self.fullscreen_button.setText(
                "⛶ Fullscreen"
            )

        else:

            self.showFullScreen()

            self.fullscreen_button.setText(
                "⛶ Exit Fullscreen"
            )

    # ==========================================
    # CLEANUP
    # ==========================================

    def closeEvent(self, event):

        if self.movie:

            self.movie.stop()
            self.movie = None

        event.accept()


class Gallery(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager
        self.database = manager.database
        self.current_media = None

        self.setup_ui()
        self.setup_connections()
        self.refresh_library()

    # ==========================================
    # USER INTERFACE
    # ==========================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(30, 30, 30, 30)
        root.setSpacing(16)

        title = QLabel("Gallery")
        title.setObjectName("PageTitle")

        root.addWidget(title)

        description = QLabel(
            "Browse, organize and view your images "
            "and animated GIF collection."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        root.addWidget(description)

        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Search images and filenames..."
        )

        toolbar.addWidget(self.search_input, stretch=2)

        self.filter_combo = QComboBox()

        self.filter_combo.addItems([
            "All Media",
            "Images",
            "GIFs",
            "Favorites"
        ])

        toolbar.addWidget(self.filter_combo)

        self.sort_combo = QComboBox()

        self.sort_combo.addItems([
            "Recently Added",
            "Name A-Z",
            "Name Z-A",
            "Oldest First",
            "Largest First"
        ])

        toolbar.addWidget(self.sort_combo)

        root.addLayout(toolbar)

        actions = QHBoxLayout()

        self.add_button = QPushButton(
            "＋ Add Images / GIFs"
        )

        self.add_button.setObjectName("ImportButton")

        self.open_button = QPushButton(
            "Open Selected"
        )

        self.favorite_button = QPushButton(
            "☆ Favorite"
        )

        self.refresh_button = QPushButton(
            "↻ Refresh"
        )

        actions.addWidget(self.add_button)
        actions.addWidget(self.open_button)
        actions.addWidget(self.favorite_button)
        actions.addWidget(self.refresh_button)

        actions.addStretch()

        self.count_label = QLabel("0 items")
        actions.addWidget(self.count_label)

        root.addLayout(actions)

        self.grid = QListWidget()

        self.grid.setViewMode(
            QListWidget.ViewMode.IconMode
        )

        self.grid.setIconSize(QSize(150, 125))
        self.grid.setGridSize(QSize(190, 190))

        self.grid.setResizeMode(
            QListWidget.ResizeMode.Adjust
        )

        self.grid.setMovement(
            QListWidget.Movement.Static
        )

        self.grid.setWrapping(True)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(10)

        self.grid.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        self.grid.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        self.grid.setStyleSheet("""
            QListWidget {
                background-color: #191920;
                color: #F5F3FF;
                border: 1px solid #414151;
                border-radius: 9px;
                padding: 10px;
            }

            QListWidget::item {
                color: #F5F3FF;
                background-color: #22222D;
                border: 1px solid #393947;
                border-radius: 8px;
                padding: 8px;
                margin: 4px;
            }

            QListWidget::item:hover {
                background-color: #30283C;
                border: 1px solid #8061B5;
            }

            QListWidget::item:selected {
                background-color: #59408A;
                border: 2px solid #B69AFF;
                color: white;
            }
        """)

        root.addWidget(self.grid, stretch=1)

        # Compatibility with MainWindow's existing
        # gallery_list refresh method.

        self.compatibility_list = QListWidget()
        self.compatibility_list.hide()

        root.addWidget(self.compatibility_list)

    # ==========================================
    # CONNECTIONS
    # ==========================================

    def setup_connections(self):

        self.search_input.textChanged.connect(
            self.refresh_library
        )

        self.filter_combo.currentIndexChanged.connect(
            self.refresh_library
        )

        self.sort_combo.currentIndexChanged.connect(
            self.refresh_library
        )

        self.add_button.clicked.connect(
            lambda checked=False: self.add_media()
        )

        # FIX: QPushButton.clicked sends a Boolean.
        # Ignore it and let open_selected use the
        # currently selected gallery item.

        self.open_button.clicked.connect(
            lambda checked=False: self.open_selected()
        )

        self.favorite_button.clicked.connect(
            lambda checked=False: self.toggle_favorite()
        )

        self.refresh_button.clicked.connect(
            lambda checked=False: self.refresh_library()
        )

        # QListWidget double-click sends the actual item.

        self.grid.itemDoubleClicked.connect(
            self.open_selected
        )

        self.grid.itemClicked.connect(
            self.select_media
        )

        self.grid.customContextMenuRequested.connect(
            self.show_context_menu
        )

    # ==========================================
    # REFRESH LIBRARY
    # ==========================================

    def refresh_library(self):

        search = self.search_input.text().strip().casefold()
        filter_mode = self.filter_combo.currentText()

        media = []

        media.extend(
            dict(item)
            for item in self.manager.get_media("Images")
        )

        media.extend(
            dict(item)
            for item in self.manager.get_media("GIFs")
        )

        if filter_mode == "Images":

            media = [
                item for item in media
                if item["media_type"] == "Images"
            ]

        elif filter_mode == "GIFs":

            media = [
                item for item in media
                if item["media_type"] == "GIFs"
            ]

        elif filter_mode == "Favorites":

            media = [
                item for item in media
                if item["favorite"]
            ]

        if search:

            media = [
                item for item in media
                if search in str(item["title"]).casefold()
                or search in str(item["file_path"]).casefold()
            ]

        sort_mode = self.sort_combo.currentText()

        if sort_mode == "Name A-Z":

            media.sort(
                key=lambda item: item["title"].casefold()
            )

        elif sort_mode == "Name Z-A":

            media.sort(
                key=lambda item: item["title"].casefold(),
                reverse=True
            )

        elif sort_mode == "Oldest First":

            media.sort(
                key=lambda item: str(item["date_added"] or "")
            )

        elif sort_mode == "Largest First":

            media.sort(
                key=lambda item: int(item["file_size"] or 0),
                reverse=True
            )

        else:

            media.sort(
                key=lambda item: str(item["date_added"] or ""),
                reverse=True
            )

        self.grid.clear()

        for item in media:

            path = Path(item["file_path"])
            is_gif = item["media_type"] == "GIFs"

            icon = self.create_thumbnail(path, is_gif)

            prefix = (
                "★ "
                if item["favorite"]
                else ("GIF " if is_gif else "▧ ")
            )

            status = (
                "\n[Missing file]"
                if not path.exists()
                else ""
            )

            list_item = QListWidgetItem(
                QIcon(icon),
                f"{prefix}{item['title']}{status}"
            )

            list_item.setData(
                Qt.ItemDataRole.UserRole,
                item
            )

            list_item.setTextAlignment(
                Qt.AlignmentFlag.AlignHCenter
            )

            if not path.exists():

                list_item.setToolTip(
                    f"Missing file:\n{path}"
                )

            else:

                list_item.setToolTip(
                    f"{item['title']}\n{path}"
                )

            self.grid.addItem(list_item)

        self.count_label.setText(
            f"{len(media)} items"
        )

        self.update_favorite_button()

    # ==========================================
    # THUMBNAILS
    # ==========================================

    def create_thumbnail(self, path, is_gif):

        placeholder = QPixmap(300, 240)

        placeholder.fill(Qt.GlobalColor.darkGray)

        if not path.exists():
            return placeholder

        if is_gif:

            movie = QMovie(str(path))

            if movie.isValid():

                movie.jumpToFrame(0)
                pixmap = movie.currentPixmap()

                if not pixmap.isNull():

                    return pixmap.scaled(
                        300,
                        240,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )

        else:

            pixmap = QPixmap(str(path))

            if not pixmap.isNull():

                return pixmap.scaled(
                    300,
                    240,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )

        return placeholder

    # ==========================================
    # IMPORT
    # ==========================================

    def add_media(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Add Images and GIFs",
            "",
            "Image Files (*.jpg *.jpeg *.png *.webp *.bmp *.tiff *.gif)"
        )

        if not files:
            return

        imported = 0
        skipped = 0
        errors = 0

        for filename in files:

            try:

                path = Path(filename)

                if not path.exists():
                    errors += 1
                    continue

                extension = path.suffix.lower()

                if extension not in SUPPORTED_EXTENSIONS:
                    skipped += 1
                    continue

                media_type = (
                    "GIFs"
                    if extension in GIF_EXTENSIONS
                    else "Images"
                )

                data = {
                    "title": path.stem,
                    "file_path": str(path.resolve()),
                    "media_type": media_type,
                    "extension": extension,
                    "file_size": path.stat().st_size
                }

                if self.database.add_media(data):
                    imported += 1
                else:
                    skipped += 1

            except (OSError, ValueError, KeyError):

                errors += 1

        self.refresh_library()

        QMessageBox.information(
            self,
            "Gallery Import",
            (
                "Import completed!\n\n"
                f"Imported: {imported}\n"
                f"Already in library: {skipped}\n"
                f"Errors: {errors}\n\n"
                "Original files were not moved or copied."
            )
        )

    # ==========================================
    # SELECTION
    # ==========================================

    def select_media(self, item):

        if not isinstance(item, QListWidgetItem):
            return

        self.current_media = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.update_favorite_button()

    def get_selected_media(self):

        item = self.grid.currentItem()

        if item is None:
            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )

    # ==========================================
    # OPEN VIEWER - FIXED
    # ==========================================

    def open_selected(self, item=None):

        # A button click can pass a Boolean.
        # Only treat actual QListWidgetItems as items.

        if isinstance(item, QListWidgetItem):

            self.grid.setCurrentItem(item)
            self.select_media(item)

        media = self.get_selected_media()

        if not media:

            QMessageBox.information(
                self,
                "Gallery",
                "Select an image or GIF first."
            )

            return

        path = Path(media["file_path"])

        if not path.exists():

            QMessageBox.warning(
                self,
                "Missing File",
                f"This file could not be found:\n\n{path}"
            )

            return

        self.current_media = media

        self.database.update_last_played(
            media["id"]
        )

        viewer = ImageViewer(self, media)
        viewer.exec()

    # ==========================================
    # FAVORITES
    # ==========================================

    def toggle_favorite(self):

        media = self.get_selected_media()

        if not media:
            return

        new_state = not bool(media["favorite"])

        self.database.set_favorite(
            media["id"],
            new_state
        )

        self.current_media = media
        self.current_media["favorite"] = int(new_state)

        self.refresh_library()

    def update_favorite_button(self):

        media = self.get_selected_media()

        if not media:

            self.favorite_button.setText(
                "☆ Favorite"
            )

            return

        if media["favorite"]:

            self.favorite_button.setText(
                "★ Favorited"
            )

        else:

            self.favorite_button.setText(
                "☆ Favorite"
            )

    # ==========================================
    # CONTEXT MENU
    # ==========================================

    def show_context_menu(self, position):

        item = self.grid.itemAt(position)

        if item is None:
            return

        self.grid.setCurrentItem(item)
        self.select_media(item)

        menu = QMenu(self)

        open_action = menu.addAction("Open")
        favorite_action = menu.addAction("Toggle Favorite")

        menu.addSeparator()

        remove_action = menu.addAction(
            "Remove from Library"
        )

        action = menu.exec(
            self.grid.mapToGlobal(position)
        )

        if action == open_action:

            self.open_selected(item)

        elif action == favorite_action:

            self.toggle_favorite()

        elif action == remove_action:

            self.remove_selected()

    # ==========================================
    # REMOVE
    # ==========================================

    def remove_selected(self):

        media = self.get_selected_media()

        if not media:
            return

        answer = QMessageBox.question(
            self,
            "Remove Media",
            (
                "Remove this item from your library?\n\n"
                "The original file on your computer "
                "will NOT be deleted."
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        connection = self.database.connection

        try:

            connection.execute(
                "DELETE FROM collection_items WHERE media_id = ?",
                (media["id"],)
            )

            connection.execute(
                "DELETE FROM playlist_items WHERE media_id = ?",
                (media["id"],)
            )

            connection.execute(
                "DELETE FROM media WHERE id = ?",
                (media["id"],)
            )

            connection.commit()

        except Exception as error:

            connection.rollback()

            QMessageBox.critical(
                self,
                "Database Error",
                str(error)
            )

            return

        self.current_media = None
        self.refresh_library()


# ==============================================
# MAIN WINDOW INTEGRATION
# ==============================================

def install_gallery_upgrade():

    from interfaces.main_window import MainWindow

    def create_gallery_page(self):

        self.gallery_interface = Gallery(
            self.manager
        )

        self.gallery_list = (
            self.gallery_interface.compatibility_list
        )

        return self.gallery_interface

    MainWindow.create_gallery_page = (
        create_gallery_page
    )

    original_refresh = (
        MainWindow.refresh_library_views
    )

    def refresh_library_views(self):

        original_refresh(self)

        if hasattr(self, "gallery_interface"):

            self.gallery_interface.refresh_library()

    MainWindow.refresh_library_views = (
        refresh_library_views
    )