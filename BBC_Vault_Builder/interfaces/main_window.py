import sys

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QFileDialog,
    QListWidget,
    QMessageBox,
    QFrame,
    QGridLayout
)

from PyQt6.QtCore import Qt

from core.media_manager import MediaManager
from interfaces.audio_studio import AudioStudio


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.manager = MediaManager()

        self.setWindowTitle("BBC Vault Builder v1.1.3")

        self.resize(1250, 800)

        self.setMinimumSize(950, 600)

        self.setStyleSheet(self.get_theme())

        self.setup_ui()

        self.refresh_dashboard()

    # ==========================================
    # THEME
    # ==========================================

    def get_theme(self):

        return """

        /* =====================================
           GLOBAL
        ===================================== */

        QMainWindow {
            background-color: #101014;
        }

        QWidget {
            color: #F2F0FA;
            font-family: Segoe UI;
            font-size: 10pt;
        }

        QLabel {
            color: #F2F0FA;
        }

        /* =====================================
           SIDEBAR
        ===================================== */

        QFrame#Sidebar {
            background-color: #17171D;
            border-right: 1px solid #30303C;
        }

        QLabel#Logo {
            font-size: 22pt;
            font-weight: bold;
            color: #B69AFF;
        }

        QLabel#PageTitle {
            font-size: 23pt;
            font-weight: bold;
            color: #FFFFFF;
        }

        /* =====================================
           BUTTONS
        ===================================== */

        QPushButton {
            background-color: #292936;
            color: #F5F3FF;
            border: 1px solid #393947;
            border-radius: 7px;
            padding: 11px;
            text-align: left;
        }

        QPushButton:hover {
            background-color: #40354F;
            color: #FFFFFF;
            border: 1px solid #8061B5;
        }

        QPushButton:pressed {
            background-color: #57349A;
            color: #FFFFFF;
        }

        QPushButton#ActiveButton {
            background-color: #713BD1;
            color: #FFFFFF;
            border: 1px solid #9565ED;
            font-weight: bold;
        }

        QPushButton#ImportButton {
            background-color: #713BD1;
            color: #FFFFFF;
            font-weight: bold;
            padding: 13px;
            border: 1px solid #9565ED;
        }

        QPushButton#ImportButton:hover {
            background-color: #8754E8;
            color: #FFFFFF;
        }

        /* =====================================
           CARDS
        ===================================== */

        QFrame#Card {
            background-color: #1C1C25;
            border: 1px solid #383844;
            border-radius: 12px;
        }

        QLabel#CardNumber {
            font-size: 25pt;
            font-weight: bold;
            color: #B69AFF;
        }

        /* =====================================
           LISTS
        ===================================== */

        QListWidget {
            background-color: #191920;
            color: #F5F3FF;
            border: 1px solid #414151;
            border-radius: 8px;
            padding: 8px;
            outline: none;
            selection-background-color: #713BD1;
            selection-color: #FFFFFF;
        }

        QListWidget::item {
            color: #F5F3FF;
            padding: 12px;
            border-bottom: 1px solid #30303B;
        }

        QListWidget::item:hover {
            background-color: #30283C;
            color: #FFFFFF;
        }

        QListWidget::item:selected {
            background-color: #713BD1;
            color: #FFFFFF;
            border: 1px solid #A987F5;
        }

        QListWidget::item:selected:active {
            background-color: #713BD1;
            color: #FFFFFF;
        }

        QListWidget::item:selected:!active {
            background-color: #59408A;
            color: #FFFFFF;
        }

        /* =====================================
           TEXT INPUTS
        ===================================== */

        QLineEdit {
            background-color: #22222D;
            color: #FFFFFF;
            border: 1px solid #49495B;
            border-radius: 7px;
            padding: 9px;
            selection-background-color: #713BD1;
            selection-color: #FFFFFF;
        }

        QLineEdit:focus {
            border: 1px solid #B69AFF;
            background-color: #292936;
            color: #FFFFFF;
        }

        QLineEdit:disabled {
            background-color: #191920;
            color: #92929F;
        }

        QLineEdit::placeholder {
            color: #B8B4C8;
        }

        QTextEdit,
        QPlainTextEdit {
            background-color: #22222D;
            color: #FFFFFF;
            border: 1px solid #49495B;
            border-radius: 7px;
            padding: 8px;
            selection-background-color: #713BD1;
            selection-color: #FFFFFF;
        }

        /* =====================================
           COMBO BOXES
        ===================================== */

        QComboBox {
            background-color: #252531;
            color: #FFFFFF;
            border: 1px solid #49495B;
            border-radius: 7px;
            padding: 8px;
            min-height: 20px;
        }

        QComboBox:hover {
            border: 1px solid #9270D0;
        }

        QComboBox:focus {
            border: 1px solid #B69AFF;
            color: #FFFFFF;
        }

        QComboBox:disabled {
            background-color: #191920;
            color: #92929F;
        }

        QComboBox QAbstractItemView {
            background-color: #252531;
            color: #FFFFFF;
            border: 1px solid #625080;
            selection-background-color: #713BD1;
            selection-color: #FFFFFF;
            outline: none;
        }

        QComboBox QAbstractItemView::item {
            background-color: #252531;
            color: #FFFFFF;
            padding: 8px;
            min-height: 24px;
        }

        QComboBox QAbstractItemView::item:selected {
            background-color: #713BD1;
            color: #FFFFFF;
        }

        /* =====================================
           DIALOGS
        ===================================== */

        QDialog {
            background-color: #191920;
            color: #FFFFFF;
        }

        QInputDialog {
            background-color: #191920;
            color: #FFFFFF;
        }

        QMessageBox {
            background-color: #191920;
            color: #FFFFFF;
        }

        QMessageBox QLabel {
            color: #FFFFFF;
        }

        QInputDialog QLabel {
            color: #FFFFFF;
        }

        /* =====================================
           SLIDERS
        ===================================== */

        QSlider::groove:horizontal {
            height: 5px;
            background: #35313F;
            border-radius: 2px;
        }

        QSlider::handle:horizontal {
            background: #B69AFF;
            width: 13px;
            margin: -5px 0;
            border-radius: 6px;
        }

        QSlider::sub-page:horizontal {
            background: #713BD1;
            border-radius: 2px;
        }

        /* =====================================
           SCROLLBARS
        ===================================== */

        QScrollBar:vertical {
            background: #191920;
            width: 11px;
            margin: 0;
        }

        QScrollBar::handle:vertical {
            background: #514565;
            border-radius: 5px;
            min-height: 25px;
        }

        QScrollBar::handle:vertical:hover {
            background: #8061B5;
        }

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {
            height: 0;
        }

        QScrollBar:horizontal {
            background: #191920;
            height: 11px;
            margin: 0;
        }

        QScrollBar::handle:horizontal {
            background: #514565;
            border-radius: 5px;
            min-width: 25px;
        }

        QScrollBar::handle:horizontal:hover {
            background: #8061B5;
        }

        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {
            width: 0;
        }

        """

    # ==========================================
    # MAIN INTERFACE
    # ==========================================

    def setup_ui(self):

        central = QWidget()

        self.setCentralWidget(central)

        root = QHBoxLayout(central)

        root.setContentsMargins(0, 0, 0, 0)

        root.setSpacing(0)

        # SIDEBAR

        self.sidebar = QFrame()

        self.sidebar.setObjectName("Sidebar")

        self.sidebar.setFixedWidth(245)

        sidebar_layout = QVBoxLayout(self.sidebar)

        sidebar_layout.setContentsMargins(
            15, 25, 15, 20
        )

        logo = QLabel("BBC VAULT")

        logo.setObjectName("Logo")

        sidebar_layout.addWidget(logo)

        subtitle = QLabel(
            "PERSONAL MEDIA LIBRARY"
        )

        subtitle.setStyleSheet(
            "color: #B8B4C8; font-size: 8pt;"
        )

        sidebar_layout.addWidget(subtitle)

        sidebar_layout.addSpacing(30)

        self.navigation_buttons = {}

        navigation = [
            ("Dashboard", "⌂"),
            ("Audio Studio", "♫"),
            ("Video Theater", "▶"),
            ("Gallery", "▧"),
            ("Collections", "▣"),
            ("Downloads & Imports", "↓"),
            ("Settings", "⚙")
        ]

        for name, icon in navigation:

            button = QPushButton(
                f"{icon}   {name}"
            )

            button.clicked.connect(
                lambda checked=False, n=name:
                self.navigate(n)
            )

            sidebar_layout.addWidget(button)

            self.navigation_buttons[name] = button

        sidebar_layout.addStretch()

        version = QLabel(
            "BBC Vault Builder v1.1.3"
        )

        version.setStyleSheet(
            "color: #B8B4C8; font-size: 8pt;"
        )

        sidebar_layout.addWidget(version)

        # MAIN CONTENT

        self.pages = QStackedWidget()

        self.page_names = {}

        self.create_pages()

        root.addWidget(self.sidebar)

        root.addWidget(self.pages)

        self.navigate("Dashboard")

    # ==========================================
    # PAGE CREATION
    # ==========================================

    def create_pages(self):

        self.dashboard_page = self.create_dashboard()

        # AUDIO STUDIO

        self.audio_page = AudioStudio(
            self.manager
        )

        # VIDEO THEATER

        self.video_page = self.create_media_page(
            "Video Theater",
            "Videos"
        )

        # GALLERY

        self.gallery_page = self.create_gallery_page()

        # COLLECTIONS

        self.collections_page = self.create_placeholder(
            "Collections",
            "Organize your library into custom collections."
        )

        # IMPORTS

        self.imports_page = self.create_import_page()

        # SETTINGS

        self.settings_page = self.create_placeholder(
            "Settings",
            "Application preferences and library configuration."
        )

        pages = [
            ("Dashboard", self.dashboard_page),
            ("Audio Studio", self.audio_page),
            ("Video Theater", self.video_page),
            ("Gallery", self.gallery_page),
            ("Collections", self.collections_page),
            ("Downloads & Imports", self.imports_page),
            ("Settings", self.settings_page)
        ]

        for name, page in pages:

            self.pages.addWidget(page)

            self.page_names[name] = page

    # ==========================================
    # GENERAL PAGE HELPERS
    # ==========================================

    def create_container(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            30, 30, 30, 30
        )

        layout.setSpacing(20)

        return page, layout

    def create_title(self, text):

        label = QLabel(text)

        label.setObjectName("PageTitle")

        return label

    # ==========================================
    # DASHBOARD
    # ==========================================

    def create_dashboard(self):

        page, layout = self.create_container()

        layout.addWidget(
            self.create_title("Dashboard")
        )

        description = QLabel(
            "Welcome to your personal media vault."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        layout.addWidget(description)

        # STATISTICS

        self.stats_grid = QGridLayout()

        self.stat_labels = {}

        categories = [
            ("Total", "Total Media"),
            ("Audio", "Audio Files"),
            ("Videos", "Videos"),
            ("Images", "Images"),
            ("GIFs", "GIFs")
        ]

        for index, (key, title) in enumerate(categories):

            card = QFrame()

            card.setObjectName("Card")

            card_layout = QVBoxLayout(card)

            name = QLabel(title)

            name.setStyleSheet(
                "color: #C5C1D1;"
            )

            number = QLabel("0")

            number.setObjectName("CardNumber")

            self.stat_labels[key] = number

            card_layout.addWidget(name)

            card_layout.addWidget(number)

            self.stats_grid.addWidget(
                card,
                index // 3,
                index % 3
            )

        layout.addLayout(self.stats_grid)

        layout.addSpacing(20)

        layout.addWidget(
            self.create_title("Getting Started")
        )

        info = QLabel(
            "Import your existing media folders to begin "
            "building your personal library."
        )

        info.setWordWrap(True)

        info.setStyleSheet(
            "color: #B8B4C8;"
        )

        layout.addWidget(info)

        import_button = QPushButton(
            "＋   Import Media Folder"
        )

        import_button.setObjectName(
            "ImportButton"
        )

        import_button.clicked.connect(
            self.import_folder
        )

        import_button.setMaximumWidth(240)

        layout.addWidget(import_button)

        layout.addStretch()

        return page

    # ==========================================
    # VIDEO PAGE
    # ==========================================

    def create_media_page(self, title, media_type):

        page, layout = self.create_container()

        layout.addWidget(
            self.create_title(title)
        )

        description = QLabel(
            f"Your local {media_type.lower()} collection."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        layout.addWidget(description)

        media_list = QListWidget()

        layout.addWidget(media_list)

        self.video_list = media_list

        return page

    # ==========================================
    # GALLERY
    # ==========================================

    def create_gallery_page(self):

        page, layout = self.create_container()

        layout.addWidget(
            self.create_title("Gallery")
        )

        description = QLabel(
            "Browse your images and animated GIFs."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        layout.addWidget(description)

        gallery_list = QListWidget()

        layout.addWidget(gallery_list)

        self.gallery_list = gallery_list

        return page

    # ==========================================
    # PLACEHOLDER PAGES
    # ==========================================

    def create_placeholder(self, title, description):

        page, layout = self.create_container()

        layout.addWidget(
            self.create_title(title)
        )

        label = QLabel(description)

        label.setStyleSheet(
            "color: #B8B4C8;"
        )

        label.setWordWrap(True)

        layout.addWidget(label)

        layout.addStretch()

        return page

    # ==========================================
    # IMPORT PAGE
    # ==========================================

    def create_import_page(self):

        page, layout = self.create_container()

        layout.addWidget(
            self.create_title("Downloads & Imports")
        )

        description = QLabel(
            "Import media stored on your computer."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        layout.addWidget(description)

        button = QPushButton(
            "＋   Select Folder"
        )

        button.setObjectName(
            "ImportButton"
        )

        button.clicked.connect(
            self.import_folder
        )

        button.setMaximumWidth(220)

        layout.addWidget(button)

        self.import_status = QLabel(
            "No import operation performed yet."
        )

        self.import_status.setWordWrap(True)

        layout.addWidget(self.import_status)

        layout.addStretch()

        return page

    # ==========================================
    # NAVIGATION
    # ==========================================

    def navigate(self, name):

        page = self.page_names.get(name)

        if page is None:
            return

        self.pages.setCurrentWidget(page)

        for button_name, button in self.navigation_buttons.items():

            if button_name == name:

                button.setObjectName(
                    "ActiveButton"
                )

            else:

                button.setObjectName("")

            button.style().unpolish(button)

            button.style().polish(button)

        self.refresh_library_views()

    # ==========================================
    # DASHBOARD STATISTICS
    # ==========================================

    def refresh_dashboard(self):

        statistics = self.manager.get_statistics()

        for key, label in self.stat_labels.items():

            label.setText(
                str(statistics.get(key, 0))
            )

    # ==========================================
    # REFRESH LIBRARY
    # ==========================================

    def refresh_library_views(self):

        self.refresh_dashboard()

        # Refresh Audio Studio

        self.audio_page.refresh_library()

        # Clear existing lists

        self.video_list.clear()

        self.gallery_list.clear()

        # Retrieve media

        videos = self.manager.get_media("Videos")

        images = self.manager.get_media("Images")

        gifs = self.manager.get_media("GIFs")

        # Populate video library

        for item in videos:

            self.video_list.addItem(
                f"▶   {item['title']}"
            )

        # Populate image gallery

        for item in images:

            self.gallery_list.addItem(
                f"▧   {item['title']}"
            )

        # Populate GIF gallery

        for item in gifs:

            self.gallery_list.addItem(
                f"GIF   {item['title']}"
            )

    # ==========================================
    # IMPORT MEDIA
    # ==========================================

    def import_folder(self):

        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Media Folder"
        )

        if not folder:
            return

        QApplication.setOverrideCursor(
            Qt.CursorShape.WaitCursor
        )

        try:

            result = self.manager.import_folder(folder)

        except Exception as error:

            QMessageBox.critical(
                self,
                "Import Error",
                f"An error occurred while importing:\n\n{error}"
            )

            return

        finally:

            QApplication.restoreOverrideCursor()

        message = (
            "Import completed!\n\n"
            f"Imported: {result['imported']}\n"
            f"Already in library: {result['skipped']}\n"
            f"Errors: {result['errors']}"
        )

        QMessageBox.information(
            self,
            "Import Results",
            message
        )

        self.import_status.setText(message)

        self.refresh_library_views()

    # ==========================================
    # APPLICATION SHUTDOWN
    # ==========================================

    def closeEvent(self, event):

        try:

            self.audio_page.stop()

        finally:

            self.manager.database.close()

        event.accept()