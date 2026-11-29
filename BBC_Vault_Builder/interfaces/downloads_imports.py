import hashlib
import shutil
import sqlite3

from pathlib import Path

from mutagen import File as MutagenFile

from PyQt6.QtCore import Qt, QThread, pyqtSignal

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox,
    QFrame,
    QProgressBar,
    QSplitter,
    QAbstractItemView,
    QComboBox,
    QLineEdit,
    QGroupBox
)

from core.database import DATABASE_PATH, BASE_DIR

from core.media_manager import (
    AUDIO_EXTENSIONS,
    VIDEO_EXTENSIONS,
    IMAGE_EXTENSIONS,
    GIF_EXTENSIONS
)


# =====================================================
# STORAGE CONFIGURATION
# =====================================================

DEFAULT_STORAGE_ROOT = BASE_DIR / "media"

MEDIA_TYPES = {}

for extension in AUDIO_EXTENSIONS:
    MEDIA_TYPES[extension] = "Audio"

for extension in VIDEO_EXTENSIONS:
    MEDIA_TYPES[extension] = "Videos"

for extension in IMAGE_EXTENSIONS:
    MEDIA_TYPES[extension] = "Images"

for extension in GIF_EXTENSIONS:
    MEDIA_TYPES[extension] = "GIFs"


# =====================================================
# DATABASE MIGRATION
# =====================================================

