from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QDialogButtonBox,
    QMessageBox,
    QAbstractItemView,
    QPushButton
)

from PyQt6.QtCore import Qt


class AddTracksDialog(QDialog):

    def __init__(self, parent, tracks, existing_ids):

        super().__init__(parent)

        self.setWindowTitle("Add Tracks to Playlist")
        self.setMinimumSize(550, 600)

        self.tracks = list(tracks)
        self.existing_ids = set(existing_ids)

        self.setup_ui()
        self.populate_tracks()

    def setup_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("Select Audio Tracks")

        title.setStyleSheet("""
            font-size: 17pt;
            font-weight: bold;
            color: #B69AFF;
        """)

        layout.addWidget(title)

        description = QLabel(
            "Choose one or multiple audio files to add "
            "to your selected playlist."
        )

        description.setWordWrap(True)

        layout.addWidget(description)

        self.search = QLineEdit()

        self.search.setPlaceholderText(
            "Search titles or filenames..."
        )

        layout.addWidget(self.search)

        self.track_list = QListWidget()

        self.track_list.setSelectionMode(
            QAbstractItemView.SelectionMode.MultiSelection
        )

        self.track_list.setAlternatingRowColors(True)

        layout.addWidget(self.track_list)

        self.count_label = QLabel("0 tracks selected")

        layout.addWidget(self.count_label)

        selection_buttons = QHBoxLayout()

        select_all = QPushButton("Select All")

        select_none = QPushButton("Clear Selection")

        selection_buttons.addWidget(select_all)
        selection_buttons.addWidget(select_none)

        layout.addLayout(selection_buttons)

        select_all.clicked.connect(
            self.select_all_visible
        )

        select_none.clicked.connect(
            self.track_list.clearSelection
        )

        self.search.textChanged.connect(
            self.filter_tracks
        )

        self.track_list.itemSelectionChanged.connect(
            self.update_selection_count
        )

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        add_button = buttons.button(
            QDialogButtonBox.StandardButton.Ok
        )

        add_button.setText("Add Selected")

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def populate_tracks(self):

        self.track_list.clear()

        for track in self.tracks:

            media_id = int(track["id"])

            title = track["title"]

            file_path = track["file_path"]

            filename = file_path.replace("\\", "/").split("/")[-1]

            if media_id in self.existing_ids:

                label = f"✓ {title}  — Already in playlist"

            else:

                label = f"♫ {title}  — {filename}"

            item = QListWidgetItem(label)

            item.setData(
                Qt.ItemDataRole.UserRole,
                media_id
            )

            self.track_list.addItem(item)

        self.update_selection_count()

    def filter_tracks(self, text):

        query = text.strip().casefold()

        for index in range(self.track_list.count()):

            item = self.track_list.item(index)

            track_id = item.data(
                Qt.ItemDataRole.UserRole
            )

            track = next(
                (
                    t for t in self.tracks
                    if int(t["id"]) == track_id
                ),
                None
            )

            if track is None:
                item.setHidden(True)
                continue

            searchable = (
                str(track["title"]) + " "
                + str(track["file_path"])
            ).casefold()

            item.setHidden(
                query not in searchable
            )

    def select_all_visible(self):

        for index in range(self.track_list.count()):

            item = self.track_list.item(index)

            if not item.isHidden():

                item.setSelected(True)

    def update_selection_count(self):

        count = len(
            self.track_list.selectedItems()
        )

        self.count_label.setText(
            f"{count} tracks selected"
        )

    def selected_media_ids(self):

        return [
            int(
                item.data(
                    Qt.ItemDataRole.UserRole
                )
            )
            for item in self.track_list.selectedItems()
        ]


def create_playlist(self):

    name, accepted = self.__class__._playlist_upgrade_input(
        self
    )

    if not accepted or not name.strip():
        return

    name = name.strip()

    try:

        new_id = self.database.create_playlist(name)

        self.refresh_playlists()

        index = self.playlist_combo.findData(new_id)

        if index >= 0:

            self.playlist_combo.setCurrentIndex(index)

            self.current_playlist_id = new_id

            self.refresh_track_list()

        QMessageBox.information(
            self,
            "Playlist Created",
            f"Playlist '{name}' was created successfully."
        )

    except Exception as error:

        QMessageBox.critical(
            self,
            "Playlist Error",
            f"Could not create playlist:\n\n{error}"
        )


def add_selected_to_playlist(self):

    playlist_id = self.playlist_combo.currentData()

    # Recover the selected playlist if the combo's
    # visible selection and stored item data disagree.

    if playlist_id is None:

        visible_name = self.playlist_combo.currentText()

        if visible_name and visible_name != "All Audio":

            for playlist in self.database.get_playlists():

                if playlist["name"].casefold() == visible_name.casefold():

                    index = self.playlist_combo.findData(
                        playlist["id"]
                    )

                    if index >= 0:

                        self.playlist_combo.setCurrentIndex(index)

                        playlist_id = self.playlist_combo.currentData()

                    break

    if playlist_id is None:

        QMessageBox.information(
            self,
            "Select a Playlist",
            "Please select an existing playlist first, "
            "or create a new playlist."
        )

        return

    self.current_playlist_id = playlist_id

    # Always use the complete audio library.
    # Do not depend on the currently displayed playlist tracks.

    tracks = [
        dict(track)
        for track in self.manager.get_media("Audio")
    ]

    if not tracks:

        QMessageBox.information(
            self,
            "Audio Library",
            "There are no audio files in your library yet."
        )

        return

    existing_tracks = self.database.get_playlist_media(
        playlist_id
    )

    existing_ids = {
        int(track["id"])
        for track in existing_tracks
    }

    dialog = AddTracksDialog(
        self,
        tracks,
        existing_ids
    )

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return

    selected_ids = dialog.selected_media_ids()

    if not selected_ids:

        QMessageBox.information(
            self,
            "No Tracks Selected",
            "Select at least one audio track."
        )

        return

    added = 0
    already_present = 0

    try:

        for media_id in selected_ids:

            if media_id in existing_ids:

                already_present += 1

                continue

            self.database.add_to_playlist(
                playlist_id,
                media_id
            )

            added += 1

        # Refresh the displayed playlist.

        self.current_playlist_id = playlist_id

        self.refresh_track_list()

        QMessageBox.information(
            self,
            "Playlist Updated",
            (
                "Playlist update completed!\n\n"
                f"Tracks added: {added}\n"
                f"Already in playlist: {already_present}"
            )
        )

    except Exception as error:

        QMessageBox.critical(
            self,
            "Playlist Error",
            f"An error occurred while adding tracks:\n\n{error}"
        )


def install_playlist_upgrade():

    from interfaces.audio_studio import AudioStudio

    from PyQt6.QtWidgets import QInputDialog

    # Keep the standard Qt input dialog.

    AudioStudio._playlist_upgrade_input = staticmethod(
        lambda parent: QInputDialog.getText(
            parent,
            "Create Playlist",
            "Playlist name:"
        )
    )

    AudioStudio.create_playlist = create_playlist

    AudioStudio.add_selected_to_playlist = (
        add_selected_to_playlist
    )