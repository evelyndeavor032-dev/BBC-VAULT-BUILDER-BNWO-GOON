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

from PyQt6.QtCore import (
    Qt,
    QUrl,
    QTimer
)

from PyQt6.QtGui import QPixmap

from PyQt6.QtMultimedia import (
    QMediaPlayer,
    QAudioOutput
)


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
        self.restoring_position = False
        self.restore_attempted = False

        self.shuffle_enabled = False
        self.repeat_mode = "Off"

        self.current_playlist_id = None
        self.current_filter = "Library"

        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)

        self.player.setAudioOutput(
            self.audio_output
        )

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

        self.restore_settings()

        self.refresh_library()
        self.refresh_playlists()

        self.restore_last_track()

        self.save_timer = QTimer(self)

        self.save_timer.setInterval(5000)

        self.save_timer.timeout.connect(
            self.save_playback_memory
        )

        self.save_timer.start()

    # =================================
    # USER INTERFACE
    # =================================

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(
            25, 25, 25, 25
        )

        root.setSpacing(15)

        title = QLabel("Audio Studio")

        title.setObjectName("PageTitle")

        root.addWidget(title)

        subtitle = QLabel(
            "Your personal music collection."
        )

        subtitle.setStyleSheet(
            "color: #92929f;"
        )

        root.addWidget(subtitle)

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        # =================================
        # LIBRARY PANEL
        # =================================

        library_frame = QFrame()

        library_layout = QVBoxLayout(
            library_frame
        )

        library_title = QLabel(
            "YOUR MUSIC LIBRARY"
        )

        library_title.setStyleSheet("""
            color: #a78bfa;
            font-weight: bold;
            font-size: 11pt;
        """)

        library_layout.addWidget(library_title)

        self.search = QLineEdit()

        self.search.setPlaceholderText(
            "Search titles, artists or albums..."
        )

        library_layout.addWidget(self.search)

        self.artist_combo = QComboBox()

        self.artist_combo.addItem("All Artists")

        library_layout.addWidget(
            self.artist_combo
        )

        self.album_combo = QComboBox()

        self.album_combo.addItem("All Albums")

        library_layout.addWidget(
            self.album_combo
        )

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

        filter_layout.addWidget(
            self.filter_combo
        )

        filter_layout.addWidget(
            self.sort_combo
        )

        library_layout.addLayout(
            filter_layout
        )

        self.playlist_combo = QComboBox()

        library_layout.addWidget(
            self.playlist_combo
        )

        playlist_buttons = QHBoxLayout()

        self.create_playlist_button = QPushButton(
            "＋ Playlist"
        )

        self.delete_playlist_button = QPushButton(
            "Delete"
        )

        playlist_buttons.addWidget(
            self.create_playlist_button
        )

        playlist_buttons.addWidget(
            self.delete_playlist_button
        )

        library_layout.addLayout(
            playlist_buttons
        )

        playlist_buttons = QHBoxLayout()

        self.add_playlist_button = QPushButton(
            "Add Track"
        )

        self.remove_playlist_button = QPushButton(
            "Remove Track"
        )

        playlist_buttons.addWidget(
            self.add_playlist_button
        )

        playlist_buttons.addWidget(
            self.remove_playlist_button
        )

        library_layout.addLayout(
            playlist_buttons
        )

        self.track_count = QLabel(
            "0 tracks"
        )

        self.track_count.setStyleSheet(
            "color: #858593;"
        )

        library_layout.addWidget(
            self.track_count
        )

        self.track_list = QListWidget()

        self.track_list.setSpacing(3)

        library_layout.addWidget(
            self.track_list
        )

        splitter.addWidget(
            library_frame
        )

        # =================================
        # PLAYER PANEL
        # =================================

        player_frame = QFrame()

        player_layout = QVBoxLayout(
            player_frame
        )

        player_layout.setContentsMargins(
            25, 20, 25, 20
        )

        player_layout.setSpacing(13)

        player_layout.addStretch()

        self.artwork = QLabel("♫")

        self.artwork.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.artwork.setFixedSize(
            250, 250
        )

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
            font-size: 18pt;
            font-weight: bold;
            color: white;
        """)

        player_layout.addWidget(
            self.track_title
        )

        self.track_artist = QLabel(
            "Unknown Artist"
        )

        self.track_artist.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.track_artist.setStyleSheet(
            "color: #b69aff; font-size: 11pt;"
        )

        player_layout.addWidget(
            self.track_artist
        )

        self.track_album = QLabel(
            "Unknown Album"
        )

        self.track_album.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.track_album.setStyleSheet(
            "color: #92929f;"
        )

        player_layout.addWidget(
            self.track_album
        )

        self.favorite_button = QPushButton(
            "☆ Add to Favorites"
        )

        self.favorite_button.setMaximumWidth(
            230
        )

        player_layout.addWidget(
            self.favorite_button,
            alignment=Qt.AlignmentFlag.AlignCenter
        )

        # PROGRESS

        self.progress = QSlider(
            Qt.Orientation.Horizontal
        )

        self.progress.setRange(0, 0)

        player_layout.addWidget(
            self.progress
        )

        time_layout = QHBoxLayout()

        self.current_time = QLabel("00:00")

        self.total_time = QLabel("00:00")

        time_layout.addWidget(
            self.current_time
        )

        time_layout.addStretch()

        time_layout.addWidget(
            self.total_time
        )

        player_layout.addLayout(
            time_layout
        )

        # CONTROLS

        controls = QHBoxLayout()

        controls.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.previous_button = QPushButton("⏮")

        self.previous_button.setFixedSize(
            45, 45
        )

        self.play_button = QPushButton("▶")

        self.play_button.setFixedSize(
            60, 60
        )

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

        self.next_button.setFixedSize(
            45, 45
        )

        controls.addWidget(
            self.previous_button
        )

        controls.addSpacing(15)

        controls.addWidget(
            self.play_button
        )

        controls.addSpacing(15)

        controls.addWidget(
            self.next_button
        )

        player_layout.addLayout(
            controls
        )

        # SHUFFLE AND REPEAT

        modes = QHBoxLayout()

        self.shuffle_button = QPushButton(
            "Shuffle: OFF"
        )

        self.repeat_button = QPushButton(
            "Repeat: OFF"
        )

        modes.addStretch()

        modes.addWidget(
            self.shuffle_button
        )

        modes.addWidget(
            self.repeat_button
        )

        modes.addStretch()

        player_layout.addLayout(
            modes
        )

        # VOLUME

        volume_layout = QHBoxLayout()

        volume_layout.addStretch()

        volume_layout.addWidget(
            QLabel("🔊")
        )

        self.volume_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.volume_slider.setRange(
            0, 100
        )

        self.volume_slider.setMaximumWidth(
            180
        )

        volume_layout.addWidget(
            self.volume_slider
        )

        volume_layout.addStretch()

        player_layout.addLayout(
            volume_layout
        )

        player_layout.addStretch()

        splitter.addWidget(
            player_frame
        )

        splitter.setSizes([
            430, 570
        ])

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

        self.search.textChanged.connect(
            self.refresh_track_list
        )

        self.artist_combo.currentTextChanged.connect(
            self.artist_changed
        )

        self.album_combo.currentTextChanged.connect(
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

    # =================================
    # AUDIO METADATA
    # =================================

    @staticmethod
    def read_tag(audio, names, default="Unknown"):

        if audio is None or not audio.tags:
            return default

        tags = audio.tags

        for name in names:

            try:

                value = tags.get(name)

                if value:

                    if isinstance(value, (list, tuple)):

                        value = value[0]

                    return str(value)

            except Exception:
                continue

        return default

    def get_metadata(self, file_path):

        result = {
            "artist": "Unknown Artist",
            "album": "Unknown Album",
            "title": file_path.stem
        }

        try:

            audio = MutagenFile(
                str(file_path)
            )

            if audio is None:
                return result

            result["title"] = self.read_tag(
                audio,
                ["TIT2", "title", "\xa9nam"],
                file_path.stem
            )

            result["artist"] = self.read_tag(
                audio,
                ["TPE1", "artist", "\xa9ART", "aART"]
            )

            result["album"] = self.read_tag(
                audio,
                ["TALB", "album", "\xa9alb"]
            )

        except Exception:
            pass

        return result

    # =================================
    # LIBRARY
    # =================================

    def refresh_library(self):

        previous_id = (
            self.current_track["id"]
            if self.current_track else None
        )

        self.tracks = []

        for row in self.manager.get_media("Audio"):

            track = dict(row)

            metadata = self.get_metadata(
                Path(track["file_path"])
            )

            track.update(metadata)

            self.tracks.append(track)

        self.refresh_browsing_filters()

        self.refresh_track_list()

        if previous_id is not None:

            self.select_track_in_list(
                previous_id
            )

    def refresh_browsing_filters(self):

        selected_artist = (
            self.artist_combo.currentText()
        )

        artists = sorted({
            track["artist"]
            for track in self.tracks
        }, key=str.lower)

        self.artist_combo.blockSignals(True)

        self.artist_combo.clear()

        self.artist_combo.addItem(
            "All Artists"
        )

        self.artist_combo.addItems(
            artists
        )

        index = self.artist_combo.findText(
            selected_artist
        )

        if index >= 0:
            self.artist_combo.setCurrentIndex(index)

        self.artist_combo.blockSignals(False)

        self.refresh_album_filter()

    def refresh_album_filter(self):

        artist = self.artist_combo.currentText()

        if artist == "All Artists":

            source = self.tracks

        else:

            source = [
                track for track in self.tracks
                if track["artist"] == artist
            ]

        albums = sorted({
            track["album"]
            for track in source
        }, key=str.lower)

        previous = self.album_combo.currentText()

        self.album_combo.blockSignals(True)

        self.album_combo.clear()

        self.album_combo.addItem(
            "All Albums"
        )

        self.album_combo.addItems(
            albums
        )

        index = self.album_combo.findText(
            previous
        )

        if index >= 0:
            self.album_combo.setCurrentIndex(index)

        self.album_combo.blockSignals(False)

    def artist_changed(self):

        self.refresh_album_filter()

        self.refresh_track_list()

    def refresh_track_list(self):

        tracks = list(self.tracks)

        if self.current_playlist_id is not None:

            playlist_ids = {
                track["id"]
                for track in self.database.get_playlist_media(
                    self.current_playlist_id
                )
            }

            tracks = [
                track for track in tracks
                if track["id"] in playlist_ids
            ]

        if self.filter_combo.currentText() == "Favorites":

            tracks = [
                track for track in tracks
                if track["favorite"]
            ]

        artist = self.artist_combo.currentText()

        if artist != "All Artists":

            tracks = [
                track for track in tracks
                if track["artist"] == artist
            ]

        album = self.album_combo.currentText()

        if album != "All Albums":

            tracks = [
                track for track in tracks
                if track["album"] == album
            ]

        search = self.search.text().lower().strip()

        if search:

            tracks = [
                track for track in tracks
                if search in track["title"].lower()
                or search in track["artist"].lower()
                or search in track["album"].lower()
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

            favorite = (
                "★ " if track["favorite"] else ""
            )

            item = QListWidgetItem(
                f"{favorite}{track['title']}\n"
                f"   {track['artist']}  •  {track['album']}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                track["id"]
            )

            self.track_list.addItem(item)

        self.track_count.setText(
            f"{len(tracks)} tracks"
        )

        self.select_track_in_list(
            self.current_track["id"]
            if self.current_track else None
        )

    def select_track_in_list(self, media_id):

        if media_id is None:
            return

        for index in range(self.track_list.count()):

            item = self.track_list.item(index)

            if item.data(
                Qt.ItemDataRole.UserRole
            ) == media_id:

                self.track_list.setCurrentRow(
                    index
                )

                return

    def change_filter(self):

        self.refresh_track_list()

    # =================================
    # PLAYLISTS
    # =================================

    def refresh_playlists(self):

        selected = self.playlist_combo.currentData()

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
            selected
        )

        if index >= 0:

            self.playlist_combo.setCurrentIndex(
                index
            )

        self.playlist_combo.blockSignals(False)

    def change_playlist(self):

        self.current_playlist_id = (
            self.playlist_combo.currentData()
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

        self.database.delete_playlist(
            playlist_id
        )

        self.current_playlist_id = None

        self.refresh_playlists()

        self.refresh_track_list()

    def add_selected_to_playlist(self):

        playlist_id = self.playlist_combo.currentData()

        item = self.track_list.currentItem()

        if playlist_id is None or item is None:

            QMessageBox.information(
                self,
                "Playlist",
                "Select a playlist and a track."
            )

            return

        media_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.database.add_to_playlist(
            playlist_id,
            media_id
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

        self.refresh_track_list()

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

        for index, track in enumerate(
            self.playback_tracks
        ):

            if track["id"] == media_id:

                self.play_track(index)

                return

    def play_track(self, index):

        if not 0 <= index < len(self.playback_tracks):
            return

        track = self.playback_tracks[index]

        file_path = Path(
            track["file_path"]
        )

        if not file_path.is_file():

            QMessageBox.warning(
                self,
                "Missing Audio",
                f"The audio file could not be found:\n\n{file_path}"
            )

            return

        self.save_playback_memory()

        self.current_index = index

        self.current_track = track

        self.track_title.setText(
            track["title"]
        )

        self.track_artist.setText(
            track["artist"]
        )

        self.track_album.setText(
            track["album"]
        )

        self.load_artwork(file_path)

        self.update_favorite_button()

        self.select_track_in_list(
            track["id"]
        )

        self.database.update_last_played(
            track["id"]
        )

        self.database.set_setting(
            "last_audio_track_id",
            track["id"]
        )

        self.database.set_setting(
            "last_audio_position",
            0
        )

        self.restoring_position = False

        self.progress.setValue(0)

        self.current_time.setText("00:00")

        self.player.setSource(
            QUrl.fromLocalFile(
                str(file_path)
            )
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
                index
                for index in range(
                    len(self.playback_tracks)
                )
                if index != self.current_index
            ]

            if not choices:

                next_index = self.current_index

            else:

                next_index = random.choice(
                    choices
                )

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

                previous_index = len(
                    self.playback_tracks
                ) - 1

            else:

                previous_index = 0

        self.play_track(previous_index)

    # =================================
    # SHUFFLE AND REPEAT
    # =================================

    def toggle_shuffle(self):

        self.shuffle_enabled = not self.shuffle_enabled

        self.shuffle_button.setText(
            "Shuffle: " +
            ("ON" if self.shuffle_enabled else "OFF")
        )

        self.database.set_setting(
            "audio_shuffle",
            int(self.shuffle_enabled)
        )

    def toggle_repeat(self):

        modes = ["Off", "All", "One"]

        index = modes.index(
            self.repeat_mode
        )

        self.repeat_mode = modes[
            (index + 1) % len(modes)
        ]

        self.repeat_button.setText(
            f"Repeat: {self.repeat_mode.upper()}"
        )

        self.database.set_setting(
            "audio_repeat",
            self.repeat_mode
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

        self.current_track["favorite"] = int(
            enabled
        )

        for track in self.tracks:

            if track["id"] == media_id:

                track["favorite"] = int(enabled)

        self.update_favorite_button()

        self.refresh_track_list()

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
    # ALBUM ARTWORK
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

            # ID3

            if audio.tags:

                for key in audio.tags.keys():

                    if key.startswith("APIC"):

                        image_data = audio.tags[key].data

                        break

            # FLAC / OGG

            if image_data is None:

                pictures = getattr(
                    audio,
                    "pictures",
                    []
                )

                if pictures:

                    image_data = pictures[0].data

            # MP4

            if image_data is None and audio.tags:

                cover = audio.tags.get("covr")

                if cover:

                    image_data = bytes(
                        cover[0]
                    )

            if not image_data:
                return

            digest = hashlib.sha256(
                str(file_path).encode("utf-8")
            ).hexdigest()

            artwork_path = (
                self.artwork_dir /
                f"{digest}.jpg"
            )

            artwork_path.write_bytes(
                image_data
            )

            pixmap = QPixmap()

            if pixmap.loadFromData(
                image_data
            ):

                self.artwork.setPixmap(
                    pixmap.scaled(
                        250,
                        250,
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
            QMediaPlayer.MediaStatus.LoadedMedia
        ):

            if self.restoring_position:

                position = int(
                    self.database.get_setting(
                        "last_audio_position",
                        0
                    )
                )

                self.player.setPosition(
                    max(0, position)
                )

                self.restoring_position = False

                self.player.pause()

        elif status == (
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

        self.save_playback_memory()

    def update_position(self, position):

        if not self.user_seeking:

            self.progress.setValue(
                position
            )

        self.current_time.setText(
            self.format_time(position)
        )

    def update_duration(self, duration):

        self.progress.setRange(
            0, duration
        )

        self.total_time.setText(
            self.format_time(duration)
        )

    @staticmethod
    def format_time(milliseconds):

        seconds = max(
            0,
            milliseconds // 1000
        )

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

        self.database.set_setting(
            "audio_volume",
            value
        )

    # =================================
    # SESSION RESTORATION
    # =================================

    def restore_settings(self):

        shuffle = self.database.get_setting(
            "audio_shuffle",
            "0"
        )

        self.shuffle_enabled = (
            shuffle == "1"
        )

        self.shuffle_button.setText(
            "Shuffle: " +
            ("ON" if self.shuffle_enabled else "OFF")
        )

        repeat = self.database.get_setting(
            "audio_repeat",
            "Off"
        )

        if repeat not in ("Off", "All", "One"):
            repeat = "Off"

        self.repeat_mode = repeat

        self.repeat_button.setText(
            f"Repeat: {repeat.upper()}"
        )

        volume = int(
            self.database.get_setting(
                "audio_volume",
                75
            )
        )

        volume = max(0, min(100, volume))

        self.volume_slider.setValue(
            volume
        )

        self.audio_output.setVolume(
            volume / 100
        )

    def restore_last_track(self):

        media_id = self.database.get_setting(
            "last_audio_track_id"
        )

        if not media_id:
            return

        try:
            media_id = int(media_id)

        except (TypeError, ValueError):
            return

        for index, track in enumerate(
            self.playback_tracks
        ):

            if track["id"] == media_id:

                self.current_index = index

                self.current_track = track

                self.track_title.setText(
                    track["title"]
                )

                self.track_artist.setText(
                    track["artist"]
                )

                self.track_album.setText(
                    track["album"]
                )

                self.load_artwork(
                    Path(track["file_path"])
                )

                self.update_favorite_button()

                self.select_track_in_list(
                    media_id
                )

                self.restoring_position = True

                self.player.setSource(
                    QUrl.fromLocalFile(
                        track["file_path"]
                    )
                )

                self.player.pause()

                self.track_subtitle = self.track_subtitle if hasattr(
                    self, "track_subtitle"
                ) else None

                return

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

        self.save_timer.stop()

        self.player.stop()