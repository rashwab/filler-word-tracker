import sys
from pathlib import Path

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from filler_tracker.store import Store
from filler_tracker.window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Filler Word Tracker")
    app.setStyle("Fusion")
    for font in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(font))
    window = MainWindow(Store())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
