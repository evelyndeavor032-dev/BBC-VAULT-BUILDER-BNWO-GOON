import random
import hashlib

from pathlib import Path

from mutagen import File as MutagenFile

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QSlider,
    QFrame,
    QSplitter,
    QLineEdit,
    QComboBox,
    QInputDialog,
    QMessageBox
)

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QPixmap

from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput


class AudioStudio(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager
        self.database = manager.database

        self.tracks = []
        self.playback_tracks = []

        self.current_index = -1
        self.current_track = None

        self.user_seeking = False
        self.shuffle_enabled = False
        self.repeat_mode = "Off"

        self.current_playlist_id = None
        self.current_filter = "Library"

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)

        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.75)

        self.artwork_dir = (
            Path(__file__).resolve().parent.parent
            / "media"
            / "Artwork"
        )

        self.artwork_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.setup_ui()
        self.connect_signals()

        self.refresh_library()
        self.refresh_playlists()

    # =================================
    # INTERFACE
    # =================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(30, 30, 30, 30)
        root.setSpacing(15)

        title = QLabel("Audio Studio")
        title.setObjectName("PageTitle")

        root.addWidget(title)

        subtitle = QLabel(
            "Your personal audio collection."
        )

        subtitle.setStyleSheet(
            "color: #92929f;"
        )

        root.addWidget(subtitle)

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # LEFT PANEL

        library_frame = QFrame()
        library_layout = QVBoxLayout(library_frame)

        library_title = QLabel("YOUR MUSIC")

        library_title.setStyleSheet(
            "color: #a78bfa; font-weight: bold;"
        )

        library_layout.addWidget(library_title)

        self.search = QLineEdit()

        self.search.setPlaceholderText(
            "Search your audio library..."
        )

        library_layout.addWidget(self.search)

        filter_layout = QHBoxLayout()

        self.filter_combo = QComboBox()

        self.filter_combo.addItems([
            "Library",
            "Favorites"
        ])

        self.sort_combo = QComboBox()

        self.sort_combo.addItems([
            "Recently Added",
            "Title A-Z",
            "Title Z-A",
            "Largest First",
            "Smallest First"
        ])

        filter_layout.addWidget(self.filter_combo)
        filter_layout.addWidget(self.sort_combo)

        library_layout.addLayout(filter_layout)

        self.playlist_combo = QComboBox()

        library_layout.addWidget(self.playlist_combo)

        playlist_buttons = QHBoxLayout()

        self.create_playlist_button = QPushButton(
            "＋ Playlist"
        )

        self.delete_playlist_button = QPushButton(
            "Delete"
        )

        self.add_playlist_button = QPushButton(
            "Add Track"
        )

        self.remove_playlist_button = QPushButton(
            "Remove Track"
        )

        playlist_buttons.addWidget(
            self.create_playlist_button
        )

        playlist_buttons.addWidget(
            self.delete_playlist_button
        )

        library_layout.addLayout(playlist_buttons)

        playlist_buttons2 = QHBoxLayout()

        playlist_buttons2.addWidget(
            self.add_playlist_button
        )

        playlist_buttons2.addWidget(
            self.remove_playlist_button
        )

        library_layout.addLayout(playlist_buttons2)

        self.track_count = QLabel("0 tracks")

        self.track_count.setStyleSheet(
            "color: #858593;"
        )

        library_layout.addWidget(self.track_count)

        self.track_list = QListWidget()

        self.track_list.setSpacing(3)

        library_layout.addWidget(self.track_list)

        splitter.addWidget(library_frame)

        # RIGHT PANEL

        player_frame = QFrame()

        player_layout = QVBoxLayout(player_frame)

        player_layout.setContentsMargins(
            25, 25, 25, 25
        )

        player_layout.setSpacing(15)

        player_layout.addStretch()

        self.artwork = QLabel("♫")

        self.artwork.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.artwork.setFixedSize(240, 240)

        self.artwork.setStyleSheet("""
            background-color: #25212f;
            border: 1px solid #493765;
            border-radius: 18px;
            font-size: 90pt;
            color: #a78bfa;
        """)

        player_layout.addWidget(
            self.artwork,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        self.track_title = QLabel(
            "Nothing Playing"
        )

        self.track_title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.track_title.setWordWrap(True)

        self.track_title.setStyleSheet("""
            font-size: 17pt;
            font-weight: bold;
            color: white;
        """)

        player_layout.addWidget(self.track_title)

        self.track_subtitle = QLabel(
            "Select a track from your library"
        )

        self.track_subtitle.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.track_subtitle.setStyleSheet(
            "color: #92929f;"
        )

        player_layout.addWidget(self.track_subtitle)

        self.favorite_button = QPushButton(
            "☆ Add to Favorites"
        )

        self.favorite_button.setMaximumWidth(220)

        player_layout.addWidget(
            self.favorite_button,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        # PROGRESS

        self.progress = QSlider(
            Qt.Orientation.Horizontal
        )

        self.progress.setRange(0, 0)

        player_layout.addWidget(self.progress)

        time_layout = QHBoxLayout()

        self.current_time = QLabel("00:00")
        self.total_time = QLabel("00:00")

        time_layout.addWidget(self.current_time)
        time_layout.addStretch()
        time_layout.addWidget(self.total_time)

        player_layout.addLayout(time_layout)

        # PLAYBACK CONTROLS

        controls = QHBoxLayout()

        controls.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.previous_button = QPushButton("⏮")
        self.previous_button.setFixedSize(45, 45)

        self.play_button = QPushButton("▶")
        self.play_button.setFixedSize(60, 60)

        self.play_button.setStyleSheet("""
            QPushButton {
                background-color: #713bd1;
                border-radius: 30px;
                font-size: 18pt;
                color: white;
            }

            QPushButton:hover {
                background-color: #8754e8;
            }
        """)

        self.next_button = QPushButton("⏭")
        self.next_button.setFixedSize(45, 45)

        controls.addWidget(self.previous_button)
        controls.addSpacing(15)
        controls.addWidget(self.play_button)
        controls.addSpacing(15)
        controls.addWidget(self.next_button)

        player_layout.addLayout(controls)

        # SHUFFLE / REPEAT

        modes = QHBoxLayout()

        self.shuffle_button = QPushButton(
            "Shuffle: OFF"
        )

        self.repeat_button = QPushButton(
            "Repeat: OFF"
        )

        modes.addStretch()
        modes.addWidget(self.shuffle_button)
        modes.addWidget(self.repeat_button)
        modes.addStretch()

        player_layout.addLayout(modes)

        # VOLUME

        volume_layout = QHBoxLayout()

        volume_icon = QLabel("🔊")

        self.volume_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(75)
        self.volume_slider.setMaximumWidth(180)

        volume_layout.addStretch()
        volume_layout.addWidget(volume_icon)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addStretch()

        player_layout.addLayout(volume_layout)

        player_layout.addStretch()

        splitter.addWidget(player_frame)
        splitter.setSizes([420, 580])

        root.addWidget(splitter)

    # =================================
    # SIGNALS
    # =================================

    def connect_signals(self):

        self.play_button.clicked.connect(
            self.toggle_playback
        )

        self.previous_button.clicked.connect(
            self.previous_track
        )

        self.next_button.clicked.connect(
            self.next_track
        )

        self.track_list.itemDoubleClicked.connect(
            self.play_selected
        )

        self.volume_slider.valueChanged.connect(
            self.change_volume
        )

        self.progress.sliderPressed.connect(
            self.start_seeking
        )

        self.progress.sliderReleased.connect(
            self.finish_seeking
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

        self.search.textChanged.connect(
            self.refresh_track_list
        )

        self.filter_combo.currentTextChanged.connect(
            self.change_filter
        )

        self.sort_combo.currentTextChanged.connect(
            self.refresh_track_list
        )

        self.playlist_combo.currentIndexChanged.connect(
            self.change_playlist
        )

        self.create_playlist_button.clicked.connect(
            self.create_playlist
        )

        self.delete_playlist_button.clicked.connect(
            self.delete_playlist
        )

        self.add_playlist_button.clicked.connect(
            self.add_selected_to_playlist
        )

        self.remove_playlist_button.clicked.connect(
            self.remove_selected_from_playlist
        )

        self.favorite_button.clicked.connect(
            self.toggle_favorite
        )

        self.shuffle_button.clicked.connect(
            self.toggle_shuffle
        )

        self.repeat_button.clicked.connect(
            self.toggle_repeat
        )

    # =================================
    # LIBRARY
    # =================================

    def refresh_library(self):

        self.tracks = list(
            self.manager.get_media("Audio")
        )

        self.refresh_track_list()

    def refresh_track_list(self):

        search_text = self.search.text().lower()

        tracks = list(self.tracks)

        if self.current_filter == "Favorites":

            tracks = [
                track for track in tracks
                if track["favorite"]
            ]

        if search_text:

            tracks = [
                track for track in tracks
                if search_text in track["title"].lower()
            ]

        sort_mode = self.sort_combo.currentText()

        if sort_mode == "Title A-Z":

            tracks.sort(
                key=lambda x: x["title"].lower()
            )

        elif sort_mode == "Title Z-A":

            tracks.sort(
                key=lambda x: x["title"].lower(),
                reverse=True
            )

        elif sort_mode == "Largest First":

            tracks.sort(
                key=lambda x: x["file_size"],
                reverse=True
            )

        elif sort_mode == "Smallest First":

            tracks.sort(
                key=lambda x: x["file_size"]
            )

        else:

            tracks.sort(
                key=lambda x: x["date_added"],
                reverse=True
            )

        self.playback_tracks = tracks

        self.track_list.clear()

        for track in tracks:

            favorite = "★ " if track["favorite"] else ""

            item = QListWidgetItem(
                f"{favorite}♫   {track['title']}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                track["id"]
            )

            self.track_list.addItem(item)

        self.track_count.setText(
            f"{len(tracks)} tracks"
        )

    def change_filter(self, value):

        self.current_filter = value

        self.refresh_track_list()

    # =================================
    # PLAYLISTS
    # =================================

    def refresh_playlists(self):

        current_id = self.playlist_combo.currentData()

        self.playlist_combo.blockSignals(True)

        self.playlist_combo.clear()

        self.playlist_combo.addItem(
            "All Audio",
            None
        )

        for playlist in self.database.get_playlists():

            self.playlist_combo.addItem(
                playlist["name"],
                playlist["id"]
            )

        index = self.playlist_combo.findData(
            current_id
        )

        if index >= 0:

            self.playlist_combo.setCurrentIndex(index)

        self.playlist_combo.blockSignals(False)

    def change_playlist(self, index):

        playlist_id = self.playlist_combo.currentData()

        self.current_playlist_id = playlist_id

        if playlist_id is None:

            self.refresh_library()

        else:

            self.tracks = list(
                self.database.get_playlist_media(
                    playlist_id
                )
            )

            self.refresh_track_list()

    def create_playlist(self):

        name, accepted = QInputDialog.getText(
            self,
            "Create Playlist",
            "Playlist name:"
        )

        if not accepted or not name.strip():
            return

        self.database.create_playlist(
            name.strip()
        )

        self.refresh_playlists()

    def delete_playlist(self):

        playlist_id = self.playlist_combo.currentData()

        if playlist_id is None:

            QMessageBox.information(
                self,
                "Playlist",
                "Select a playlist first."
            )

            return

        answer = QMessageBox.question(
            self,
            "Delete Playlist",
            "Delete this playlist?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.database.delete_playlist(playlist_id)

        self.current_playlist_id = None

        self.refresh_playlists()
        self.refresh_library()

    def add_selected_to_playlist(self):

        playlist_id = self.playlist_combo.currentData()

        if playlist_id is None:

            QMessageBox.information(
                self,
                "Playlist",
                "Select a playlist first."
            )

            return

        item = self.track_list.currentItem()

        if item is None:
            return

        media_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.database.add_to_playlist(
            playlist_id,
            media_id
        )

        QMessageBox.information(
            self,
            "Playlist",
            "Track added to playlist."
        )

    def remove_selected_from_playlist(self):

        playlist_id = self.playlist_combo.currentData()

        item = self.track_list.currentItem()

        if playlist_id is None or item is None:
            return

        media_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.database.remove_from_playlist(
            playlist_id,
            media_id
        )

        self.change_playlist(
            self.playlist_combo.currentIndex()
        )

    # =================================
    # PLAYBACK
    # =================================

    def play_selected(self, item=None):

        if item is None:

            item = self.track_list.currentItem()

        if item is None:
            return

        media_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        for index, track in enumerate(self.playback_tracks):

            if track["id"] == media_id:

                self.play_track(index)
                return

    def play_track(self, index):

        if not 0 <= index < len(self.playback_tracks):
            return

        self.save_playback_memory()

        track = self.playback_tracks[index]

        file_path = Path(track["file_path"])

        if not file_path.is_file():

            self.track_title.setText("File Not Found")

            self.track_subtitle.setText(
                str(file_path)
            )

            return

        self.current_index = index
        self.current_track = track

        self.track_list.setCurrentRow(
            next(
                (
                    i for i in range(self.track_list.count())
                    if self.track_list.item(i).data(
                        Qt.ItemDataRole.UserRole
                    ) == track["id"]
                ),
                -1
            )
        )

        self.track_title.setText(
            track["title"]
        )

        self.track_subtitle.setText(
            file_path.name
        )

        self.update_favorite_button()

        self.load_artwork(file_path)

        self.database.update_last_played(
            track["id"]
        )

        self.database.set_setting(
            "last_audio_track_id",
            track["id"]
        )

        self.player.setSource(
            QUrl.fromLocalFile(str(file_path))
        )

        self.player.play()

    def toggle_playback(self):

        if self.current_index == -1:

            if self.playback_tracks:

                self.play_track(0)

            return

        if self.player.playbackState() == (
            QMediaPlayer.PlaybackState.PlayingState
        ):

            self.player.pause()

        else:

            self.player.play()

    def next_track(self):

        if not self.playback_tracks:
            return

        if self.shuffle_enabled:

            choices = [
                i for i in range(len(self.playback_tracks))
                if i != self.current_index
            ]

            if not choices:

                next_index = self.current_index

            else:

                next_index = random.choice(choices)

        else:

            next_index = self.current_index + 1

            if next_index >= len(self.playback_tracks):

                if self.repeat_mode == "All":

                    next_index = 0

                else:

                    return

        self.play_track(next_index)

    def previous_track(self):

        if not self.playback_tracks:
            return

        if self.player.position() > 3000:

            self.player.setPosition(0)

            return

        previous_index = self.current_index - 1

        if previous_index < 0:

            if self.repeat_mode == "All":

                previous_index = len(self.playback_tracks) - 1

            else:

                previous_index = 0

        self.play_track(previous_index)

    # =================================
    # SHUFFLE / REPEAT
    # =================================

    def toggle_shuffle(self):

        self.shuffle_enabled = not self.shuffle_enabled

        state = "ON" if self.shuffle_enabled else "OFF"

        self.shuffle_button.setText(
            f"Shuffle: {state}"
        )

    def toggle_repeat(self):

        modes = ["Off", "All", "One"]

        index = modes.index(self.repeat_mode)

        self.repeat_mode = modes[
            (index + 1) % len(modes)
        ]

        self.repeat_button.setText(
            f"Repeat: {self.repeat_mode.upper()}"
        )

    # =================================
    # FAVORITES
    # =================================

    def toggle_favorite(self):

        if self.current_track is None:
            return

        media_id = self.current_track["id"]

        enabled = not bool(
            self.current_track["favorite"]
        )

        self.database.set_favorite(
            media_id,
            enabled
        )

        self.current_track = dict(
            self.current_track
        )

        self.current_track["favorite"] = int(enabled)

        self.refresh_library()

        self.update_favorite_button()

    def update_favorite_button(self):

        if self.current_track is None:
            return

        if self.current_track["favorite"]:

            self.favorite_button.setText(
                "★ Remove from Favorites"
            )

        else:

            self.favorite_button.setText(
                "☆ Add to Favorites"
            )

    # =================================
    # ARTWORK
    # =================================

    def load_artwork(self, file_path):

        self.artwork.setPixmap(QPixmap())
        self.artwork.setText("♫")

        try:

            audio = MutagenFile(
                str(file_path)
            )

            if audio is None:
                return

            image_data = None

            # ID3 artwork

            if audio.tags:

                for key in audio.tags.keys():

                    if key.startswith("APIC"):

                        image_data = audio.tags[key].data
                        break

            # FLAC / Ogg artwork

            if image_data is None:

                pictures = getattr(
                    audio,
                    "pictures",
                    []
                )

                if pictures:

                    image_data = pictures[0].data

            # MP4 artwork

            if image_data is None and audio.tags:

                covr = audio.tags.get("covr")

                if covr:

                    image_data = bytes(covr[0])

            if not image_data:
                return

            digest = hashlib.sha256(
                str(file_path).encode("utf-8")
            ).hexdigest()

            artwork_path = (
                self.artwork_dir / f"{digest}.jpg"
            )

            artwork_path.write_bytes(image_data)

            pixmap = QPixmap()

            if pixmap.loadFromData(image_data):

                self.artwork.setPixmap(
                    pixmap.scaled(
                        240,
                        240,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                )

                self.artwork.setText("")

        except Exception:
            pass

    # =================================
    # PLAYBACK EVENTS
    # =================================

    def update_play_button(self, state):

        if state == (
            QMediaPlayer.PlaybackState.PlayingState
        ):

            self.play_button.setText("Ⅱ")

        else:

            self.play_button.setText("▶")

    def handle_media_status(self, status):

        if status == (
            QMediaPlayer.MediaStatus.EndOfMedia
        ):

            if self.repeat_mode == "One":

                self.player.setPosition(0)
                self.player.play()

            else:

                self.next_track()

    # =================================
    # PROGRESS
    # =================================

    def start_seeking(self):

        self.user_seeking = True

    def finish_seeking(self):

        self.player.setPosition(
            self.progress.value()
        )

        self.user_seeking = False

    def update_position(self, position):

        if not self.user_seeking:

            self.progress.setValue(position)

        self.current_time.setText(
            self.format_time(position)
        )

        self.database.set_setting(
            "last_audio_position",
            position
        )

    def update_duration(self, duration):

        self.progress.setRange(0, duration)

        self.total_time.setText(
            self.format_time(duration)
        )

    @staticmethod
    def format_time(milliseconds):

        seconds = max(0, milliseconds // 1000)

        minutes = seconds // 60

        seconds %= 60

        return f"{minutes:02d}:{seconds:02d}"

    # =================================
    # VOLUME
    # =================================

    def change_volume(self, value):

        self.audio_output.setVolume(
            value / 100
        )

    # =================================
    # PLAYBACK MEMORY
    # =================================

    def save_playback_memory(self):

        if self.current_track is None:
            return

        self.database.set_setting(
            "last_audio_track_id",
            self.current_track["id"]
        )

        self.database.set_setting(
            "last_audio_position",
            self.player.position()
        )

    # =================================
    # CLEANUP
    # =================================

    def stop(self):

        self.save_playback_memory()

        self.player.stop()