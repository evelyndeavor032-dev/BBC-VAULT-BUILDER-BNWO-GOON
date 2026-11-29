import sys

from PyQt6.QtWidgets import QApplication, QLabel

from interfaces.main_window import MainWindow

# ==========================================
# MODULE INTEGRATIONS
# ==========================================

from core.playlist_manager import install_playlist_upgrade

from interfaces.video_theater import install_video_theater_upgrade

from interfaces.gallery import install_gallery_upgrade

from interfaces.collections import install_collections_upgrade

from interfaces.downloads_imports import install_downloads_imports_upgrade


# ==========================================
# APPLICATION
# ==========================================

def main():

    app = QApplication(sys.argv)

    app.setApplicationName("BBC Vault Builder")

    app.setOrganizationName("BBC Vault Builder")

    # ======================================
    # INSTALL MODULE UPGRADES
    # ======================================

    install_playlist_upgrade()

    install_video_theater_upgrade()

    install_gallery_upgrade()

    install_collections_upgrade()

    install_downloads_imports_upgrade()

    # ======================================
    # CREATE MAIN WINDOW
    # ======================================

    window = MainWindow()

    window.setWindowTitle(
        "BBC Vault Builder v1.6"
    )

    # Update visible version label.

    for label in window.findChildren(QLabel):

        if label.text().startswith(
            "BBC Vault Builder v"
        ):

            label.setText(
                "BBC Vault Builder v1.6"
            )

    window.show()

    sys.exit(app.exec())


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    main()