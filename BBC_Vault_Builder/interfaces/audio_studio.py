from pathlib import Path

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
    QSplitter
)

from PyQt6.QtCore import Qt, QUrl

from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput


class AudioStudio(QWidget):

    def __init__(self, manager):

        super().__init__()

        self.manager = manager

        self.tracks = []

        self.current_index = -1

        self.user_seeking = False

        self.player = QMediaPlayer(self)

        self.audio_output = QAudioOutput(self)

        self.player.setAudioOutput(self.audio_output)

        self.audio_output.setVolume(0.75)

        self.setup_ui()

        self.connect_signals()

        self.refresh_library()

    # ---------------------------------
    # INTERFACE
    # ---------------------------------

    def setup_ui(self):

        root = QVBoxLayout(self)

        root.setContentsMargins(30, 30, 30, 30)

        root.setSpacing(18)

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

        # LEFT: PLAYLIST

        library_frame = QFrame()

        library_layout = QVBoxLayout(library_frame)

        library_title = QLabel("YOUR LIBRARY")

        library_title.setStyleSheet(
            "color: #a78bfa; font-weight: bold;"
        )

        library_layout.addWidget(library_title)

        self.track_count = QLabel("0 tracks")

        self.track_count.setStyleSheet(
            "color: #858593;"
        )

        library_layout.addWidget(self.track_count)

        self.track_list = QListWidget()

        self.track_list.setSpacing(3)

        library_layout.addWidget(self.track_list)

        splitter.addWidget(library_frame)

        # RIGHT: PLAYER

        player_frame = QFrame()

        player_layout = QVBoxLayout(player_frame)

        player_layout.setContentsMargins(
            25, 25, 25, 25
        )

        player_layout.setSpacing(18)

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

        # PLAYBACK BUTTONS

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

        controls.addSpacing(20)

        controls.addWidget(self.play_button)

        controls.addSpacing(20)

        controls.addWidget(self.next_button)

        player_layout.addLayout(controls)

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

        splitter.setSizes([350, 650])

        root.addWidget(splitter)

    # ---------------------------------
    # SIGNALS
    # ---------------------------------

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

    # ---------------------------------
    # LIBRARY
    # ---------------------------------

    def refresh_library(self):

        self.tracks = list(
            self.manager.get_media("Audio")
        )

        self.track_list.clear()

        for index, track in enumerate(self.tracks):

            item = QListWidgetItem(
                f"♫   {track['title']}"
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                index
            )

            self.track_list.addItem(item)

        self.track_count.setText(
            f"{len(self.tracks)} tracks"
        )

    # ---------------------------------
    # PLAYBACK
    # ---------------------------------

    def play_selected(self, item=None):

        if item is None:

            item = self.track_list.currentItem()

        if item is None:
            return

        index = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.play_track(index)

    def play_track(self, index):

        if not 0 <= index < len(self.tracks):
            return

        track = self.tracks[index]

        file_path = Path(track["file_path"])

        if not file_path.is_file():

            self.track_title.setText(
                "File Not Found"
            )

            self.track_subtitle.setText(
                str(file_path)
            )

            return

        self.current_index = index

        self.track_list.setCurrentRow(index)

        self.track_title.setText(
            track["title"]
        )

        self.track_subtitle.setText(
            file_path.name
        )

        self.player.setSource(
            QUrl.fromLocalFile(str(file_path))
        )

        self.player.play()

    def toggle_playback(self):

        if self.current_index == -1:

            if self.tracks:

                self.play_track(0)

            return

        if self.player.playbackState() == (
            QMediaPlayer.PlaybackState.PlayingState
        ):

            self.player.pause()

        else:

            self.player.play()

    def next_track(self):

        if not self.tracks:
            return

        next_index = (
            self.current_index + 1
        ) % len(self.tracks)

        self.play_track(next_index)

    def previous_track(self):

        if not self.tracks:
            return

        if self.player.position() > 3000:

            self.player.setPosition(0)

            return

        previous_index = (
            self.current_index - 1
        ) % len(self.tracks)

        self.play_track(previous_index)

    # ---------------------------------
    # PLAYBACK EVENTS
    # ---------------------------------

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

            self.next_track()

    # ---------------------------------
    # PROGRESS
    # ---------------------------------

    def start_seeking(self):

        self.user_seeking = True

    def finish_seeking(self):

        position = self.progress.value()

        self.player.setPosition(position)

        self.user_seeking = False

    def update_position(self, position):

        if not self.user_seeking:

            self.progress.setValue(position)

        self.current_time.setText(
            self.format_time(position)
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

        seconds = seconds % 60

        return f"{minutes:02d}:{seconds:02d}"

    # ---------------------------------
    # VOLUME
    # ---------------------------------

    def change_volume(self, value):

        self.audio_output.setVolume(
            value / 100
        )

    # ---------------------------------
    # CLEANUP
    # ---------------------------------

    def stop(self):

        self.player.stop()