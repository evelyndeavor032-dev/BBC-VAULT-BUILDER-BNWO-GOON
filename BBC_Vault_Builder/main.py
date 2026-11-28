import sys

from PyQt6.QtWidgets import (
    QApplication,
    QLabel
)

from interfaces.main_window import MainWindow

from core.playlist_manager import install_playlist_upgrade

from interfaces.video_theater import (
    VideoTheater,
    install_video_theater_upgrade
)


def main():

    app = QApplication(sys.argv)

    app.setApplicationName(
        "BBC Vault Builder"
    )

    app.setOrganizationName(
        "Personal Projects"
    )

    # Preserve the Audio Studio playlist improvements.

    install_playlist_upgrade()

    # Install the independent Video Theater interface.

    install_video_theater_upgrade()

    window = MainWindow()

    window.setWindowTitle(
        "BBC Vault Builder v1.2"
    )

    # Update the sidebar version label.

    for label in window.findChildren(QLabel):

        if label.text().startswith(
            "BBC Vault Builder v1."
        ):

            label.setText(
                "BBC Vault Builder v1.2"
            )

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()