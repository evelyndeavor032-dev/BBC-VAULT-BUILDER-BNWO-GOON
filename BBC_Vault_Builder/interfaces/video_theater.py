import json
from pathlib import Path

from PyQt6.QtCore import Qt, QUrl, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QLineEdit,
    QComboBox,
    QSlider,
    QFileDialog,
    QMessageBox,
    QSplitter,
    QMenu,
)
from PyQt6.QtGui import QKeyEvent

from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget

from core.media_manager import VIDEO_EXTENSIONS


# ==========================================
# MANAGED VIDEO WIDGET
# ==========================================

class ManagedVideoWidget(QVideoWidget):

    close_requested = pyqtSignal()

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_Escape:

            if self.isFullScreen():

                self.setFullScreen(False)
                event.accept()
                return

        super().keyPressEvent(event)

    def closeEvent(self, event):

        if self.isFullScreen():

            self.close_requested.emit()

            event.ignore()
            return

        super().closeEvent(event)


# ==========================================
# VIDEO THEATER
# ==========================================

class VideoTheater(QWidget):

    POSITION_SETTING = "video_playback_positions"
    LAST_VIDEO_SETTING = "video_last_played_id"

    def __init__(self, manager):

        super().__init__()

        self.manager = manager
        self.database = manager.database

        self.current_video = None
        self.current_video_id = None

        self.duration = 0

        self.saved_positions = {}

        self.is_fullscreen = False
        self.is_muted = False

        self.load_saved_positions()

        self.setup_player()
        self.setup_ui()
        self.setup_connections()

        self.refresh_library()

        self.save_timer = QTimer(self)

        self.save_timer.setInterval(3000)

        self.save_timer.timeout.connect(
            self.save_playback_position
        )

        self.save_timer.start()

    # ==========================================
    # PLAYER
    # ==========================================

    def setup_player(self):

        self.player = QMediaPlayer(self)

        self.audio_output = QAudioOutput(self)

        self.player.setAudioOutput(
            self.audio_output
        )

        self.video_widget = ManagedVideoWidget()

        self.player.setVideoOutput(
            self.video_widget
        )

        self.audio_output.setVolume(0.75)

        self.video_widget.close_requested.connect(
            self.handle_fullscreen_close
        )

        self.video_widget.fullScreenChanged.connect(
            self.handle_fullscreen_changed
        )

    # ==========================================
    # USER INTERFACE
    # ==========================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(
            25, 25, 25, 25
        )

        root.setSpacing(15)

        # HEADER

        header = QHBoxLayout()

        title = QLabel("Video Theater")

        title.setStyleSheet(
            "font-size: 24pt; font-weight: bold; color: #FFFFFF;"
        )

        header.addWidget(title)

        header.addStretch()

        self.add_button = QPushButton(
            "＋ Add Videos"
        )

        self.add_button.clicked.connect(
            self.add_videos
        )

        header.addWidget(
            self.add_button
        )

        root.addLayout(header)

        description = QLabel(
            "Your personal video library and integrated media player."
        )

        description.setStyleSheet(
            "color: #B8B4C8;"
        )

        root.addWidget(description)

        # MAIN SPLITTER

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # LIBRARY

        library_panel = QWidget()

        library_layout = QVBoxLayout(
            library_panel
        )

        library_layout.setContentsMargins(
            0, 0, 10, 0
        )

        self.search_input = QLineEdit()

        self.search_input.setPlaceholderText(
            "Search your videos..."
        )

        library_layout.addWidget(
            self.search_input
        )

        filter_layout = QHBoxLayout()

        self.filter_combo = QComboBox()

        self.filter_combo.addItems([
            "All Videos",
            "Favorites"
        ])

        self.sort_combo = QComboBox()

        self.sort_combo.addItems([
            "Recently Added",
            "Title A-Z",
            "Title Z-A",
            "Recently Played",
            "Oldest First"
        ])

        filter_layout.addWidget(
            self.filter_combo
        )

        filter_layout.addWidget(
            self.sort_combo
        )

        library_layout.addLayout(
            filter_layout
        )

        self.video_list = QListWidget()

        self.video_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )

        library_layout.addWidget(
            self.video_list
        )

        self.video_count = QLabel(
            "0 videos"
        )

        self.video_count.setStyleSheet(
            "color: #B8B4C8;"
        )

        library_layout.addWidget(
            self.video_count
        )

        splitter.addWidget(
            library_panel
        )

        # PLAYER PANEL

        player_panel = QWidget()

        player_layout = QVBoxLayout(
            player_panel
        )

        player_layout.setContentsMargins(
            5, 0, 0, 0
        )

        player_layout.setSpacing(12)

        # VIDEO DISPLAY

        self.video_widget.setMinimumHeight(
            300
        )

        self.video_widget.setStyleSheet(
            "background-color: #050507;"
        )

        player_layout.addWidget(
            self.video_widget,
            stretch=1
        )

        # TITLE

        self.current_title = QLabel(
            "Select a video to begin playback"
        )

        self.current_title.setWordWrap(True)

        self.current_title.setStyleSheet(
            "font-size: 13pt; font-weight: bold;"
        )

        player_layout.addWidget(
            self.current_title
        )

        # SEEK BAR

        seek_layout = QHBoxLayout()

        self.current_time = QLabel(
            "00:00"
        )

        self.total_time = QLabel(
            "00:00"
        )

        self.seek_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.seek_slider.setRange(
            0, 0
        )

        seek_layout.addWidget(
            self.current_time
        )

        seek_layout.addWidget(
            self.seek_slider,
            stretch=1
        )

        seek_layout.addWidget(
            self.total_time
        )

        player_layout.addLayout(
            seek_layout
        )

        # CONTROLS

        controls = QHBoxLayout()

        self.previous_button = QPushButton("⏮")

        self.play_button = QPushButton("▶ Play")

        self.stop_button = QPushButton("■ Stop")

        self.next_button = QPushButton("⏭")

        self.favorite_button = QPushButton(
            "☆ Favorite"
        )

        controls.addWidget(
            self.previous_button
        )

        controls.addWidget(
            self.play_button
        )

        controls.addWidget(
            self.stop_button
        )

        controls.addWidget(
            self.next_button
        )

        controls.addWidget(
            self.favorite_button
        )

        player_layout.addLayout(controls)

        # VOLUME

        volume_layout = QHBoxLayout()

        self.mute_button = QPushButton("🔊")

        self.volume_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.volume_slider.setRange(
            0, 100
        )

        self.volume_slider.setValue(
            75
        )

        self.fullscreen_button = QPushButton(
            "⛶ Fullscreen"
        )

        volume_layout.addWidget(
            self.mute_button
        )

        volume_layout.addWidget(
            QLabel("Volume")
        )

        volume_layout.addWidget(
            self.volume_slider
        )

        volume_layout.addWidget(
            self.fullscreen_button
        )

        player_layout.addLayout(
            volume_layout
        )

        # INFORMATION

        self.video_information = QLabel(
            "Video information will appear here."
        )

        self.video_information.setWordWrap(
            True
        )

        self.video_information.setStyleSheet(
            """
            background-color: #1C1C25;
            border: 1px solid #383844;
            border-radius: 8px;
            padding: 12px;
            color: #B8B4C8;
            """
        )

        player_layout.addWidget(
            self.video_information
        )

        splitter.addWidget(
            player_panel
        )

        splitter.setSizes([
            350,
            850
        ])

        root.addWidget(
            splitter,
            stretch=1
        )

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

        self.video_list.itemDoubleClicked.connect(
            self.play_selected_video
        )

        self.video_list.itemClicked.connect(
            self.select_video
        )

        self.video_list.customContextMenuRequested.connect(
            self.show_context_menu
        )

        self.play_button.clicked.connect(
            self.toggle_playback
        )

        self.stop_button.clicked.connect(
            self.stop_playback
        )

        self.previous_button.clicked.connect(
            self.play_previous
        )

        self.next_button.clicked.connect(
            self.play_next
        )

        self.favorite_button.clicked.connect(
            self.toggle_favorite
        )

        self.fullscreen_button.clicked.connect(
            self.toggle_fullscreen
        )

        self.mute_button.clicked.connect(
            self.toggle_mute
        )

        self.volume_slider.valueChanged.connect(
            self.change_volume
        )

        self.seek_slider.sliderMoved.connect(
            self.seek_video
        )

        self.player.positionChanged.connect(
            self.update_position
        )

        self.player.durationChanged.connect(
            self.update_duration
        )

        self.player.playbackStateChanged.connect(
            self.update_play_button
        )

        self.player.mediaStatusChanged.connect(
            self.handle_media_status
        )

        self.player.errorOccurred.connect(
            self.handle_player_error
        )

    # ==========================================
    # LIBRARY
    # ==========================================

    def refresh_library(self):

        search = self.search_input.text().strip().lower()

        favorites_only = (
            self.filter_combo.currentText() == "Favorites"
        )

        videos = list(
            self.manager.get_media("Videos")
        )

        if favorites_only:

            videos = [
                video for video in videos
                if video["favorite"]
            ]

        if search:

            videos = [
                video for video in videos
                if search in video["title"].lower()
                or search in video["file_path"].lower()
            ]

        sort_mode = self.sort_combo.currentText()

        if sort_mode == "Title A-Z":

            videos.sort(
                key=lambda x: x["title"].lower()
            )

        elif sort_mode == "Title Z-A":

            videos.sort(
                key=lambda x: x["title"].lower(),
                reverse=True
            )

        elif sort_mode == "Recently Played":

            videos.sort(
                key=lambda x: str(x["last_played"] or ""),
                reverse=True
            )

        elif sort_mode == "Oldest First":

            videos.sort(
                key=lambda x: str(x["date_added"] or "")
            )

        else:

            videos.sort(
                key=lambda x: str(x["date_added"] or ""),
                reverse=True
            )

        self.video_list.clear()

        for video in videos:

            path = Path(video["file_path"])

            status = "" if path.exists() else "  [Missing file]"

            icon = "★" if video["favorite"] else "▶"

            item = QListWidgetItem(
                f"{icon}  {video['title']}{status}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                dict(video)
            )

            if not path.exists():

                item.setForeground(
                    Qt.GlobalColor.gray
                )

            self.video_list.addItem(item)

        self.video_count.setText(
            f"{len(videos)} videos"
        )

        if self.current_video_id is not None:

            self.update_favorite_button()

    # ==========================================
    # ADD VIDEOS
    # ==========================================

    def add_videos(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Videos",
            "",
            "Video Files (*.mp4 *.mkv *.avi *.mov *.wmv *.webm *.m4v *.mpeg)"
        )

        if not files:
            return

        imported = 0
        skipped = 0
        errors = 0

        for file_name in files:

            try:

                path = Path(file_name)

                if not path.exists():

                    errors += 1
                    continue

                extension = path.suffix.lower()

                if extension not in VIDEO_EXTENSIONS:

                    skipped += 1
                    continue

                data = {
                    "title": path.stem,
                    "file_path": str(path.resolve()),
                    "media_type": "Videos",
                    "extension": extension,
                    "file_size": path.stat().st_size
                }

                if self.database.add_media(data):

                    imported += 1

                else:

                    skipped += 1

            except (OSError, ValueError):

                errors += 1

        self.refresh_library()

        QMessageBox.information(
            self,
            "Video Import",
            (
                "Video import completed.\n\n"
                f"Imported: {imported}\n"
                f"Already in library: {skipped}\n"
                f"Errors: {errors}\n\n"
                "Original video files were not moved or copied."
            )
        )

    # ==========================================
    # SELECT VIDEO
    # ==========================================

    def select_video(self, item):

        video = item.data(
            Qt.ItemDataRole.UserRole
        )

        if not video:
            return

        self.current_video = video

        self.current_video_id = video["id"]

        self.current_title.setText(
            video["title"]
        )

        path = Path(video["file_path"])

        self.video_information.setText(
            f"Title: {video['title']}\n"
            f"File: {path}\n"
            f"Format: {video['extension']}\n"
            f"Size: {self.format_size(video['file_size'])}\n"
            f"Added: {video['date_added']}\n"
            f"Last played: {video['last_played'] or 'Never'}"
        )

        self.update_favorite_button()

    # ==========================================
    # PLAYBACK
    # ==========================================

    def play_selected_video(self, item=None):

        if item is not None:

            self.select_video(item)

        if not self.current_video:
            return

        path = Path(
            self.current_video["file_path"]
        )

        if not path.exists():

            QMessageBox.warning(
                self,
                "Missing Video",
                f"The video file could not be found:\n\n{path}"
            )

            return

        self.save_playback_position()

        self.current_video_id = self.current_video["id"]

        self.database.update_last_played(
            self.current_video_id
        )

        self.player.setSource(
            QUrl.fromLocalFile(str(path))
        )

        self.player.play()

        self.database.set_setting(
            self.LAST_VIDEO_SETTING,
            str(self.current_video_id)
        )

        self.current_title.setText(
            self.current_video["title"]
        )

    def toggle_playback(self):

        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:

            self.player.pause()

        else:

            if self.player.source().isEmpty():

                self.play_selected_video()

            else:

                self.player.play()

    def stop_playback(self):

        self.save_playback_position()

        # Stop playback and unload the media source.
        self.player.stop()

        self.player.setSource(
            QUrl()
        )

        self.seek_slider.setValue(0)

        self.current_time.setText(
            "00:00"
        )

        self.total_time.setText(
            "00:00"
        )

        self.duration = 0

    def play_previous(self):

        index = self.video_list.currentRow()

        if index > 0:

            self.video_list.setCurrentRow(
                index - 1
            )

            self.play_selected_video(
                self.video_list.currentItem()
            )

    def play_next(self):

        index = self.video_list.currentRow()

        if index < self.video_list.count() - 1:

            self.video_list.setCurrentRow(
                index + 1
            )

            self.play_selected_video(
                self.video_list.currentItem()
            )

    # ==========================================
    # SEEK AND TIMING
    # ==========================================

    def seek_video(self, position):

        self.player.setPosition(position)

    def update_position(self, position):

        if not self.seek_slider.isSliderDown():

            self.seek_slider.setValue(position)

        self.current_time.setText(
            self.format_time(position)
        )

    def update_duration(self, duration):

        self.duration = duration

        self.seek_slider.setRange(
            0,
            duration
        )

        self.total_time.setText(
            self.format_time(duration)
        )

    def update_play_button(self, state):

        if state == QMediaPlayer.PlaybackState.PlayingState:

            self.play_button.setText("⏸ Pause")

        else:

            self.play_button.setText("▶ Play")

    def format_time(self, milliseconds):

        seconds = max(
            0,
            int(milliseconds / 1000)
        )

        hours = seconds // 3600

        minutes = (seconds % 3600) // 60

        remaining = seconds % 60

        if hours:

            return (
                f"{hours:02d}:"
                f"{minutes:02d}:"
                f"{remaining:02d}"
            )

        return (
            f"{minutes:02d}:"
            f"{remaining:02d}"
        )

    def format_size(self, size):

        size = float(size or 0)

        units = [
            "B", "KB", "MB", "GB", "TB"
        ]

        for unit in units:

            if size < 1024:

                return f"{size:.2f} {unit}"

            size /= 1024

        return f"{size:.2f} PB"

    # ==========================================
    # VOLUME
    # ==========================================

    def change_volume(self, value):

        self.audio_output.setVolume(
            value / 100
        )

    def toggle_mute(self):

        self.is_muted = not self.is_muted

        self.audio_output.setMuted(
            self.is_muted
        )

        self.mute_button.setText(
            "🔇" if self.is_muted else "🔊"
        )

    # ==========================================
    # FAVORITES
    # ==========================================

    def toggle_favorite(self):

        if not self.current_video:
            return

        new_state = not bool(
            self.current_video["favorite"]
        )

        self.database.set_favorite(
            self.current_video_id,
            new_state
        )

        self.current_video["favorite"] = int(
            new_state
        )

        self.update_favorite_button()

        self.refresh_library()

    def update_favorite_button(self):

        if not self.current_video:
            return

        if self.current_video["favorite"]:

            self.favorite_button.setText(
                "★ Favorited"
            )

        else:

            self.favorite_button.setText(
                "☆ Favorite"
            )

    # ==========================================
    # FULLSCREEN - FIXED
    # ==========================================

    def toggle_fullscreen(self):

        self.video_widget.setFullScreen(
            not self.video_widget.isFullScreen()
        )

    def handle_fullscreen_changed(self, enabled):

        self.is_fullscreen = enabled

        if enabled:

            self.fullscreen_button.setText(
                "⛶ Exit Fullscreen"
            )

        else:

            self.fullscreen_button.setText(
                "⛶ Fullscreen"
            )

    def handle_fullscreen_close(self):

        # Closing the fullscreen video window stops
        # both the picture and audio.

        self.stop_playback()

        self.video_widget.setFullScreen(False)

    # ==========================================
    # CONTEXT MENU
    # ==========================================

    def show_context_menu(self, position):

        item = self.video_list.itemAt(position)

        if item is None:
            return

        self.select_video(item)

        menu = QMenu(self)

        play_action = menu.addAction(
            "Play Video"
        )

        favorite_action = menu.addAction(
            "Toggle Favorite"
        )

        menu.addSeparator()

        remove_action = menu.addAction(
            "Remove from Library"
        )

        action = menu.exec(
            self.video_list.mapToGlobal(position)
        )

        if action == play_action:

            self.play_selected_video(item)

        elif action == favorite_action:

            self.toggle_favorite()

        elif action == remove_action:

            self.remove_from_library()

    # ==========================================
    # REMOVE FROM LIBRARY
    # ==========================================

    def remove_from_library(self):

        if not self.current_video:
            return

        answer = QMessageBox.question(
            self,
            "Remove Video",
            (
                "Remove this video from your library?\n\n"
                "The original file on your computer "
                "will NOT be deleted."
            ),
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        media_id = self.current_video_id

        if media_id == self.current_video_id:

            self.stop_playback()

        connection = self.database.connection

        try:

            connection.execute(
                "DELETE FROM collection_items WHERE media_id = ?",
                (media_id,)
            )

            connection.execute(
                "DELETE FROM playlist_items WHERE media_id = ?",
                (media_id,)
            )

            connection.execute(
                "DELETE FROM media WHERE id = ?",
                (media_id,)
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

        self.saved_positions.pop(
            str(media_id),
            None
        )

        self.save_positions_to_database()

        self.current_video = None
        self.current_video_id = None

        self.current_title.setText(
            "Select a video to begin playback"
        )

        self.video_information.setText(
            "Video information will appear here."
        )

        self.refresh_library()

    # ==========================================
    # PLAYBACK POSITION MEMORY
    # ==========================================

    def load_saved_positions(self):

        raw = self.database.get_setting(
            self.POSITION_SETTING,
            "{}"
        )

        try:

            self.saved_positions = json.loads(raw)

            if not isinstance(
                self.saved_positions,
                dict
            ):

                self.saved_positions = {}

        except (ValueError, TypeError):

            self.saved_positions = {}

    def save_positions_to_database(self):

        self.database.set_setting(
            self.POSITION_SETTING,
            json.dumps(self.saved_positions)
        )

    def save_playback_position(self):

        if self.current_video_id is None:
            return

        position = self.player.position()

        if position > 0:

            self.saved_positions[
                str(self.current_video_id)
            ] = position

        self.save_positions_to_database()

    def handle_media_status(self, status):

        if status == QMediaPlayer.MediaStatus.LoadedMedia:

            if self.current_video_id is None:
                return

            saved = self.saved_positions.get(
                str(self.current_video_id),
                0
            )

            if saved > 0:

                self.player.setPosition(
                    int(saved)
                )

    # ==========================================
    # PLAYER ERRORS
    # ==========================================

    def handle_player_error(self, error, error_string):

        if error == QMediaPlayer.Error.NoError:
            return

        QMessageBox.warning(
            self,
            "Playback Error",
            (
                "The video could not be played.\n\n"
                f"{error_string}"
            )
        )

    # ==========================================
    # SHUTDOWN
    # ==========================================

    def stop(self):

        self.save_playback_position()

        if hasattr(self, "save_timer"):

            self.save_timer.stop()

        # Ensure fullscreen is exited before shutdown.

        if self.video_widget.isFullScreen():

            self.video_widget.setFullScreen(False)

        # Stop playback and release the media source.

        self.player.stop()

        self.player.setSource(
            QUrl()
        )

        self.audio_output.setMuted(True)


# ==========================================
# MAIN WINDOW INTEGRATION
# ==========================================

def install_video_theater_upgrade():

    from interfaces.main_window import MainWindow

    if getattr(
        MainWindow,
        "_video_theater_upgrade_installed",
        False
    ):

        return

    original_create_pages = MainWindow.create_pages

    original_refresh = MainWindow.refresh_library_views

    original_close = MainWindow.closeEvent

    def upgraded_create_pages(self):

        original_create_pages(self)

        old_page = self.video_page

        self._legacy_video_page = old_page

        self.video_page = VideoTheater(
            self.manager
        )

        self.pages.removeWidget(
            old_page
        )

        self.pages.addWidget(
            self.video_page
        )

        self.page_names["Video Theater"] = (
            self.video_page
        )

    def upgraded_refresh(self):

        original_refresh(self)

        self.video_page.refresh_library()

    def upgraded_close(self, event):

        try:

            self.video_page.stop()

        finally:

            original_close(self, event)

    MainWindow.create_pages = upgraded_create_pages

    MainWindow.refresh_library_views = upgraded_refresh

    MainWindow.closeEvent = upgraded_close

    MainWindow._video_theater_upgrade_installed = True