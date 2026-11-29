import sys

from PyQt6.QtWidgets import (
    QApplication,
    QLabel
)

from interfaces.main_window import MainWindow


# =====================================================
# MODULE INTEGRATIONS
# =====================================================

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

from interfaces.downloads_imports import (
    install_downloads_imports_upgrade
)

from interfaces.library_hub import (
    install_library_hub_upgrade
)


# =====================================================
# APPLICATION
# =====================================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName(
        "BBC Vault Builder"
    )

    app.setOrganizationName(
        "BBC Vault Builder"
    )

    # ---------------------------------------------
    # INSTALL EXISTING MODULES
    # ---------------------------------------------

    install_playlist_upgrade()

    install_video_theater_upgrade()

    install_gallery_upgrade()

    install_collections_upgrade()

    install_downloads_imports_upgrade()

    # ---------------------------------------------
    # INSTALL V1.7 LIBRARY HUB
    # ---------------------------------------------

    install_library_hub_upgrade()

    # ---------------------------------------------
    # CREATE MAIN WINDOW
    # ---------------------------------------------

    window = MainWindow()

    window.setWindowTitle(
        "BBC Vault Builder v1.7"
    )

    for label in window.findChildren(QLabel):

        if label.text().startswith(
            "BBC Vault Builder v"
        ):

            label.setText(
                "BBC Vault Builder v1.7"
            )

    window.show()

    sys.exit(
        app.exec()
    )


# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":

    main()