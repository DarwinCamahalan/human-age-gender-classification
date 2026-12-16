"""Human Age & Gender Classification: entry point.

Run:  python main.py [--video path/to/file.mp4]
"""
from __future__ import annotations

import argparse
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from agegender.paths import project_root
from agegender.ui import keyboard
from agegender.ui.main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(description="Human Age & Gender Classification")
    parser.add_argument("--video", help="use this video file instead of the camera and start straight away")
    args, qt_args = parser.parse_known_args()
    app = QApplication([sys.argv[0], *qt_args])
    app.setApplicationName("Human Age & Gender Classification")
    app.setWindowIcon(QIcon(str(project_root() / "icon.ico")))
    keyboard.install(app)  # Return activates the focused button, as Space already does
    window = MainWindow()
    window.show()
    if args.video:
        window.live.use_file(args.video)
        window.live.start()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
