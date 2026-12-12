"""Entry point for the Television Remote app. Run with: python main.py"""

import sys

from PyQt6.QtWidgets import QApplication

from logic import Controller


def main() -> None:
    """Create the application and show the main window."""
    application = QApplication(sys.argv)
    window = Controller()
    window.show()
    sys.exit(application.exec())


if __name__ == "__main__":
    main()
