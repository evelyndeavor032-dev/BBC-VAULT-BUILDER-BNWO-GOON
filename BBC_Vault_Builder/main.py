import sys

from PyQt6.QtWidgets import (
    QApplication,
    QLabel
)

from interfaces.main_window import MainWindow

from core.playlist_manager import (
    install_playlist_upgrade
)

from interfaces.video_theater import (
    install_video_theater_upgrade
)

from interfaces.gallery import (
    install_gallery_upgrade
)

from interfaces.collections import (
    install_collections_upgrade
)


def main():

    app = QApplication(sys.argv)

    app.setApplicationName(
        "BBC Vault Builder"
    )

    app.setOrganizationName(
        "Personal Projects"
    )

    # Audio Studio playlist improvements.

    install_playlist_upgrade()

    # Integrated Video Theater.

    install_video_theater_upgrade()

    # Gallery interface.

    install_gallery_upgrade()

    # Collections interface.

    install_collections_upgrade()

    window = MainWindow()

    window.setWindowTitle(
        "BBC Vault Builder v1.4"
    )

    # Update sidebar version label.

    for label in window.findChildren(QLabel):

        if label.text().startswith(
            "BBC Vault Builder v1."
        ):

            label.setText(
                "BBC Vault Builder v1.4"
            )

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()