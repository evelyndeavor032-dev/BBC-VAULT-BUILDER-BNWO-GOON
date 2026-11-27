import sys

from PyQt6.QtWidgets import QApplication

from interfaces.main_window import MainWindow


def main():

    app = QApplication(sys.argv)

    app.setApplicationName("BBC Vault Builder")

    app.setOrganizationName("Personal Projects")

    window = MainWindow()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    main()