def initialize_storage_database(connection):

    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(media)"
        ).fetchall()
    }

    if "storage_mode" not in columns:

        connection.execute("""
            ALTER TABLE media
            ADD COLUMN storage_mode TEXT
            NOT NULL DEFAULT 'external'
        """)

    if "original_path" not in columns:

        connection.execute("""
            ALTER TABLE media
            ADD COLUMN original_path TEXT
            DEFAULT ''
        """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS import_hashes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            media_id INTEGER NOT NULL UNIQUE,

            file_path TEXT NOT NULL,

            sha256 TEXT NOT NULL UNIQUE,

            date_hashed TIMESTAMP
            DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()


# =====================================================
# IMPORT WORKER
# =====================================================

class ImportWorker(QThread):

    progress = pyqtSignal(int, int, str)

    activity = pyqtSignal(str)

    completed = pyqtSignal(object)

    def __init__(
        self,
        sources,
        storage_mode,
        storage_root
    ):

        super().__init__()

        self.sources = list(sources)

        self.storage_mode = storage_mode

        self.storage_root = Path(storage_root)

        self.cancel_requested = False

    # =================================================
    # FILE DISCOVERY
    # =================================================

    def discover_files(self):

        discovered = []

        seen = set()

        for source in self.sources:

            source_path = Path(source["path"])

            if not source_path.exists():

                self.activity.emit(
                    f"Missing source: {source_path}"
                )

                continue

            if source["type"] == "file":

                candidates = [source_path]

            else:

                candidates = source_path.rglob("*")

            for candidate in candidates:

                if not candidate.is_file():
                    continue

                try:

                    resolved = str(
                        candidate.resolve()
                    ).casefold()

                except OSError:

                    continue

                if resolved in seen:
                    continue

                seen.add(resolved)

                discovered.append(candidate)

        return discovered

    # =================================================
    # SHA-256
    # =================================================

    @staticmethod
    def calculate_hash(file_path):

        digest = hashlib.sha256()

        with open(file_path, "rb") as file:

            while True:

                chunk = file.read(1024 * 1024)

                if not chunk:
                    break

                digest.update(chunk)

        return digest.hexdigest()

    # =================================================
    # AUDIO DURATION
    # =================================================

    @staticmethod
    def detect_duration(file_path):

        try:

            metadata = MutagenFile(
                str(file_path)
            )

            if metadata is not None:

                info = getattr(
                    metadata,
                    "info",
                    None
                )

                if info is not None:

                    return float(
                        getattr(info, "length", 0) or 0
                    )

        except Exception:

            pass

        return 0

    # =================================================
    # EXISTING LIBRARY HASHES
    # =================================================

    def index_existing_media(self, connection):

        rows = connection.execute("""
            SELECT id, file_path
            FROM media
        """).fetchall()

        total = len(rows)

        for index, row in enumerate(rows, start=1):

            if self.cancel_requested:
                return

            media_id = row[0]

            file_path = Path(row[1])

            indexed = connection.execute("""
                SELECT id
                FROM import_hashes
                WHERE media_id = ?
            """, (media_id,)).fetchone()

            if indexed:
                continue

            if not file_path.is_file():
                continue

            try:

                digest = self.calculate_hash(
                    file_path
                )

                connection.execute("""
                    INSERT OR IGNORE INTO import_hashes
                    (
                        media_id,
                        file_path,
                        sha256
                    )
                    VALUES (?, ?, ?)
                """, (
                    media_id,
                    str(file_path.resolve()),
                    digest
                ))

                connection.commit()

            except Exception as error:

                self.activity.emit(
                    f"Hash error: {file_path.name} — {error}"
                )

            self.activity.emit(
                f"Checking existing library: {index}/{total}"
            )

    # =================================================
    # UNIQUE MANAGED DESTINATION
    # =================================================

    @staticmethod
    def unique_destination(folder, filename):

        folder = Path(folder)

        original = Path(filename)

        destination = folder / original.name

        counter = 1

        while destination.exists():

            destination = folder / (
                f"{original.stem}_{counter}"
                f"{original.suffix}"
            )

            counter += 1

        return destination

    # =================================================
    # MANAGED STORAGE COPY
    # =================================================

    def copy_to_managed_storage(
        self,
        source,
        media_type
    ):

        destination_folder = (
            self.storage_root / media_type
        )

        destination_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        source_resolved = source.resolve()

        try:

            if source_resolved.is_relative_to(
                destination_folder.resolve()
            ):

                return source_resolved

        except (OSError, ValueError):

            pass

        destination = self.unique_destination(
            destination_folder,
            source.name
        )

        self.activity.emit(
            f"Copying to managed storage: {source.name}"
        )

        shutil.copy2(
            source,
            destination
        )

        return destination

    # =================================================
    # PROCESS FILE
    # =================================================

    def process_file(self, connection, file_path):

        extension = file_path.suffix.lower()

        media_type = MEDIA_TYPES.get(extension)

        if media_type is None:

            return "unsupported", (
                f"Unsupported format: {file_path.name}"
            )

        copied_file = None

        try:

            if not file_path.is_file():

                return "error", (
                    f"Missing file: {file_path.name}"
                )

            file_size = file_path.stat().st_size

            if file_size <= 0:

                return "error", (
                    f"Empty file: {file_path.name}"
                )

            source_path = str(
                file_path.resolve()
            )

            digest = self.calculate_hash(
                file_path
            )

            # -----------------------------------------
            # DUPLICATE CONTENT CHECK
            # -----------------------------------------

            duplicate = connection.execute("""
                SELECT media_id
                FROM import_hashes
                WHERE sha256 = ?
            """, (digest,)).fetchone()

            if duplicate:

                return "duplicate", (
                    f"Duplicate detected: {file_path.name}"
                )

            # -----------------------------------------
            # DUPLICATE PATH CHECK
            # -----------------------------------------

            existing = connection.execute("""
                SELECT id
                FROM media
                WHERE file_path = ?
            """, (source_path,)).fetchone()

            if existing:

                connection.execute("""
                    INSERT OR IGNORE INTO import_hashes
                    (
                        media_id,
                        file_path,
                        sha256
                    )
                    VALUES (?, ?, ?)
                """, (
                    existing[0],
                    source_path,
                    digest
                ))

                connection.commit()

                return "duplicate", (
                    f"Already registered: {file_path.name}"
                )

            # -----------------------------------------
            # STORAGE MODE
            # -----------------------------------------

            if self.storage_mode == "managed":

                copied_file = self.copy_to_managed_storage(
                    file_path,
                    media_type
                )

                stored_path = str(
                    copied_file.resolve()
                )

                original_path = source_path

            else:

                stored_path = source_path

                original_path = source_path

            # -----------------------------------------
            # AUDIO DURATION
            # -----------------------------------------

            duration = 0

            if media_type == "Audio":

                duration = self.detect_duration(
                    file_path
                )

            # -----------------------------------------
            # DATABASE REGISTRATION
            # -----------------------------------------

            cursor = connection.execute("""
                INSERT INTO media
                (
                    title,
                    file_path,
                    media_type,
                    extension,
                    file_size,
                    duration,
                    storage_mode,
                    original_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                file_path.stem,
                stored_path,
                media_type,
                extension,
                file_size,
                duration,
                self.storage_mode,
                original_path
            ))

            media_id = cursor.lastrowid

            connection.execute("""
                INSERT INTO import_hashes
                (
                    media_id,
                    file_path,
                    sha256
                )
                VALUES (?, ?, ?)
            """, (
                media_id,
                stored_path,
                digest
            ))

            connection.commit()

            if self.storage_mode == "managed":

                return "imported", (
                    f"Managed import: {file_path.name}"
                )

            return "imported", (
                f"External import: {file_path.name}"
            )

        except Exception as error:

            connection.rollback()

            # Only remove copies created by this operation.
            # Never delete the original source.

            if copied_file is not None:

                try:

                    if copied_file.exists():

                        copied_file.unlink()

                except OSError:

                    pass

            return "error", (
                f"Failed: {file_path.name} — {error}"
            )

    # =================================================
    # WORKER EXECUTION
    # =================================================

    def run(self):

        connection = None

        summary = {
            "imported": 0,
            "duplicates": 0,
            "unsupported": 0,
            "errors": 0,
            "cancelled": False,
            "storage_mode": self.storage_mode
        }

        try:

            connection = sqlite3.connect(
                DATABASE_PATH,
                timeout=30
            )

            initialize_storage_database(
                connection
            )

            self.activity.emit(
                "Preparing dual-storage database..."
            )

            if self.storage_mode == "managed":

                self.storage_root.mkdir(
                    parents=True,
                    exist_ok=True
                )

            self.activity.emit(
                "Checking existing library fingerprints..."
            )

            self.index_existing_media(
                connection
            )

            if self.cancel_requested:

                summary["cancelled"] = True

                return

            files = self.discover_files()

            total = len(files)

            self.activity.emit(
                f"Found {total} files."
            )

            for index, file_path in enumerate(
                files,
                start=1
            ):

                if self.cancel_requested:

                    summary["cancelled"] = True

                    break

                self.progress.emit(
                    index - 1,
                    total,
                    file_path.name
                )

                status, message = self.process_file(
                    connection,
                    file_path
                )

                if status == "imported":

                    summary["imported"] += 1

                elif status == "duplicate":

                    summary["duplicates"] += 1

                elif status == "unsupported":

                    summary["unsupported"] += 1

                else:

                    summary["errors"] += 1

                self.activity.emit(message)

                self.progress.emit(
                    index,
                    total,
                    file_path.name
                )

            summary["cancelled"] = (
                summary["cancelled"]
                or self.cancel_requested
            )

        except Exception as error:

            summary["errors"] += 1

            self.activity.emit(
                f"Import operation failed: {error}"
            )

        finally:

            if connection is not None:

                connection.close()

            self.completed.emit(summary)

    def cancel(self):

        self.cancel_requested = True


# =====================================================
# DOWNLOADS & IMPORTS PAGE
# =====================================================

class DownloadsImportsPage(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager

        self.sources = []

        self.worker = None

        self.setup_ui()

        self.load_storage_settings()

    # =================================================
    # INTERFACE
    # =================================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(
            30, 30, 30, 30
        )

        root.setSpacing(14)

        title = QLabel(
            "Downloads & Imports"
        )

        title.setObjectName("PageTitle")

        root.addWidget(title)

        description = QLabel(
            "Import local media into your personal vault. "
            "Choose between managed storage and external tracking."
        )

        description.setWordWrap(True)

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        root.addWidget(description)

        # ---------------------------------------------
        # STORAGE SETTINGS
        # ---------------------------------------------

        storage_group = QGroupBox(
            "Storage Configuration"
        )

        storage_layout = QVBoxLayout(
            storage_group
        )

        mode_row = QHBoxLayout()

        mode_label = QLabel(
            "Import Storage Mode:"
        )

        mode_row.addWidget(mode_label)

        self.storage_mode_combo = QComboBox()

        self.storage_mode_combo.addItem(
            "Managed Storage — Copy into the vault",
            "managed"
        )

        self.storage_mode_combo.addItem(
            "External Storage — Track original paths",
            "external"
        )

        mode_row.addWidget(
            self.storage_mode_combo,
            1
        )

        storage_layout.addLayout(mode_row)

        location_row = QHBoxLayout()

        location_label = QLabel(
            "Managed Storage Location:"
        )

        location_row.addWidget(location_label)

        self.storage_path_edit = QLineEdit()

        self.storage_path_edit.setReadOnly(True)

        location_row.addWidget(
            self.storage_path_edit,
            1
        )

        self.browse_storage_button = QPushButton(
            "Browse..."
        )

        self.browse_storage_button.clicked.connect(
            lambda checked=False: self.choose_storage_location()
        )

        location_row.addWidget(
            self.browse_storage_button
        )

        storage_layout.addLayout(location_row)

        self.storage_info_label = QLabel(
            "Managed files are copied into the vault. "
            "External files remain in their original locations."
        )

        self.storage_info_label.setWordWrap(True)

        self.storage_info_label.setStyleSheet(
            "color: #B69AFF;"
        )

        storage_layout.addWidget(
            self.storage_info_label
        )

        root.addWidget(storage_group)

        self.storage_mode_combo.currentIndexChanged.connect(
            self.storage_mode_changed
        )

        # ---------------------------------------------
        # TOOLBAR
        # ---------------------------------------------

        toolbar = QHBoxLayout()

        self.files_button = QPushButton(
            "＋  Import Files"
        )

        self.files_button.setObjectName(
            "ImportButton"
        )

        self.files_button.clicked.connect(
            lambda checked=False: self.select_files()
        )

        toolbar.addWidget(
            self.files_button
        )

        self.folders_button = QPushButton(
            "▣  Import Folders"
        )

        self.folders_button.clicked.connect(
            lambda checked=False: self.select_folder()
        )

        toolbar.addWidget(
            self.folders_button
        )

        self.remove_button = QPushButton(
            "Remove Selected"
        )

        self.remove_button.clicked.connect(
            lambda checked=False: self.remove_selected()
        )

        toolbar.addWidget(
            self.remove_button
        )

        root.addLayout(toolbar)

        # ---------------------------------------------
        # QUEUE AND ACTIVITY
        # ---------------------------------------------

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        queue_panel = QFrame()

        queue_layout = QVBoxLayout(
            queue_panel
        )

        queue_layout.addWidget(
            QLabel("Import Queue")
        )

        self.queue_list = QListWidget()

        self.queue_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )

        queue_layout.addWidget(
            self.queue_list
        )

        self.queue_count = QLabel(
            "0 sources queued"
        )

        self.queue_count.setStyleSheet(
            "color: #B69AFF;"
        )

        queue_layout.addWidget(
            self.queue_count
        )

        activity_panel = QFrame()

        activity_layout = QVBoxLayout(
            activity_panel
        )

        activity_layout.addWidget(
            QLabel("Import Activity")
        )

        self.activity_list = QListWidget()

        activity_layout.addWidget(
            self.activity_list
        )

        splitter.addWidget(queue_panel)

        splitter.addWidget(activity_panel)

        splitter.setSizes([450, 550])

        root.addWidget(splitter)

        # ---------------------------------------------
        # PROGRESS
        # ---------------------------------------------

        self.current_file_label = QLabel(
            "Ready to import."
        )

        self.current_file_label.setWordWrap(True)

        root.addWidget(
            self.current_file_label
        )

        self.progress_bar = QProgressBar()

        self.progress_bar.setRange(0, 100)

        self.progress_bar.setValue(0)

        root.addWidget(
            self.progress_bar
        )

        # ---------------------------------------------
        # ACTIONS
        # ---------------------------------------------

        bottom = QHBoxLayout()

        self.start_button = QPushButton(
            "▶  Start Import"
        )

        self.start_button.setObjectName(
            "ImportButton"
        )

        self.start_button.clicked.connect(
            lambda checked=False: self.start_import()
        )

        bottom.addWidget(
            self.start_button
        )

        self.cancel_button = QPushButton(
            "Cancel Import"
        )

        self.cancel_button.setEnabled(False)

        self.cancel_button.clicked.connect(
            lambda checked=False: self.cancel_import()
        )

        bottom.addWidget(
            self.cancel_button
        )

        self.clear_button = QPushButton(
            "Clear Queue"
        )

        self.clear_button.clicked.connect(
            lambda checked=False: self.clear_queue()
        )

        bottom.addWidget(
            self.clear_button
        )

        root.addLayout(bottom)

    # =================================================
    # STORAGE SETTINGS
    # =================================================

    def load_storage_settings(self):

        database = self.manager.database

        saved_root = database.get_setting(
            "managed_storage_root",
            str(DEFAULT_STORAGE_ROOT)
        )

        saved_mode = database.get_setting(
            "preferred_storage_mode",
            "managed"
        )

        self.storage_path_edit.setText(
            str(Path(saved_root))
        )

        index = self.storage_mode_combo.findData(
            saved_mode
        )

        if index >= 0:

            self.storage_mode_combo.setCurrentIndex(
                index
            )

        self.update_storage_information()

    def save_storage_settings(self):

        database = self.manager.database

        database.set_setting(
            "managed_storage_root",
            self.storage_path_edit.text()
        )

        database.set_setting(
            "preferred_storage_mode",
            self.storage_mode_combo.currentData()
        )

    def storage_mode_changed(self):

        self.update_storage_information()

        if hasattr(self, "manager"):

            self.save_storage_settings()

    def update_storage_information(self):

        mode = self.storage_mode_combo.currentData()

        managed = mode == "managed"

        self.storage_path_edit.setEnabled(
            managed
        )

        self.browse_storage_button.setEnabled(
            managed
        )

        if managed:

            self.storage_info_label.setText(
                "Managed Storage: files are copied into "
                "the selected vault folder. Original files "
                "are left untouched."
            )

        else:

            self.storage_info_label.setText(
                "External Storage: files stay exactly where "
                "they are. The vault only records their paths."
            )

    def choose_storage_location(self):

        folder = QFileDialog.getExistingDirectory(
            self,
            "Choose Managed Storage Folder",
            self.storage_path_edit.text()
        )

        if not folder:
            return

        self.storage_path_edit.setText(
            str(Path(folder).resolve())
        )

        self.save_storage_settings()

    # =================================================
    # SELECT FILES
    # =================================================

    def select_files(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Media Files",
            "",
            (
                "Supported Media "
                "(*.mp3 *.wav *.flac *.m4a *.aac "
                "*.ogg *.opus *.wma "
                "*.mp4 *.mkv *.avi *.mov *.wmv "
                "*.webm *.m4v *.mpeg "
                "*.jpg *.jpeg *.png *.webp "
                "*.bmp *.tiff *.gif);;"
                "All Files (*.*)"
            )
        )

        for file_path in files:

            self.add_source(
                "file",
                file_path
            )

    # =================================================
    # SELECT FOLDER
    # =================================================

    def select_folder(self):

        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Media Folder"
        )

        if folder:

            self.add_source(
                "folder",
                folder
            )

    # =================================================
    # QUEUE
    # =================================================

    def add_source(self, source_type, path):

        resolved = str(
            Path(path).resolve()
        )

        for source in self.sources:

            if source["path"].casefold() == resolved.casefold():

                return

        self.sources.append({
            "type": source_type,
            "path": resolved
        })

        icon = "📁" if source_type == "folder" else "📄"

        label = f"{icon}  {Path(resolved).name}"

        if source_type == "folder":

            label += "  [Folder]"

        item = QListWidgetItem(label)

        item.setData(
            Qt.ItemDataRole.UserRole,
            resolved
        )

        self.queue_list.addItem(item)

        self.update_queue_count()

    def remove_selected(self):

        if self.worker and self.worker.isRunning():
            return

        for item in self.queue_list.selectedItems():

            path = item.data(
                Qt.ItemDataRole.UserRole
            )

            self.sources = [
                source
                for source in self.sources
                if source["path"] != path
            ]

            self.queue_list.takeItem(
                self.queue_list.row(item)
            )

        self.update_queue_count()

    def clear_queue(self):

        if self.worker and self.worker.isRunning():
            return

        self.sources.clear()

        self.queue_list.clear()

        self.update_queue_count()

    def update_queue_count(self):

        self.queue_count.setText(
            f"{len(self.sources)} sources queued"
        )

    # =================================================
    # START IMPORT
    # =================================================

    def start_import(self):

        if self.worker and self.worker.isRunning():
            return

        if not self.sources:

            QMessageBox.information(
                self,
                "Import Queue",
                "Add files or folders first."
            )

            return

        mode = self.storage_mode_combo.currentData()

        storage_root = Path(
            self.storage_path_edit.text()
        )

        if mode == "managed":

            try:

                storage_root.mkdir(
                    parents=True,
                    exist_ok=True
                )

            except OSError as error:

                QMessageBox.critical(
                    self,
                    "Storage Error",
                    f"Cannot access managed storage:\n{error}"
                )

                return

        self.save_storage_settings()

        self.activity_list.clear()

        self.progress_bar.setValue(0)

        self.current_file_label.setText(
            "Preparing import..."
        )

        self.worker = ImportWorker(
            self.sources,
            mode,
            storage_root
        )

        self.worker.progress.connect(
            self.update_progress
        )

        self.worker.activity.connect(
            self.add_activity
        )

        self.worker.completed.connect(
            self.import_completed
        )

        self.worker.start()

        self.set_running_state(True)

    # =================================================
    # PROGRESS
    # =================================================

    def update_progress(
        self,
        current,
        total,
        filename
    ):

        if total > 0:

            self.progress_bar.setValue(
                int(current / total * 100)
            )

        self.current_file_label.setText(
            f"Processing: {filename} ({current}/{total})"
        )

    def add_activity(self, message):

        self.activity_list.addItem(message)

        self.activity_list.scrollToBottom()

    # =================================================
    # CANCEL
    # =================================================

    def cancel_import(self):

        if self.worker and self.worker.isRunning():

            self.worker.cancel()

            self.cancel_button.setEnabled(False)

            self.current_file_label.setText(
                "Cancelling after current file..."
            )

    # =================================================
    # COMPLETION
    # =================================================

    def import_completed(self, summary):

        self.set_running_state(False)

        imported = summary["imported"]

        duplicates = summary["duplicates"]

        unsupported = summary["unsupported"]

        errors = summary["errors"]

        cancelled = summary["cancelled"]

        mode = summary["storage_mode"]

        if not cancelled:

            self.progress_bar.setValue(100)

        self.current_file_label.setText(
            "Import cancelled."
            if cancelled
            else "Import operation completed."
        )

        mode_name = (
            "Managed Storage"
            if mode == "managed"
            else "External Storage"
        )

        message = (
            f"Storage Mode: {mode_name}\n\n"
            f"Imported: {imported}\n"
            f"Duplicates: {duplicates}\n"
            f"Unsupported: {unsupported}\n"
            f"Errors: {errors}"
        )

        if cancelled:

            message += "\n\nOperation cancelled."

        self.add_activity(
            "--------------------------------"
        )

        self.add_activity(
            message.replace("\n", " | ")
        )

        self.sources.clear()

        self.queue_list.clear()

        self.update_queue_count()

        QMessageBox.information(
            self,
            "Import Results",
            message
        )

        window = self.window()

        if hasattr(window, "refresh_library_views"):

            window.refresh_library_views()

    # =================================================
    # BUTTON STATES
    # =================================================

    def set_running_state(self, running):

        self.files_button.setEnabled(not running)

        self.folders_button.setEnabled(not running)

        self.remove_button.setEnabled(not running)

        self.clear_button.setEnabled(not running)

        self.start_button.setEnabled(not running)

        self.cancel_button.setEnabled(running)

        self.storage_mode_combo.setEnabled(not running)

        self.browse_storage_button.setEnabled(
            not running
            and self.storage_mode_combo.currentData() == "managed"
        )

    # =================================================
    # SHUTDOWN
    # =================================================

    def shutdown(self):

        if self.worker and self.worker.isRunning():

            self.worker.cancel()

            self.worker.wait()


# =====================================================
# MAIN WINDOW INTEGRATION
# =====================================================

def install_downloads_imports_upgrade():

    from interfaces.main_window import MainWindow

    if getattr(
        MainWindow,
        "_downloads_imports_upgrade_installed",
        False
    ):

        return

    original_create_pages = MainWindow.create_pages

    original_refresh = MainWindow.refresh_library_views

    original_close = MainWindow.closeEvent

    def upgraded_create_pages(self):

        original_create_pages(self)

        old_page = self.imports_page

        self._legacy_imports_page = old_page

        self.imports_page = DownloadsImportsPage(
            self.manager
        )

        self.pages.removeWidget(
            old_page
        )

        self.pages.addWidget(
            self.imports_page
        )

        self.page_names["Downloads & Imports"] = (
            self.imports_page
        )

    def upgraded_refresh(self):

        original_refresh(self)

        if hasattr(self, "imports_page"):

            self.imports_page.update_queue_count()

    def upgraded_close(self, event):

        try:

            if hasattr(self, "imports_page"):

                self.imports_page.shutdown()

        finally:

            original_close(self, event)

    MainWindow.create_pages = upgraded_create_pages

    MainWindow.refresh_library_views = upgraded_refresh

    MainWindow.closeEvent = upgraded_close

    MainWindow._downloads_imports_upgrade_installed = True